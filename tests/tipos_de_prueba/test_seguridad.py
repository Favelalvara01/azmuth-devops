"""
PRUEBAS DE SEGURIDAD
====================
Buscan debilidades que un atacante podría aprovechar, tomando como guía el
OWASP Top 10 (2021) y OWASP API Security Top 10 (2023):

  A01 Control de acceso roto      -> token del control remoto (incluye DEF-020)
  A03 Inyección                   -> SQL, comodines LIKE (DEF-019), comandos del SO
  A05 Configuración insegura      -> rutas fuera de /imagenes, cookies, errores con traza
  A02 Exposición de datos         -> claves de la API que nunca deben salir en respuestas
  A07 XSS                         -> la interfaz escapa el HTML de los mensajes
  API4 Consumo sin límites        -> rate limiting, bloqueo por fuerza bruta, tamaño de entradas
  A05 Cabeceras de seguridad      -> nosniff, anti-iframe, CSP, HSTS, no indexar

Se complementan con análisis estático (bandit), de dependencias (pip-audit)
y un escaneo dinámico con OWASP ZAP contra la API en la VM (ver reporte).

Ejecutar:  py -3.13 -m pytest -m seguridad -v
"""
import inspect
import os
import subprocess
from unittest import mock

import pytest
from fastapi.testclient import TestClient

import seguridad

import chats
import config
import servidor
from basedatos import conectar
from skills import notas

pytestmark = pytest.mark.seguridad
INTERNET = {"X-Forwarded-For": "201.1.2.3"}
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def con_token(monkeypatch):
    monkeypatch.setattr(config, "TOKEN_REMOTO", "Omnitrix-2026-largo")
    return "Omnitrix-2026-largo"


# ---------------- A01: control de acceso ----------------
@pytest.mark.parametrize("token", [None, "", "omnitrix-2026-largo", "Omnitrix-2026-larg", "' OR '1'='1"])
def test_cs_01_token_ausente_o_incorrecto_se_rechaza(con_token, token):
    """CS-01: sin token, con mayúsculas distintas o con inyección -> 401."""
    cabeceras = {**INTERNET, **({"X-Azmuth-Token": token} if token is not None else {})}
    r = TestClient(servidor.app).get("/comando", params={"accion": "bloquear"}, headers=cabeceras)
    assert r.status_code == 401 and r.json()["mensaje"] == "Token inválido"


def test_cs_02_comparacion_de_token_resistente_a_ataques_de_tiempo():
    """CS-02: el token se compara con hmac.compare_digest (tiempo constante)."""
    assert "hmac.compare_digest" in inspect.getsource(servidor._token_valido)


def test_cs_03_red_local_sin_token_se_rechaza(monkeypatch, con_token):
    """CS-03 (DEF-020): en la VM/contenedor, un equipo de la red sin token ya no entra."""
    monkeypatch.setattr(config, "EXIGIR_TOKEN_EN_RED", True)
    vecino = TestClient(servidor.app, client=("192.168.1.50", 51000))
    assert vecino.get("/comando", params={"accion": "bloquear"}).status_code == 401
    assert vecino.get("/estado", headers={"X-Azmuth-Token": con_token}).status_code == 200
    local = TestClient(servidor.app, client=("127.0.0.1", 51000))
    assert local.get("/estado").status_code == 200            # la ventana local sigue sin token


def test_cs_04_cookie_del_token_es_segura(con_token):
    """CS-04: la cookie que recuerda el token es HttpOnly, Secure y SameSite."""
    r = TestClient(servidor.app, base_url="https://testserver").get("/reloj", params={"token": con_token}, headers=INTERNET)
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=lax" in cookie


# ---------------- A03: inyección ----------------
def test_cs_05_inyeccion_sql_se_guarda_como_texto():
    """CS-05: un título o nota con SQL malicioso no ejecuta nada (consultas parametrizadas)."""
    ataque = "x'); DROP TABLE notas; --"
    notas.intentar(f"toma nota: {ataque}")
    chat_id = chats.crear_chat()
    chats.renombrar_chat(chat_id, ataque)
    with conectar() as con:
        assert con.execute("SELECT texto FROM notas").fetchone()["texto"] == ataque
        assert con.execute("SELECT titulo FROM chats WHERE id = ?", (chat_id,)).fetchone()["titulo"] == ataque


