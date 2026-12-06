"""
Casos de prueba automatizados con Selenium (CP-SEL-01 a CP-SEL-12).

Cada prueba abre la interfaz web de Azmuth en Chrome y verifica, desde el
punto de vista del usuario, un requisito funcional (RF) o no funcional (RNF)
del informe de calidad. Las capturas quedan en reports/selenium/.
"""
import time

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import chats
import config
import estado
import idioma
import servidor

pytestmark = [pytest.mark.selenium, pytest.mark.sistema]

ESPERA = 10


def _abrir(navegador, url):
    navegador.get(url)
    WebDriverWait(navegador, ESPERA).until(
        lambda d: d.execute_script("return document.readyState") == "complete")
    time.sleep(0.4)  # deja que el JS pida /estado, /idioma, /tematica


def _boton(navegador, texto, contenedor="body"):
    """Botón VISIBLE cuyo texto contiene `texto` (hay botones repetidos en ambas vistas)."""
    def buscar(d):
        for b in d.find_elements(By.CSS_SELECTOR, f"{contenedor} button"):
            if texto in b.text and b.is_displayed():
                return b
        return False
    return WebDriverWait(navegador, ESPERA).until(buscar)


def _ir_a_escritorio(navegador, url):
    _abrir(navegador, url)
    _boton(navegador, "MODO ESCRITORIO", "#vistaVoz").click()
    WebDriverWait(navegador, ESPERA).until(
        lambda d: "modo-escritorio" in d.find_element(By.TAG_NAME, "body").get_attribute("class"))
    WebDriverWait(navegador, ESPERA).until(EC.visibility_of_element_located((By.ID, "textoEntrada")))


def _escribir_y_enviar(navegador, texto):
    caja = navegador.find_element(By.ID, "textoEntrada")
    caja.clear()
    caja.send_keys(texto)
    caja.send_keys(Keys.ENTER)


def _respuestas(navegador):
    return [b.text for b in navegador.find_elements(By.CSS_SELECTOR, "#columnaMensajes .msg.assistant .burbuja")]


# --------------------------------------------------------------- CP-SEL-01
def test_carga_inicial_y_tiempo_de_respuesta(navegador, servidor_vivo, evidencia):
    """RF-01 / RNF-01: la interfaz carga en menos de 3 s y muestra el núcleo en reposo."""
    _abrir(navegador, servidor_vivo)
    titulo = navegador.find_element(By.CSS_SELECTOR, "#vistaVoz h1").text
    assert titulo == "AZMUTH OS ONLINE"
    assert navegador.find_element(By.ID, "reactorContainer").is_displayed()
    WebDriverWait(navegador, ESPERA).until(
        EC.text_to_be_present_in_element((By.ID, "statusText"), "EN ESPERA"))
    ms = navegador.execute_script(
        "const n = performance.getEntriesByType('navigation')[0]; return n.loadEventEnd - n.startTime;")
    evidencia("pantalla_inicial")
    assert 0 < ms < 3000, f"La página tardó {ms:.0f} ms (umbral 3000 ms)"


# --------------------------------------------------------------- CP-SEL-02
def test_cambio_a_modo_escritorio_por_boton(navegador, servidor_vivo, evidencia):
    """RF-02: el botón MODO ESCRITORIO abre el chat escrito y el backend lo registra."""
    _ir_a_escritorio(navegador, servidor_vivo)
    assert estado.obtener_modo() == "escritorio"
    assert navegador.find_element(By.ID, "vistaEscritorio").is_displayed()
    assert not navegador.find_element(By.ID, "vistaVoz").is_displayed()
    evidencia("modo_escritorio")


