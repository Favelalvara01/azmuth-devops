"""
Pruebas de AUTOMATIZACIÓN con Selenium WebDriver (Google Chrome real).

A diferencia de las pruebas de tests/ (que llaman a las funciones o a la
API con TestClient), aquí un navegador de verdad abre la interfaz web de
Azmuth y la usa como lo haría una persona: da clic en los botones,
escribe en el chat y lee lo que aparece en pantalla.

- El servidor FastAPI real (servidor.py) se levanta con uvicorn en un
  puerto libre de 127.0.0.1, dentro de este mismo proceso.
- La IA se SIMULA (no se gasta ninguna clave): responde por pedazos, igual
  que en el chat en tiempo real.
- Cada prueba guarda capturas de pantalla como evidencia en
  reports/selenium/ (se usan en el informe de calidad).
- Si no hay Chrome en la máquina (por ejemplo dentro del contenedor
  Docker), estas pruebas se OMITEN en vez de fallar.

Ejecutar:   python -m pytest tests/selenium -v
Con ventana visible:  set SELENIUM_VISIBLE=1  (Windows) antes de correrlas.
"""
import os
import socket
import threading
import time

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CARPETA_EVIDENCIAS = os.path.join(RAIZ, "reports", "selenium")


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def servidor_vivo():
    """Levanta servidor.py con uvicorn en segundo plano y devuelve su URL."""
    uvicorn = pytest.importorskip("uvicorn")
    import servidor

    puerto = _puerto_libre()
    cfg = uvicorn.Config(servidor.app, host="127.0.0.1", port=puerto, log_level="warning")
    srv = uvicorn.Server(cfg)
    hilo = threading.Thread(target=srv.run, daemon=True)
    hilo.start()
    limite = time.time() + 15
    while not srv.started and time.time() < limite:
        time.sleep(0.05)
    if not srv.started:
        pytest.skip("No se pudo iniciar el servidor de Azmuth")
    yield f"http://127.0.0.1:{puerto}"
    srv.should_exit = True
    hilo.join(timeout=5)


def _crear_driver():
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service

    opciones = webdriver.ChromeOptions()
    if os.getenv("SELENIUM_VISIBLE") != "1":
        opciones.add_argument("--headless=new")
    for arg in ("--no-sandbox", "--disable-dev-shm-usage", "--window-size=1366,800",
                "--lang=es-MX", "--autoplay-policy=no-user-gesture-required"):
        opciones.add_argument(arg)
    servicio = None
    try:  # en Linux sin internet se usa el chromedriver empaquetado en PyPI
        from chromedriver_py import binary_path
        servicio = Service(executable_path=binary_path)
    except ImportError:
        servicio = Service()  # Selenium Manager descarga el driver correcto
    return webdriver.Chrome(options=opciones, service=servicio)


@pytest.fixture(scope="module")
def navegador():
    """Un solo Chrome para todo el módulo (abre más rápido). Se cierra al terminar
    para que la página no siga consultando al servidor durante otras pruebas."""
    pytest.importorskip("selenium")
    try:
        driver = _crear_driver()
    except Exception as e:  # sin Chrome instalado
        pytest.skip(f"Chrome/WebDriver no disponible: {e}")
    driver.set_page_load_timeout(30)
    driver.set_window_size(1366, 860)
    yield driver
    driver.quit()


@pytest.fixture(autouse=True)
def entorno_ui(monkeypatch):
    """IA simulada, sin voz y estado inicial limpio en cada prueba."""
    import cerebro
    import estado
    import servidor

    def ia_falsa(texto_usuario, mensajes, modo="escritorio"):
        for pedazo in ("La **integración continua** ", "compila y prueba ", "cada cambio automáticamente."):
            time.sleep(0.05)
            yield pedazo

    monkeypatch.setattr(cerebro, "preguntar_flujo", ia_falsa)
    monkeypatch.setattr(servidor, "_hablar_en_segundo_plano", lambda respuesta: None)
    estado._modo_actual = "voz"
    yield
    estado._modo_actual = "voz"


@pytest.fixture(autouse=True)
def pagina_en_blanco_al_terminar(request):
    """Al terminar cada prueba se deja about:blank: la interfaz deja de consultar
    /estado y /tematica y no altera el estado de la prueba siguiente."""
    yield
    if "navegador" in request.fixturenames:
        request.getfixturevalue("navegador").get("about:blank")


@pytest.fixture
def evidencia(navegador, request):
    """evidencia("paso") guarda reports/selenium/<prueba>__<paso>.png"""
    os.makedirs(CARPETA_EVIDENCIAS, exist_ok=True)
    nombre = request.node.name.replace("test_", "", 1)

    def capturar(paso: str) -> str:
        ruta = os.path.join(CARPETA_EVIDENCIAS, f"{nombre}__{paso}.png")
        navegador.save_screenshot(ruta)
        return ruta
    return capturar
