"""Mejoras del modo escritorio: respuestas en tiempo real (streaming), fotos en
el chat, panel de personalización y arranque rápido de la ventana."""
import base64
import io
import json
import random
import sqlite3
from types import SimpleNamespace
from unittest import mock

import pytest
from fastapi.testclient import TestClient
from PIL import Image

import adjuntos
import basedatos
import cerebro
import chats
import config
import estado
import gemini
import groq_ia
import interfaz
import seguridad
import servidor
import sse
from skills import memoria

cliente = TestClient(servidor.app)


@pytest.fixture(autouse=True)
def sin_voz(monkeypatch):
    monkeypatch.setattr(servidor, "_hablar_en_segundo_plano", mock.MagicMock())
    estado._modo_actual = "escritorio"
    yield
    estado._modo_actual = "voz"


def _png(ancho=40, alto=30, modo="RGB", color=(200, 30, 30)) -> str:
    buf = io.BytesIO()
    Image.new(modo, (ancho, alto), color).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _eventos(respuesta):
    return [json.loads(linea) for linea in respuesta.text.splitlines() if linea.strip()]


class RespSSE:
    """Respuesta falsa de requests con stream=True."""

    def __init__(self, lineas, codigo=200):
        self.status_code, self._lineas, self.encoding, self.text = codigo, lineas, None, ""

    def iter_lines(self, decode_unicode=False):
        yield from self._lineas

    def json(self):
        return {"error": {"message": "falló"}}


# ------------------------------------------------------------- sse / filtro
def test_sse_lee_eventos_ignora_basura_y_termina_en_done():
    r = RespSSE(["", ": comentario", 'data: {"a": 1}', "data: no-es-json", 'data: {"a": 2}', "data: [DONE]", 'data: {"a": 3}'])
    assert [e["a"] for e in sse.eventos(r)] == [1, 2]
    assert r.encoding == "utf-8"


def test_filtro_memoria_esconde_marcas_aunque_lleguen_partidas():
    texto = "Hola [señor], todo bien.\n[MEMORIA: le gusta Halo]\n[memoria: estudia DSM]"
    rnd = random.Random(7)
    for _ in range(300):
        f, salida, i = cerebro.FiltroMemoria(), "", 0
        while i < len(texto):
            n = rnd.randint(1, 7)
            salida += f.alimentar(texto[i:i + n])
            i += n
        salida += f.cerrar()
        assert salida.strip() == "Hola [señor], todo bien."
        assert f.total == texto


# ------------------------------------------------------------- cerebro.completar_stream
def test_stream_pasa_a_otra_ia_si_la_primera_falla_antes_de_escribir(monkeypatch):
    monkeypatch.setattr(cerebro, "proveedores", lambda con_imagen=False: ["claude", "groq"])

    def flujo(nombre, *a):
        if nombre == "claude":
            raise RuntimeError("sin saldo")
        yield from ["Hola", " desde Groq"]
    monkeypatch.setattr(cerebro, "_flujo_con", flujo)
    assert "".join(cerebro.completar_stream("s", [{"role": "user", "content": "hola"}], 100)) == "Hola desde Groq"


def test_stream_que_se_corta_a_la_mitad_avisa(monkeypatch):
    monkeypatch.setattr(cerebro, "proveedores", lambda con_imagen=False: ["claude", "groq"])

    def flujo(nombre, *a):
        yield "Empiezo a responder"
        raise RuntimeError("conexión perdida")
    monkeypatch.setattr(cerebro, "_flujo_con", flujo)
    texto = "".join(cerebro.completar_stream("s", [{"role": "user", "content": "hola"}], 100))
    assert texto.startswith("Empiezo a responder") and "se cortó" in texto


def test_stream_de_claude_usa_el_sdk(monkeypatch):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "clave")
    falso = mock.MagicMock()
    falso.messages.stream.return_value.__enter__.return_value = SimpleNamespace(text_stream=iter(["Ho", "la"]))
    monkeypatch.setattr(cerebro, "_cliente", falso)
    assert "".join(cerebro.completar_stream("s", [{"role": "user", "content": "x"}], 50)) == "Hola"


