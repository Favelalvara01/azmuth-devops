"""Celebraciones nuevas (casi todos los meses), diseño predeterminado y animaciones de estado."""
import datetime
import io
import re
import wave

import pytest
from fastapi.testclient import TestClient

import cerebro
import idioma
import servidor
import skills
import tematicas
from skills import temas

NUEVAS = ["anionuevo", "primavera", "ninos", "madres", "padre", "verano", "regreso", "patrias"]
cliente = TestClient(servidor.app)


@pytest.fixture(autouse=True)
def limpiar():
    yield
    idioma.cambiar("es", guardar=False)
    tematicas._preferencia = None


@pytest.mark.parametrize("fecha, tema", [
    ((2026, 12, 31), "anionuevo"), ((2027, 1, 1), "anionuevo"), ((2027, 1, 2), "anionuevo"), ((2027, 1, 3), "navidad"),
    ((2027, 3, 19), "normal"), ((2027, 3, 21), "primavera"), ((2027, 4, 30), "ninos"), ((2027, 5, 1), "madres"),
    ((2027, 5, 10), "madres"), ((2027, 5, 11), "normal"), ((2027, 7, 15), "verano"), ((2027, 8, 14), "normal"),
    ((2027, 8, 20), "regreso"), ((2027, 9, 15), "patrias"), ((2027, 9, 16), "patrias"), ((2027, 9, 17), "normal"),
    # las de antes siguen igual
    ((2026, 10, 31), "halloween"), ((2026, 11, 2), "muertos"), ((2026, 12, 24), "navidad"), ((2027, 2, 14), "sanvalentin"),
])
def test_fechas_de_las_celebraciones(fecha, tema):
    assert tematicas.por_fecha(datetime.date(*fecha)) == tema


@pytest.mark.parametrize("anio, domingo", [(2026, 21), (2027, 20), (2028, 18), (2030, 16)])
def test_dia_del_padre_es_el_tercer_domingo_de_junio(anio, domingo):
    fecha = tematicas.tercer_domingo_de_junio(anio)
    assert fecha == datetime.date(anio, 6, domingo) and fecha.weekday() == 6
    assert tematicas.por_fecha(fecha) == "padre"
    assert tematicas.por_fecha(fecha - datetime.timedelta(days=3)) == "padre"
    assert tematicas.por_fecha(fecha - datetime.timedelta(days=4)) == "normal"
    assert tematicas.por_fecha(fecha + datetime.timedelta(days=1)) == "normal"


def test_casi_todos_los_meses_tienen_celebracion():
    dia, meses = datetime.date(2027, 1, 1), set()
    while dia.year == 2027:
        if tematicas.por_fecha(dia) != "normal":
            meses.add(dia.month)
        dia += datetime.timedelta(days=1)
    assert meses == set(range(1, 13))
    todas = {tematicas.por_fecha(datetime.date(2027, 1, 1) + datetime.timedelta(days=i)) for i in range(365)}
    assert todas == set(tematicas.TEMAS) | {"navidad"}


@pytest.mark.parametrize("tema", NUEVAS)
def test_cada_celebracion_tiene_saludo_toque_y_sonido(tema):
    tematicas.cambiar(tema, guardar=False)
    assert "A sus órdenes" in tematicas.saludo()
    assert "TEMPORADA" in cerebro._construir_system_prompt()
    idioma.cambiar("en", guardar=False)
    assert "At your service" in tematicas.saludo()
    with wave.open(io.BytesIO(tematicas._sintetizar(tema))) as w:
        assert w.getnchannels() == 1 and 1.5 < w.getnframes() / w.getframerate() < 4


@pytest.mark.parametrize("frase, tema", [
    ("temática de Año Nuevo", "anionuevo"), ("modo primavera", "primavera"), ("temática del Día del Niño", "ninos"),
    ("temática del día de las madres", "madres"), ("temática del 10 de mayo", "madres"), ("tema día del padre", "padre"),
    ("modo verano", "verano"), ("temática de vacaciones", "verano"), ("temática de regreso a clases", "regreso"),
    ("temática de fiestas patrias", "patrias"), ("temática mexicana", "patrias"), ("new year theme", "anionuevo"),
    ("summer theme", "verano"), ("back to school theme", "regreso"), ("mother's day theme", "madres"),
    ("temática de navidad", "navidad"), ("temática de san valentín", "sanvalentin"),
])
def test_se_pueden_pedir_por_voz(frase, tema):
    respuesta, skill = skills.procesar(frase)
    assert skill == "temas" and respuesta and tematicas.obtener() == tema


def test_la_lista_de_tematicas_menciona_las_nuevas():
    respuesta = temas.intentar("qué temáticas tienes")
    for nombre in ("Año Nuevo", "Primavera", "Día del Niño", "Día de las Madres", "Día del Padre", "Verano",
                   "Regreso a clases", "Fiestas Patrias"):
        assert nombre in respuesta


@pytest.mark.parametrize("tema", NUEVAS)
def test_api_y_dibujos_de_cada_celebracion(tema):
    assert cliente.post("/tematica", json={"tematica": tema}).json()["tematica"] == tema
    html = cliente.get("/").text
    assert f"body.tema-{tema} {{" in html                                   # colores
    for bloque in ("Object.assign(TEMATICAS", "Object.assign(NUCLEOS", "Object.assign(ESCENAS"):
        parte = html.split(bloque, 1)[1].split("});", 1)[0]
        assert re.search(rf"\b{tema}: ", parte), (bloque, tema)
    assert f"'{tema}'" in html.split("ORDEN_TEMATICAS.push(", 1)[1].split(")", 1)[0]


def test_animaciones_de_escuchar_pensar_y_hablar():
    html = cliente.get("/").text
    for pieza in ('class="onda"', 'class="radar"', 'class="orbita"', 'class="ecualizador"', 'class="ecualizador mini"',
                  'id="brilloEstado"', "document.body.dataset.estado = claseValida",
                  'body[data-estado="escuchando"] .ecualizador', ".estado-procesando .radar", "Azmuth está pensando"):
        assert pieza in html, pieza


def test_diseno_predeterminado_original():
    html = cliente.get("/").text
    assert "body:not(.tematica) .ring-3" in html and 'class="hex-nucleo"' in html and "@keyframes barrido" in html