# --------------------------------------------------------------- CP-SEL-03
def test_chat_con_ia_responde_en_tiempo_real(navegador, servidor_vivo, evidencia):
    """RF-03: un mensaje libre se contesta con la IA por pedazos y queda guardado en SQLite."""
    _ir_a_escritorio(navegador, servidor_vivo)
    _escribir_y_enviar(navegador, "Explícame qué es la integración continua")
    WebDriverWait(navegador, ESPERA).until(
        lambda d: any("cada cambio automáticamente" in r for r in _respuestas(d)))
    usuario = navegador.find_elements(By.CSS_SELECTOR, "#columnaMensajes .msg.user .burbuja")
    assert usuario and "integración continua" in usuario[-1].text
    # La negrita del Markdown se pinta como <strong>
    assert navegador.find_elements(By.CSS_SELECTOR, "#columnaMensajes .msg.assistant strong")
    evidencia("respuesta_ia")
    guardados = chats.obtener_mensajes(chats.obtener_activo())
    assert [m["rol"] for m in guardados][-2:] == ["user", "assistant"]


# --------------------------------------------------------------- CP-SEL-04
def test_skill_local_responde_sin_ia(navegador, servidor_vivo, evidencia):
    """RF-04: los comandos conocidos ("qué hora es") los resuelve una skill local."""
    _ir_a_escritorio(navegador, servidor_vivo)
    _escribir_y_enviar(navegador, "qué hora es")
    WebDriverWait(navegador, ESPERA).until(lambda d: any(r.startswith("Son las") for r in _respuestas(d)))
    evidencia("skill_hora")


# --------------------------------------------------------------- CP-SEL-05
def test_mensaje_vacio_no_se_envia(navegador, servidor_vivo, evidencia):
    """RF-05 (valor límite): un mensaje con solo espacios no genera burbujas ni petición."""
    _ir_a_escritorio(navegador, servidor_vivo)
    antes = len(navegador.find_elements(By.CSS_SELECTOR, "#columnaMensajes .msg"))
    navegador.find_element(By.ID, "textoEntrada").send_keys("     ")
    navegador.find_element(By.ID, "btnEnviar").click()
    time.sleep(0.8)
    assert len(navegador.find_elements(By.CSS_SELECTOR, "#columnaMensajes .msg")) == antes
    evidencia("mensaje_vacio")


# --------------------------------------------------------------- CP-SEL-06
def test_crear_nuevo_chat(navegador, servidor_vivo, evidencia):
    """RF-06: "+ Nuevo chat" agrega una conversación a la barra lateral."""
    _ir_a_escritorio(navegador, servidor_vivo)
    _escribir_y_enviar(navegador, "qué hora es")
    WebDriverWait(navegador, ESPERA).until(lambda d: _respuestas(d))
    antes = len(chats.listar_chats())
    _boton(navegador, "Nuevo chat").click()
    WebDriverWait(navegador, ESPERA).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, "#listaChats .chat-item")) == antes + 1)
    assert navegador.find_element(By.CSS_SELECTOR, "#listaChats .chat-item.activo")
    evidencia("nuevo_chat")


# --------------------------------------------------------------- CP-SEL-07
def test_cambio_de_idioma_a_ingles(navegador, servidor_vivo, evidencia):
    """RF-07: el botón de idioma traduce la interfaz y el backend cambia a inglés."""
    try:
        _abrir(navegador, servidor_vivo)
        _boton(navegador, "ENGLISH", "#vistaVoz").click()
        WebDriverWait(navegador, ESPERA).until(lambda d: idioma.obtener() == "en")
        _boton(navegador, "DESKTOP MODE", "#vistaVoz")
        _boton(navegador, "ESPAÑOL", "#vistaVoz")
        evidencia("interfaz_en_ingles")
    finally:
        idioma.cambiar("es", guardar=False)


# --------------------------------------------------------------- CP-SEL-08
def test_panel_de_personalizacion_abre_y_cierra(navegador, servidor_vivo, evidencia):
    """RF-08 (usabilidad): el panel ⚙ se abre, muestra sus secciones y se cierra con ✕."""
    _ir_a_escritorio(navegador, servidor_vivo)
    _boton(navegador, "PERSONALIZAR", ".lateral").click()
    panel = WebDriverWait(navegador, ESPERA).until(EC.visibility_of_element_located((By.ID, "panelAjustes")))
    contenido = panel.text.lower()
    assert "personalizar" in contenido and "apariencia" in contenido
    evidencia("panel_personalizar")
    panel.find_element(By.CSS_SELECTOR, ".panel-cab button").click()
    WebDriverWait(navegador, ESPERA).until(EC.invisibility_of_element_located((By.ID, "panelAjustes")))