@pytest.mark.parametrize("comodin", ["%", "_", "%%"])
def test_cs_06_comodines_like_no_borran_todo(comodin):
    """CS-06 (DEF-019): "borra la nota de %" borraba TODAS las notas."""
    notas.intentar("toma nota: tarea de métricas")
    notas.intentar("toma nota: comprar pan")
    assert "No encontré" in notas.intentar(f"borra la nota de {comodin}")
    with conectar() as con:
        assert con.execute("SELECT COUNT(*) FROM notas").fetchone()[0] == 2


@pytest.mark.parametrize("accion", ["bloquear; shutdown /s", "bloquear && del C:\\*", "$(whoami)", "mute|calc"])
def test_cs_07_no_hay_inyeccion_de_comandos_remotos(accion):
    """CS-07: /comando solo acepta acciones de una lista blanca; lo demás no ejecuta nada."""
    subprocess.run.reset_mock()
    r = TestClient(servidor.app).get("/comando", params={"accion": accion})
    assert r.json()["status"] == "error"
    assert not subprocess.run.called


# ---------------- A05: configuración ----------------
@pytest.mark.parametrize("ruta", ["/imagenes/../.env", "/imagenes/..%2f.env", "/imagenes/%2e%2e/config.py",
                                  "/imagenes/..%5c.env"])
def test_cs_08_no_se_puede_salir_de_la_carpeta_de_imagenes(ruta):
    """CS-08: recorrido de directorios (path traversal) bloqueado."""
    r = TestClient(servidor.app).get(ruta)
    assert r.status_code in (400, 404) or "API_KEY" not in r.text


def test_cs_09_errores_internos_no_muestran_la_traza(monkeypatch):
    """CS-09: un 500 responde 'Error interno' sin rutas ni código del servidor."""
    import estado
    monkeypatch.setattr(estado, "obtener_estado", mock.MagicMock(side_effect=RuntimeError("C:\\Users\\osiel secreto")))
    r = TestClient(servidor.app, raise_server_exceptions=False).get("/estado")
    assert r.status_code == 500 and r.json() == {"status": "error", "mensaje": "Error interno"}


# ---------------- A02: exposición de datos sensibles ----------------
def test_cs_10_las_claves_nunca_salen_en_las_respuestas(monkeypatch):
    """CS-10: ningún endpoint devuelve las claves de IA ni el token."""
    secretos = {"ANTHROPIC_API_KEY": "sk-ant-SECRETO-123", "ELEVENLABS_API_KEY": "el-SECRETO-456",
                "TOKEN_REMOTO": ""}
    for nombre, valor in secretos.items():
        monkeypatch.setattr(config, nombre, valor)
    cliente = TestClient(servidor.app)
    for ruta in ("/estado", "/salud", "/modo", "/idioma", "/tematica", "/chats", "/", "/reloj"):
        texto = cliente.get(ruta).text
        assert "SECRETO" not in texto, ruta


def test_cs_11_el_env_no_se_sube_a_git_ni_a_docker():
    """CS-11: .env (claves) está en .gitignore y .dockerignore."""
    for archivo in (".gitignore", ".dockerignore"):
        with open(os.path.join(RAIZ, archivo), encoding="utf-8") as f:
            assert ".env" in [linea.strip() for linea in f], archivo


# ---------------- A07: XSS ----------------
def test_cs_12_la_interfaz_escapa_el_html_de_los_mensajes():
    """CS-12: los mensajes se pintan con textContent o pasan por escaparHTML()."""
    html = TestClient(servidor.app).get("/").text
    assert "let t = escaparHTML(texto || '')" in html                     # respuestas de Azmuth (Markdown)
    assert "caja.querySelector('.burbuja').textContent = m.texto" in html  # mensajes del usuario
    assert "item.querySelector('.titulo').textContent = c.titulo" in html  # títulos de chats


@pytest.mark.parametrize("frase", ["abre calculadora; powershell -c whoami", "abre powershell & whoami",
                                   "cierra chrome && whoami"])