def test_preguntar_flujo_limpia_y_guarda_la_memoria(monkeypatch):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "clave")
    monkeypatch.setattr(cerebro, "completar_stream", lambda *a: iter(["Listo, se", "ñor.\n[MEMO", "RIA: juega Halo]"]))
    assert "".join(cerebro.preguntar_flujo("hola", [{"role": "user", "content": "hola"}])).strip() == "Listo, señor."
    assert "juega Halo" in memoria.recordar_todo()


def test_preguntar_flujo_sin_clave(monkeypatch):
    for clave in ("ANTHROPIC_API_KEY", "DEEPSEEK_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.setattr(config, clave, "")
    assert list(cerebro.preguntar_flujo("hola", [])) == [cerebro.SIN_CLAVE]


def test_preguntar_flujo_si_todo_falla_lo_dice(monkeypatch):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "clave")

    def falla(*a):
        raise RuntimeError("sin red")
        yield
    monkeypatch.setattr(cerebro, "completar_stream", falla)
    assert "problema conectando" in "".join(cerebro.preguntar_flujo("hola", []))


# ------------------------------------------------------------- proveedores
def test_groq_en_tiempo_real(monkeypatch):
    monkeypatch.setattr(config, "GROQ_API_KEY", "g")
    monkeypatch.setattr(groq_ia, "_modelo_que_funciona", None)
    lineas = ['data: {"choices":[{"delta":{"role":"assistant"}}]}', 'data: {"choices":[{"delta":{"content":"Hola"}}]}',
              'data: {"choices":[{"delta":{"reasoning":"pensando"}}]}', 'data: {"choices":[{"delta":{"content":" señor"}}]}',
              "data: [DONE]"]
    post = mock.MagicMock(return_value=RespSSE(lineas))
    monkeypatch.setattr(groq_ia.requests, "post", post)
    assert "".join(groq_ia.completar_stream("s", [{"role": "user", "content": "x"}])) == "Hola señor"
    assert post.call_args.kwargs["stream"] is True and post.call_args.kwargs["json"]["stream"] is True


def test_groq_si_el_stream_falla_usa_la_respuesta_normal(monkeypatch):
    monkeypatch.setattr(config, "GROQ_API_KEY", "g")
    monkeypatch.setattr(groq_ia, "requests", mock.MagicMock(post=mock.MagicMock(return_value=RespSSE([], codigo=500)),
                                                            RequestException=Exception, Timeout=TimeoutError))
    monkeypatch.setattr(groq_ia, "completar", lambda *a: "Respuesta completa")
    assert list(groq_ia.completar_stream("s", [{"role": "user", "content": "x"}])) == ["Respuesta completa"]


def test_gemini_en_tiempo_real_sin_pensamientos(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "k")
    monkeypatch.setattr(gemini, "_modelo_que_funciona", None)
    lineas = ['data: {"candidates":[{"content":{"parts":[{"text":"razono","thought":true}]}}]}',
              'data: {"candidates":[{"content":{"parts":[{"text":"Es un "}]}}]}',
              'data: {"candidates":[{"content":{"parts":[{"text":"gato."}]}}]}']
    monkeypatch.setattr(gemini.requests, "post", mock.MagicMock(return_value=RespSSE(lineas)))
    assert "".join(gemini.completar_stream("s", [{"role": "user", "content": "x"}])) == "Es un gato."


