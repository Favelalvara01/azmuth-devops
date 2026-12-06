import os
import sys
import threading
import time

# --- Redirigir stdout/stderr si no hay consola (se ejecuta con pythonw) ---
# Bajo pythonw.exe, sys.stdout y sys.stderr son None (no hay consola). Como
# config.py y otros módulos usan print() para avisos (ej. si falta una API
# key en .env), sin esto la app truena en silencio al arrancar, antes de
# que aparezca cualquier ventana. Los mandamos a un archivo de log en vez
# de reescribir cada print() del proyecto uno por uno.
import rutas  # noqa: E402

if sys.stdout is None or sys.stderr is None:
    _carpeta_datos = rutas.CARPETA_DATOS
    os.makedirs(_carpeta_datos, exist_ok=True)
    _log_salida = open(os.path.join(_carpeta_datos, "salida.log"), "a", encoding="utf-8", buffering=1)
    sys.stdout = _log_salida
    sys.stderr = _log_salida

import webview

import chats
import config
import estado
import idioma
import monitoreo

# ARRANQUE RÁPIDO: aquí solo se importa lo ligero. La ventana aparece de
# inmediato con una pantalla de carga, y lo pesado (FastAPI + uvicorn, el
# motor de voz con numpy/sounddevice, el SDK de Anthropic) se importa en
# hilos de fondo. Antes todo se importaba ANTES de abrir la ventana, y al
# prender la PC (disco frío, OneDrive sincronizando, antivirus revisando
# cada archivo) eso tardaba muchísimo sin que se viera nada.

# Tamaño de la ventana en cada modo (ancho, alto)
TAMANOS = {"voz": (380, 560), "escritorio": (1100, 720)}

_CARPETA = rutas.CARPETA_APP
_RUTA_LOG = os.path.join(rutas.CARPETA_DATOS, "azmuth.log")


def _log_arranque(texto: str):
    try:
        os.makedirs(os.path.dirname(_RUTA_LOG), exist_ok=True)
        with open(_RUTA_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {texto}\n")
    except Exception:
        pass


# Pantalla de carga: HTML en línea, no necesita que el servidor ya exista
PANTALLA_CARGA = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{margin:0;height:100%;background:radial-gradient(circle,#022314 0%,#010c07 100%);
display:flex;align-items:center;justify-content:center;flex-direction:column;
font-family:'Courier New',monospace;color:#86efac;overflow:hidden}
.n{width:70px;height:70px;border-radius:50%;background:radial-gradient(circle,#00ff66 0%,#ff7700 100%);
box-shadow:0 0 25px #00ff66,0 0 50px #ff7700;animation:p 1.2s ease-in-out infinite}
.a{position:absolute;width:120px;height:120px;border-radius:50%;border:2px dashed;
border-color:#00ff66 transparent #00ff66 transparent;animation:g 3s linear infinite}
b{color:#facc15;letter-spacing:3px;margin-top:38px;font-size:15px}
span{font-size:11px;letter-spacing:2px;margin-top:6px}
@keyframes p{50%{transform:scale(1.12)}}@keyframes g{to{transform:rotate(360deg)}}
</style></head><body><div class="a"></div><div class="n"></div>
<b>AZMUTH OS</b><span>INICIANDO SISTEMA…</span></body></html>"""

_URL = f"http://127.0.0.1:{config.PUERTO_SERVIDOR}"


def iniciar_servidor():
    try:
        import uvicorn
        from servidor import app as servidor_app
        uvicorn.run(servidor_app, host="127.0.0.1", port=config.PUERTO_SERVIDOR, log_level="critical")
    except Exception as e:
        _log_arranque(f"Error arrancando el servidor: {e}")
        monitoreo.registrar_error("arranque del servidor", e)


def servidor_listo(espera_max: float = 60.0) -> bool:
    """Espera a que el servidor acepte conexiones (en vez de una pausa fija)."""
    import socket
    limite = time.time() + espera_max
    while time.time() < limite:
        try:
            with socket.create_connection(("127.0.0.1", config.PUERTO_SERVIDOR), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def iniciar_escucha_voz():
    """Arranca el bucle de voz en segundo plano (importa numpy, micrófono, IA...)."""
    try:
        import main
        main.iniciar()
    except Exception as e:
        _log_arranque(f"Error en el motor de voz: {e}")
        monitoreo.registrar_error("motor de voz", e)
        estado.log(f"Error en voz: {e}")


def _al_cerrar_ventana():
    os._exit(0)


def _precargar_apps_despues(segundos: float = 45):
    """El índice de apps instaladas recorre el disco: se deja para cuando la PC
    ya terminó de arrancar, para no competir con Windows al encender."""
    time.sleep(segundos)
    try:
        from skills import apps_instaladas
        apps_instaladas.precargar()
    except Exception as e:
        monitoreo.registrar_error("índice de apps", e)


def arrancar_en_segundo_plano(ventana):
    """Corre en un hilo aparte en cuanto la ventana ya está visible."""
    inicio = time.time()
    threading.Thread(target=iniciar_servidor, daemon=True).start()
    threading.Thread(target=iniciar_escucha_voz, daemon=True).start()
    threading.Thread(target=_precargar_apps_despues, daemon=True).start()
    if servidor_listo():
        ventana.load_url(_URL)
        _log_arranque(f"Interfaz lista en {time.time() - inicio:.1f} s")
    else:
        _log_arranque("El servidor no respondió a tiempo")


if __name__ == '__main__':
    _mutex_instancia = estado.asegurar_instancia_unica()
    monitoreo.instalar()

    # 1. Modo con el que se cerró la última vez (voz o escritorio)
    estado.set_modo(chats.obtener_ajuste("modo", "voz"))
    idioma.cargar()
    ancho, alto = TAMANOS.get(estado.obtener_modo(), TAMANOS["voz"])

    # 2. La ventana se crea YA, con la pantalla de carga (DEBE estar en el hilo principal).
    #    El servidor, la voz y el índice de apps arrancan en arrancar_en_segundo_plano().
    ventana = webview.create_window(
        'Azmuth OS - JARVIS',
        html=PANTALLA_CARGA,
        width=ancho,
        height=alto,
        min_size=(380, 520),
        background_color='#050b05',
        resizable=True,
    )
    ventana.events.closed += _al_cerrar_ventana

    def _al_cambiar_modo(modo):
        """Por voz, por el botón o escrito: la ventana se agranda para el chat
        o regresa a la ventana compacta del núcleo, y se recuerda el modo."""
        chats.guardar_ajuste("modo", modo)
        try:
            ventana.resize(*TAMANOS[modo])
        except Exception as e:
            _log_arranque(f"No pude redimensionar la ventana: {e}")

    estado.al_cambiar_modo(_al_cambiar_modo)

    webview.start(arrancar_en_segundo_plano, (ventana,))