def test_cs_13_texto_del_usuario_nunca_llega_a_la_shell(monkeypatch, frase):
    """CS-13: bandit marca shell=True (B602); se comprueba que esos comandos salen de un
    catálogo fijo y que lo que dice el usuario nunca se pasa a la shell."""
    from skills import aplicaciones  # noqa: F401  (la skill que usa shell=True)
    import skills
    monkeypatch.setattr(subprocess, "Popen", mock.MagicMock(name="Popen"))
    subprocess.run.reset_mock()
    skills.procesar(frase)
    llamadas = [str(c) for c in subprocess.run.call_args_list + subprocess.Popen.call_args_list]
    assert not any("whoami" in c for c in llamadas)


# ---------------- A05: cabeceras de seguridad ----------------
@pytest.mark.parametrize("ruta", ["/", "/estado", "/reloj", "/chats"])
def test_cs_14_respuestas_llevan_cabeceras_de_seguridad(ruta):
    """CS-14: nosniff, no se deja meter en un iframe, CSP, sin Referer y sin indexar."""
    h = TestClient(servidor.app).get(ruta).headers
    assert h["x-content-type-options"] == "nosniff"
    assert h["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in h["content-security-policy"]
    assert h["referrer-policy"] == "no-referrer"
    assert "noindex" in h["x-robots-tag"]


def test_cs_15_hsts_solo_por_https_y_tambien_en_errores(con_token):
    """CS-15: HSTS cuando se entra por Ngrok (HTTPS); un 401 también lleva las cabeceras."""
    assert "strict-transport-security" not in TestClient(servidor.app).get("/estado").headers
    r = TestClient(servidor.app).get("/estado", headers={**INTERNET, "X-Forwarded-Proto": "https"})
    assert r.status_code == 401
    assert r.headers["strict-transport-security"].startswith("max-age=")
    assert r.headers["x-frame-options"] == "DENY"


def test_cs_16_robots_y_token_fuera_de_la_url(con_token):
    """CS-16: robots.txt prohíbe indexar (sin token) y la página borra ?token= de la barra."""
    r = TestClient(servidor.app).get("/robots.txt", headers=INTERNET)
    assert r.status_code == 200 and "Disallow: /" in r.text
    assert "history.replaceState" in servidor._JS_TOKEN


# ---------------- API4: consumo de recursos sin límites ----------------
def test_cs_17_rate_limiting_a_clientes_remotos(monkeypatch):
    """CS-17: pasado el límite por minuto -> 429 con Retry-After; la ventana local nunca se limita."""
    monkeypatch.setattr(config, "LIMITE_PETICIONES_MIN", 5)
    remoto = TestClient(servidor.app)
    codigos = [remoto.get("/estado", headers=INTERNET).status_code for _ in range(7)]
    assert codigos == [200] * 5 + [429] * 2
    r = remoto.get("/estado", headers=INTERNET)
    assert int(r.headers["retry-after"]) >= 1 and r.json()["status"] == "error"
    otra_ip = remoto.get("/estado", headers={"X-Forwarded-For": "201.9.9.9"})
    assert otra_ip.status_code == 200                                   # cada cliente tiene su cupo
    local = TestClient(servidor.app, client=("127.0.0.1", 51000))
    assert all(local.get("/estado").status_code == 200 for _ in range(20))


def test_cs_18_limite_de_mensajes_al_chat(monkeypatch):
    """CS-18: cada mensaje gasta la API de IA; desde fuera hay un cupo menor solo para el chat."""
    monkeypatch.setattr(config, "LIMITE_MENSAJES_MIN", 2)
    remoto = TestClient(servidor.app)
    codigos = [remoto.post("/chats/999999/mensajes", json={"texto": "hola"}, headers=INTERNET).status_code
               for _ in range(3)]
    assert codigos == [404, 404, 429]
    assert remoto.get("/chats", headers=INTERNET).status_code == 200    # lo demás sigue funcionando


def test_cs_19_no_se_puede_falsificar_la_ip_con_x_forwarded_for(monkeypatch):
    """CS-19: se usa la IP que agrega Ngrok (la última); inventar otra al inicio no da cupo nuevo."""
    monkeypatch.setattr(config, "LIMITE_PETICIONES_MIN", 3)
    cliente = TestClient(servidor.app)
    codigos = [cliente.get("/estado", headers={"X-Forwarded-For": f"10.0.0.{i}, 201.1.2.3"}).status_code
               for i in range(5)]
    assert codigos == [200, 200, 200, 429, 429]


def test_cs_20_fuerza_bruta_del_token_bloquea_la_ip(monkeypatch, con_token):
    """CS-20: tras varios tokens incorrectos la IP queda bloqueada, aunque luego acierte."""
    monkeypatch.setattr(config, "INTENTOS_TOKEN_MAX", 3)
    cliente = TestClient(servidor.app)
    malos = [cliente.get("/estado", headers={**INTERNET, "X-Azmuth-Token": f"intento-{i}"}).status_code
             for i in range(3)]
    assert malos == [401, 401, 401]
    bloqueado = cliente.get("/estado", headers={**INTERNET, "X-Azmuth-Token": con_token})
    assert bloqueado.status_code == 429
    assert seguridad.segundos_bloqueado("201.1.2.3") > 0
    otro = cliente.get("/estado", headers={"X-Forwarded-For": "201.7.7.7", "X-Azmuth-Token": con_token})
    assert otro.status_code == 200                                     # solo se bloquea al atacante


def test_cs_21_acertar_el_token_reinicia_los_fallos(monkeypatch, con_token):
    """CS-21: equivocarse un par de veces y luego entrar bien no acumula hacia el bloqueo."""
    monkeypatch.setattr(config, "INTENTOS_TOKEN_MAX", 3)
    cliente = TestClient(servidor.app)
    for _ in range(3):
        cliente.get("/estado", headers={**INTERNET, "X-Azmuth-Token": "mal"})
        cliente.get("/estado", headers={**INTERNET, "X-Azmuth-Token": "mal"})
        assert cliente.get("/estado", headers={**INTERNET, "X-Azmuth-Token": con_token}).status_code == 200


@pytest.mark.parametrize("metodo,ruta,datos", [
    ("post", "/chats/1/mensajes", {"texto": "x" * 20_001}),
    ("patch", "/chats/1", {"titulo": "x" * 201}),
    ("post", "/modo", {"modo": "x" * 21}),
    ("post", "/idioma", {"idioma": "x" * 21}),
    ("post", "/tematica", {"tematica": "x" * 41}),
])
def test_cs_22_entradas_demasiado_largas_se_rechazan(metodo, ruta, datos):
    """CS-22: cada campo tiene un largo máximo (422) antes de llegar a la IA o a la base."""
    assert getattr(TestClient(servidor.app), metodo)(ruta, json=datos).status_code == 422


def test_cs_23_comando_y_cuerpo_con_tamano_maximo(monkeypatch):
    """CS-23: /comando con acción gigante -> 422; un cuerpo enorme -> 413 sin procesarse."""
    cliente = TestClient(servidor.app)
    assert cliente.get("/comando", params={"accion": "A" * 61}).status_code == 422
    monkeypatch.setattr(config, "MAX_CUERPO_KB", 1)
    r = cliente.post("/chats/1/mensajes", content=b'{"texto": "' + b"x" * 2000 + b'"}',
                     headers={"Content-Type": "application/json"})
    assert r.status_code == 413


def test_cs_24_imagen_docker_sin_root_ni_copia_recursiva():
    """CS-24 (DEF-026 y DEF-028, SonarQube docker:S6470/S6471/S6504): el Dockerfile no copia
    toda la carpeta (fotos y fondo de datos/ quedarían en la imagen), no corre como root y
    el código copiado no pertenece al usuario de la app (no puede modificarlo)."""
    ruta = os.path.join(RAIZ, "Dockerfile")
    if not os.path.exists(ruta):
        pytest.skip("Dentro del contenedor no se copia el Dockerfile")
    lineas = [linea.split() for linea in open(ruta, encoding="utf-8") if linea.strip() and not linea.startswith("#")]
    copias = [linea for linea in lineas if linea[0] in ("COPY", "ADD")]
    assert copias and all(c[1] not in (".", "./", "*") for c in copias), "copia recursiva de todo el contexto"
    assert all("datos" not in " ".join(c) for c in copias)
    assert all(not any(p.startswith("--chown") or p.startswith("--chmod") for p in c) for c in copias)
    usuarios = [linea[1] for linea in lineas if linea[0] == "USER"]
    assert usuarios and usuarios[-1] not in ("root", "0")