# --------------------------------------------------------------- CP-SEL-09
def test_cambio_de_tematica(navegador, servidor_vivo, evidencia):
    """RF-09: el botón 🎨 de temática recorre las temáticas (auto → normal → halloween)."""
    import tematicas
    try:
        _abrir(navegador, servidor_vivo)
        boton = navegador.find_element(By.CSS_SELECTOR, "#vistaVoz .btn-tema")
        assert "AUTO" in boton.text
        boton.click()
        WebDriverWait(navegador, ESPERA).until(lambda d: tematicas.preferencia() == "normal")
        boton.click()
        WebDriverWait(navegador, ESPERA).until(lambda d: "HALLOWEEN" in boton.text)
        WebDriverWait(navegador, ESPERA).until(
            lambda d: "tema-halloween" in d.find_element(By.TAG_NAME, "body").get_attribute("class"))
        time.sleep(0.6)
        evidencia("tematica_halloween")
    finally:
        tematicas.cambiar("auto", guardar=False)


# --------------------------------------------------------------- CP-SEL-10
def test_regreso_a_modo_voz(navegador, servidor_vivo, evidencia):
    """RF-02: desde el chat escrito se regresa a la ventana compacta de voz."""
    _ir_a_escritorio(navegador, servidor_vivo)
    _boton(navegador, "MODO VOZ", ".lateral").click()
    WebDriverWait(navegador, ESPERA).until(EC.visibility_of_element_located((By.ID, "reactorContainer")))
    assert estado.obtener_modo() == "voz"
    evidencia("modo_voz")


# --------------------------------------------------------------- CP-SEL-11
def test_acceso_remoto_exige_token_y_lo_quita_de_la_url(navegador, servidor_vivo, evidencia, monkeypatch):
    """RNF-03 (seguridad): sin token la API responde 401; con ?token= entra y el
    token desaparece de la barra de direcciones (no queda en historial ni capturas)."""
    monkeypatch.setattr(config, "TOKEN_REMOTO", "token-de-prueba-123")
    monkeypatch.setattr(config, "EXIGIR_TOKEN_EN_RED", True)
    monkeypatch.setattr(servidor, "_LOCALES", ())  # el navegador cuenta como equipo de la red
    navegador.delete_all_cookies()
    _abrir(navegador, servidor_vivo + "/estado")
    assert "Token inválido" in navegador.find_element(By.TAG_NAME, "body").text
    evidencia("sin_token_401")
    _abrir(navegador, servidor_vivo + "/?token=token-de-prueba-123")
    WebDriverWait(navegador, ESPERA).until(lambda d: "token=" not in d.current_url)
    assert navegador.find_element(By.CSS_SELECTOR, "#vistaVoz h1").text == "AZMUTH OS ONLINE"
    evidencia("con_token")


# --------------------------------------------------------------- CP-SEL-12
def test_chat_no_ejecuta_html_inyectado(navegador, servidor_vivo, evidencia):
    """RNF-03 (seguridad, XSS): el HTML escrito en el chat se muestra como texto y no se ejecuta."""
    _ir_a_escritorio(navegador, servidor_vivo)
    ataque = '<img src=x onerror="window.__xss=1">hola'
    _escribir_y_enviar(navegador, ataque)
    WebDriverWait(navegador, ESPERA).until(lambda d: _respuestas(d))
    assert navegador.execute_script("return window.__xss === undefined")
    usuario = navegador.find_elements(By.CSS_SELECTOR, "#columnaMensajes .msg.user .burbuja")
    assert "<img" in usuario[-1].text
    evidencia("xss_bloqueado")
