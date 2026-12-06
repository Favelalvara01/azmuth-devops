"""
seguridad.py — Defensas del servidor web de Azmuth frente a abusos.

  * Límite de peticiones (rate limiting) por cliente, con ventana deslizante.
  * Límite aparte para el chat escrito: cada mensaje gasta créditos de la IA.
  * Bloqueo temporal de quien falla el token muchas veces (fuerza bruta / bots).
  * Cabeceras de seguridad HTTP que se agregan a todas las respuestas.

La ventana local (127.0.0.1) nunca se limita: solo se cuentan los clientes que
llegan por Ngrok o por la red (VM / Docker). Todo vive en memoria y sin
librerías extra, para no cambiar las dependencias ni el empaquetado .exe.
"""
import threading
import time
from collections import defaultdict, deque

import config

LOCALES = ("127.0.0.1", "::1", "localhost")

# Cabeceras que se agregan a TODAS las respuestas. La CSP no restringe los
# scripts en línea (la interfaz los usa), solo cierra lo que no se necesita.
CABECERAS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'",
    "Permissions-Policy": "camera=(), geolocation=(), payment=(), usb=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "X-Robots-Tag": "noindex, nofollow",
}
HSTS = "max-age=31536000"


class LimitadorTasa:
    """Cuenta eventos por clave (IP) en una ventana deslizante de N segundos."""

    def __init__(self, ventana_seg: float):
        self.ventana = ventana_seg
        self._eventos = defaultdict(deque)
        self._candado = threading.Lock()

    def _limpiar(self, cola, ahora):
        while cola and ahora - cola[0] >= self.ventana:
            cola.popleft()

    def registrar(self, clave: str, limite: int) -> float:
        """Anota un evento. Devuelve 0 si se permite, o los segundos a esperar si ya
        se pasó del límite (en ese caso el evento NO se anota)."""
        if limite <= 0:
            return 0.0
        ahora = time.monotonic()
        with self._candado:
            cola = self._eventos[clave]
            self._limpiar(cola, ahora)
            if len(cola) >= limite:
                return max(1.0, self.ventana - (ahora - cola[0]))
            cola.append(ahora)
            return 0.0

    def cuenta(self, clave: str) -> int:
        with self._candado:
            cola = self._eventos.get(clave)
            if not cola:
                return 0
            self._limpiar(cola, time.monotonic())
            return len(cola)

    def olvidar(self, clave: str):
        with self._candado:
            self._eventos.pop(clave, None)

    def reiniciar(self):
        with self._candado:
            self._eventos.clear()


general = LimitadorTasa(60)            # todas las peticiones de un cliente remoto
mensajes = LimitadorTasa(60)           # mensajes al chat (gastan la API de IA)
fallos_token = LimitadorTasa(600)      # intentos con token incorrecto (10 min)
_bloqueados = {}                       # ip -> instante en que se desbloquea
_candado_bloqueo = threading.Lock()


def reiniciar():
    """Borra todos los contadores (lo usan las pruebas)."""
    for limitador in (general, mensajes, fallos_token):
        limitador.reiniciar()
    with _candado_bloqueo:
        _bloqueados.clear()


def ip_cliente(request) -> str:
    """IP real del cliente. Detrás de Ngrok es la última de X-Forwarded-For
    (la que agrega Ngrok; las anteriores las puede inventar el cliente)."""
    reenviada = request.headers.get("x-forwarded-for", "")
    if reenviada:
        return reenviada.split(",")[-1].strip() or "desconocida"
    return request.client.host if request.client else "desconocida"


def es_local(request) -> bool:
    """La ventana de escritorio: misma máquina y sin pasar por Ngrok."""
    if "x-forwarded-for" in request.headers or "ngrok-trace-id" in request.headers:
        return False
    host = request.client.host if request.client else ""
    return host in LOCALES


def es_mensaje_de_chat(request) -> bool:
    partes = request.url.path.strip("/").split("/")
    return (request.method == "POST" and len(partes) in (3, 4) and partes[0] == "chats" and partes[2] == "mensajes"
            and (len(partes) == 3 or partes[3] == "flujo"))


def segundos_bloqueado(ip: str) -> float:
    with _candado_bloqueo:
        hasta = _bloqueados.get(ip)
        if hasta is None:
            return 0.0
        restante = hasta - time.monotonic()
        if restante <= 0:
            del _bloqueados[ip]
            return 0.0
        return restante


def registrar_fallo_token(ip: str) -> bool:
    """Anota un token incorrecto. Devuelve True si con este fallo la IP queda bloqueada."""
    maximo = config.INTENTOS_TOKEN_MAX
    if maximo <= 0:
        return False
    fallos_token.registrar(ip, maximo + 1)
    if fallos_token.cuenta(ip) >= maximo:
        with _candado_bloqueo:
            _bloqueados[ip] = time.monotonic() + config.BLOQUEO_TOKEN_MIN * 60
        fallos_token.olvidar(ip)
        return True
    return False


def limpiar_fallos(ip: str):
    fallos_token.olvidar(ip)


def agregar_cabeceras(request, respuesta):
    for nombre, valor in CABECERAS.items():
        respuesta.headers.setdefault(nombre, valor)
    if request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").lower() == "https":
        respuesta.headers.setdefault("Strict-Transport-Security", HSTS)
    return respuesta