# ------------------------------------------------------------- endpoint /mensajes/flujo
def test_flujo_con_skill_responde_y_guarda():
    chat_id = cliente.post("/chats").json()["id"]
    r = cliente.post(f"/chats/{chat_id}/mensajes/flujo", json={"texto": "qué hora es"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/x-ndjson")
    eventos = _eventos(r)
    assert [e["tipo"] for e in eventos][0] == "inicio" and eventos[-1]["tipo"] == "fin"
    assert eventos[-1]["categoria"] == "tiempo"
    assert [m["rol"] for m in chats.obtener_mensajes(chat_id)] == ["user", "assistant"]


def test_flujo_con_ia_llega_por_pedazos(monkeypatch):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "clave")
    monkeypatch.setattr(cerebro, "preguntar_flujo", lambda texto, mensajes, modo: iter(["**Dev", "Ops** une", " todo."]))
    chat_id = cliente.post("/chats").json()["id"]
    eventos = _eventos(cliente.post(f"/chats/{chat_id}/mensajes/flujo", json={"texto": "explícame devops"}))
    assert [e["t"] for e in eventos if e["tipo"] == "texto"] == ["**Dev", "Ops** une", " todo."]
    assert eventos[-1]["respuesta"] == "**DevOps** une todo." and eventos[-1]["modo"] == "escritorio"
    assert chats.obtener_mensajes(chat_id)[-1]["texto"] == "**DevOps** une todo."


def test_flujo_vacio_o_chat_inexistente():
    chat_id = cliente.post("/chats").json()["id"]
    assert cliente.post(f"/chats/{chat_id}/mensajes/flujo", json={"texto": "  "}).status_code == 400
    assert cliente.post("/chats/999999/mensajes/flujo", json={"texto": "hola"}).status_code == 404


def test_flujo_cuenta_para_el_limite_de_mensajes(monkeypatch):
    monkeypatch.setattr(config, "LIMITE_MENSAJES_MIN", 1)
    remoto = {"X-Forwarded-For": "201.1.2.3"}
    codigos = [cliente.post("/chats/999999/mensajes/flujo", json={"texto": "hola"}, headers=remoto).status_code for _ in range(2)]
    assert codigos == [404, 429]
    seguridad.reiniciar()


def test_si_el_flujo_truena_avisa_sin_traza(monkeypatch):
    import nucleo

    def truena(*a, **k):
        yield {"tipo": "inicio", "chat_id": 1}
        raise RuntimeError("C:\\Users\\osiel secreto")
    monkeypatch.setattr(nucleo, "responder_en_chat_flujo", truena)
    chat_id = cliente.post("/chats").json()["id"]
    eventos = _eventos(cliente.post(f"/chats/{chat_id}/mensajes/flujo", json={"texto": "hola"}))
    assert eventos[-1]["tipo"] == "error" and "osiel" not in eventos[-1]["mensaje"]
    assert estado.obtener_estado()["estado"] == "reposo"


# ------------------------------------------------------------- fotos
def test_foto_se_guarda_achicada_y_se_manda_a_la_ia(monkeypatch, adjuntos_temporales):
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "clave")
    vistos = {}

    def flujo(texto, mensajes, modo):
        vistos["mensajes"] = mensajes
        yield "Es un cuadro rojo."
    monkeypatch.setattr(cerebro, "preguntar_flujo", flujo)
    chat_id = cliente.post("/chats").json()["id"]
    eventos = _eventos(cliente.post(f"/chats/{chat_id}/mensajes/flujo", json={"imagen": _png(3000, 1500)}))
    assert eventos[-1]["respuesta"] == "Es un cuadro rojo."
    usuario = chats.obtener_mensajes(chat_id)[0]
    assert usuario["texto"] == "" and usuario["imagen"].endswith(".jpg")
    with Image.open(adjuntos.ruta(usuario["imagen"])) as img:
        assert img.format == "JPEG" and max(img.size) == 1600
    contenido = vistos["mensajes"][-1]["content"]
    assert contenido[0]["type"] == "image" and contenido[1]["text"] == chats.PREGUNTA_IMAGEN
    assert chats.listar_chats()[0]["titulo"] == "📷 Imagen"
    r = cliente.get(f"/adjuntos/{usuario['imagen']}")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"


def test_foto_transparente_queda_con_fondo_blanco():
    nombre = adjuntos.guardar_imagen(_png(10, 10, "RGBA", (0, 0, 0, 0)))
    with Image.open(adjuntos.ruta(nombre)) as img:
        assert img.getpixel((5, 5))[0] > 240


@pytest.mark.parametrize("dato", ["no-es-base64!!", base64.b64encode(b"hola, no soy imagen").decode(), ""])
def test_foto_invalida_se_rechaza(dato):
    chat_id = cliente.post("/chats").json()["id"]
    r = cliente.post(f"/chats/{chat_id}/mensajes/flujo", json={"texto": "mira", "imagen": dato or "data:image/png;base64,"})
    assert r.status_code == 400


