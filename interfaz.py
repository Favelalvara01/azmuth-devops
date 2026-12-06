"""
interfaz.py — Personalización del modo escritorio (colores, fondo, letra, burbujas
y comportamiento). Se guarda en la tabla "ajustes" de datos/azmuth.db como JSON,
así se conserva aunque se cierre Azmuth (la ventana de PyWebView no guarda el
localStorage entre sesiones).

Solo se aceptan valores conocidos: cualquier otra cosa se ignora y se queda el
valor por defecto, así una petición rara nunca deja la interfaz rota.
"""
import json
import os
import re

import chats
import rutas

CLAVE = "interfaz"
RUTA_FONDO = os.path.join(rutas.CARPETA_DATOS, "fondo.jpg")

# valor por defecto + valores permitidos (tupla) o rango (min, max) para números
OPCIONES = {
    "tema": ("oscuro", ("oscuro", "claro")),
    "paleta": ("auto", ("auto", "esmeralda", "oceano", "violeta", "atardecer", "rosa", "grafito", "personalizado")),
    "acento": ("#22c55e", None),                     # color propio (#rrggbb) de la paleta "personalizado"
    "fondo": ("degradado", ("degradado", "solido", "imagen")),
    "oscurecer_fondo": (55, (0, 90)),                # % de oscuridad encima de la imagen de fondo
    "fuente": ("sistema", ("sistema", "moderna", "redondeada", "serif", "mono", "retro")),
    "tam_letra": (14.5, (12, 20)),
    "densidad": ("normal", ("compacta", "normal", "amplia")),
    "burbujas": ("redondeadas", ("redondeadas", "cuadradas", "globos", "minimal")),
    "avatar": (True, None),
    "ancho_chat": ("normal", ("normal", "ancho", "completo")),
    "enviar_con": ("enter", ("enter", "ctrl_enter")),
    "sonido": (False, None),
    "animaciones": (True, None),
    "conversacion_continua": (True, None),
}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def por_defecto() -> dict:
    return {clave: valor for clave, (valor, _) in OPCIONES.items()}


def _limpiar(clave, valor):
    """Devuelve el valor válido, o None si no se acepta."""
    defecto, permitido = OPCIONES[clave]
    if isinstance(defecto, bool):
        return valor if isinstance(valor, bool) else None
    if clave == "acento":
        return valor.lower() if isinstance(valor, str) and _HEX.match(valor) else None
    if isinstance(defecto, (int, float)):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            return None
        minimo, maximo = permitido
        return type(defecto)(min(max(valor, minimo), maximo))
    return valor if valor in permitido else None


def obtener() -> dict:
    preferencias = por_defecto()
    try:
        guardadas = json.loads(chats.obtener_ajuste(CLAVE, "{}") or "{}")
    except ValueError:
        guardadas = {}
    if isinstance(guardadas, dict):
        for clave, valor in guardadas.items():
            if clave in OPCIONES and _limpiar(clave, valor) is not None:
                preferencias[clave] = _limpiar(clave, valor)
    preferencias["hay_fondo"] = os.path.isfile(RUTA_FONDO)
    return preferencias


def guardar(cambios: dict) -> dict:
    """Aplica solo los cambios válidos y devuelve las preferencias completas."""
    actuales = {k: v for k, v in obtener().items() if k in OPCIONES}
    for clave, valor in (cambios or {}).items():
        if clave in OPCIONES:
            limpio = _limpiar(clave, valor)
            if limpio is not None:
                actuales[clave] = limpio
    chats.guardar_ajuste(CLAVE, json.dumps(actuales))
    return obtener()


def restablecer() -> dict:
    chats.guardar_ajuste(CLAVE, json.dumps(por_defecto()))
    return obtener()


def conversacion_continua() -> bool:
    """La usa el motor de voz: ¿seguir escuchando después de responder?"""
    return bool(obtener().get("conversacion_continua", True))


def guardar_fondo(dato: str):
    """Guarda la imagen de fondo del chat (datos/fondo.jpg)."""
    import adjuntos
    adjuntos.guardar_imagen(dato, max_lado=2560, destino=RUTA_FONDO)
    return obtener()


def borrar_fondo():
    if os.path.isfile(RUTA_FONDO):
        os.remove(RUTA_FONDO)
    return obtener()