@pytest.mark.parametrize("nombre", ["..%2f..%2fconfig.py", "a" * 32 + ".png", "../datos/azmuth.db", "x.jpg"])
def test_no_se_pueden_leer_otros_archivos_por_adjuntos(nombre):
    assert cliente.get(f"/adjuntos/{nombre}").status_code == 404


def test_foto_sin_ia_con_vision_avisa(monkeypatch):
    for clave in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "DEEPSEEK_API_KEY"):
        monkeypatch.setattr(config, clave, "")
    monkeypatch.setattr(config, "GROQ_API_KEY", "g")
    chat_id = cliente.post("/chats").json()["id"]
    eventos = _eventos(cliente.post(f"/chats/{chat_id}/mensajes/flujo", json={"texto": "qué es", "imagen": _png()}))
    assert "GEMINI_API_KEY" in eventos[-1]["respuesta"]


def test_historial_manda_solo_las_fotos_recientes_y_sin_vision_las_menciona():
    chat_id = chats.crear_chat()
    for i in range(5):
        chats.agregar_mensaje(chat_id, "user", f"foto {i}", imagen=adjuntos.guardar_imagen(_png()))
        chats.agregar_mensaje(chat_id, "assistant", f"vi la foto {i}")
    con_fotos = chats.historial_para_ia(chat_id, con_imagenes=True)
    con_imagen = [m for m in con_fotos if isinstance(m["content"], list)]
    assert len(con_imagen) == chats._IMAGENES_DE_CONTEXTO
    sin_fotos = chats.historial_para_ia(chat_id)
    assert all(isinstance(m["content"], str) for m in sin_fotos)
    assert "[El usuario adjuntó una imagen]" in sin_fotos[0]["content"]


def test_dos_mensajes_seguidos_con_foto_se_juntan_bien():
    chat_id = chats.crear_chat()
    chats.agregar_mensaje(chat_id, "user", "primero")
    chats.agregar_mensaje(chat_id, "user", "", imagen=adjuntos.guardar_imagen(_png()))
    historial = chats.historial_para_ia(chat_id, con_imagenes=True)
    assert len(historial) == 1
    assert [b["type"] for b in historial[0]["content"]] == ["text", "image", "text"]


def test_borrar_chat_borra_sus_fotos():
    chat_id = chats.crear_chat()
    nombre = adjuntos.guardar_imagen(_png())
    chats.agregar_mensaje(chat_id, "user", "mira", imagen=nombre)
    assert adjuntos.ruta(nombre)
    chats.borrar_chat(chat_id)
    assert adjuntos.ruta(nombre) is None


def test_mensajes_sin_foto_quedan_igual_que_antes():
    chat_id = chats.crear_chat()
    chats.agregar_mensaje(chat_id, "user", "hola")
    assert set(chats.obtener_mensajes(chat_id)[0]) == {"id", "rol", "texto", "origen", "fecha"}


def test_base_de_datos_vieja_se_migra(bd_temporal):
    con = sqlite3.connect(bd_temporal)
    con.executescript("""CREATE TABLE chats (id INTEGER PRIMARY KEY AUTOINCREMENT, titulo TEXT NOT NULL,
                         creado TEXT NOT NULL, actualizado TEXT NOT NULL);
                         CREATE TABLE mensajes (id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL,
                         rol TEXT NOT NULL, texto TEXT NOT NULL, origen TEXT NOT NULL DEFAULT 'texto', fecha TEXT NOT NULL);
                         INSERT INTO chats VALUES (1, 'viejo', 'x', 'x');
                         INSERT INTO mensajes (chat_id, rol, texto, fecha) VALUES (1, 'user', 'mensaje viejo', 'x');""")
    con.commit()
    con.close()
    assert chats.obtener_mensajes(1)[0]["texto"] == "mensaje viejo"
    with basedatos.conectar() as con:
        assert "imagen" in {f[1] for f in con.execute("PRAGMA table_info(mensajes)")}


# ------------------------------------------------------------- personalización
def test_interfaz_por_defecto():
    p = cliente.get("/interfaz").json()
    assert p["tema"] == "oscuro" and p["paleta"] == "auto" and p["conversacion_continua"] is True
    assert p["hay_fondo"] is False


def test_interfaz_guarda_solo_valores_validos():
    p = cliente.post("/interfaz", json={"tema": "claro", "paleta": "violeta", "tam_letra": 99, "fuente": "comic",
                                        "acento": "rojo", "avatar": "no", "inventado": 1, "oscurecer_fondo": -5}).json()
    assert (p["tema"], p["paleta"], p["tam_letra"], p["fuente"], p["acento"], p["avatar"], p["oscurecer_fondo"]) == \
           ("claro", "violeta", 20, "sistema", "#22c55e", True, 0)
    assert "inventado" not in p
    assert cliente.get("/interfaz").json()["paleta"] == "violeta"     # se conservó
    p = cliente.post("/interfaz", json={"paleta": "personalizado", "acento": "#AbCdEf"}).json()
    assert p["acento"] == "#abcdef"


def test_interfaz_restablecer_y_ajuste_corrupto(monkeypatch):
    cliente.post("/interfaz", json={"tema": "claro"})
    assert cliente.post("/interfaz/restablecer").json()["tema"] == "oscuro"
    chats.guardar_ajuste("interfaz", "{esto no es json")
    assert interfaz.obtener()["tema"] == "oscuro"


def test_fondo_propio_se_sube_se_ve_y_se_quita():
    assert cliente.get("/interfaz/fondo").status_code == 404
    p = cliente.post("/interfaz/fondo", json={"imagen": _png(3000, 2000)}).json()
    assert p["hay_fondo"] is True
    r = cliente.get("/interfaz/fondo")
    assert r.status_code == 200
    with Image.open(io.BytesIO(r.content)) as img:
        assert max(img.size) == 2560
    assert cliente.post("/interfaz/fondo", json={"imagen": "basura"}).status_code == 400
    assert cliente.delete("/interfaz/fondo").json()["hay_fondo"] is False


def test_conversacion_continua_se_lee_de_la_interfaz():
    assert interfaz.conversacion_continua() is True
    cliente.post("/interfaz", json={"conversacion_continua": False})
    assert interfaz.conversacion_continua() is False


def test_html_trae_lo_nuevo():
    html = cliente.get("/").text
    for pieza in ('id="archivoFoto"', 'id="panelAjustes"', "/mensajes/flujo", "getReader()", "function abrirAjustes",
                  "'paste'", "'drop'", "/interfaz/fondo", "cursor-ia"):
        assert pieza in html, pieza


# ------------------------------------------------------------- arranque rápido
def test_servidor_listo_no_se_queda_colgado(monkeypatch):
    import app_desktop
    monkeypatch.setattr(app_desktop.config, "PUERTO_SERVIDOR", 1)    # nadie escucha ahí
    assert app_desktop.servidor_listo(espera_max=0.3) is False


def test_arranque_carga_la_interfaz_cuando_el_servidor_responde(monkeypatch):
    import app_desktop
    hilos = mock.MagicMock()
    monkeypatch.setattr(app_desktop.threading, "Thread", hilos)
    monkeypatch.setattr(app_desktop, "servidor_listo", lambda: True)
    ventana = mock.MagicMock()
    app_desktop.arrancar_en_segundo_plano(ventana)
    ventana.load_url.assert_called_once_with(app_desktop._URL)
    objetivos = {c.kwargs["target"] for c in hilos.call_args_list}
    assert {app_desktop.iniciar_servidor, app_desktop.iniciar_escucha_voz} <= objetivos


def test_la_ventana_no_espera_a_lo_pesado():
    """La pantalla de carga se muestra sin importar FastAPI, uvicorn ni el motor de voz."""
    import inspect
    import app_desktop
    cabecera = inspect.getsource(app_desktop).split("def iniciar_servidor")[0]
    for pesado in ("import main", "import uvicorn", "from servidor import"):
        assert pesado not in cabecera
    assert "html=PANTALLA_CARGA" in inspect.getsource(app_desktop)
