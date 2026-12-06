"""
adjuntos.py — Fotos que el usuario manda en el chat del modo escritorio.

Cada imagen se revisa (que de verdad sea una imagen), se gira según su EXIF,
se achica a un tamaño razonable para la IA (máx. 1600 px por lado) y se guarda
como JPEG en datos/adjuntos/ con un nombre aleatorio. En la base de datos solo
se guarda ese nombre (columna "imagen" de la tabla mensajes).
"""
import base64
import io
import os
import re
import uuid

import rutas

CARPETA = os.path.join(rutas.CARPETA_DATOS, "adjuntos")
MAX_LADO = 1600
MAX_BYTES = 12 * 1024 * 1024          # 12 MB del archivo original
_NOMBRE_VALIDO = re.compile(r"^[0-9a-f]{32}\.jpg$")


class ImagenInvalida(ValueError):
    pass


def _decodificar(dato: str) -> bytes:
    """Acepta base64 puro o un data URL ("data:image/png;base64,....")."""
    dato = (dato or "").strip()
    if dato.startswith("data:"):
        dato = dato.split(",", 1)[-1]
    try:
        crudo = base64.b64decode(dato, validate=True)
    except Exception:
        raise ImagenInvalida("La imagen no se pudo leer.")
    if not crudo:
        raise ImagenInvalida("La imagen está vacía.")
    if len(crudo) > MAX_BYTES:
        raise ImagenInvalida("La imagen es demasiado grande (máximo 12 MB).")
    return crudo


def guardar_imagen(dato: str, max_lado: int = MAX_LADO, destino=None) -> str:
    """Valida, achica y guarda la imagen. Devuelve el nombre del archivo.
    Con `destino` se guarda en esa ruta exacta (ej. el fondo del chat)."""
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 60_000_000          # evita "bombas" de descompresión
    crudo = _decodificar(dato)
    try:
        Image.open(io.BytesIO(crudo)).verify()
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(crudo)))
        img.load()
    except Exception:
        raise ImagenInvalida("El archivo no es una imagen válida.")
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        fondo = Image.new("RGB", img.size, (255, 255, 255))
        fondo.paste(img, mask=img.split()[-1])   # lo transparente queda blanco, no negro
        img = fondo
    elif img.mode != "RGB":
        img = img.convert("RGB")
    img.thumbnail((max_lado, max_lado))
    if destino is None:
        destino = os.path.join(CARPETA, uuid.uuid4().hex + ".jpg")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    img.save(destino, "JPEG", quality=85, optimize=True)
    return os.path.basename(destino)


def ruta(nombre: str):
    """Ruta del archivo si el nombre es válido y existe (evita ../ y similares)."""
    if not nombre or not _NOMBRE_VALIDO.match(nombre):
        return None
    camino = os.path.join(CARPETA, nombre)
    return camino if os.path.isfile(camino) else None


def como_bloque(nombre: str):
    """La imagen en el formato de mensajes de Claude (Gemini lo convierte solo)."""
    camino = ruta(nombre)
    if not camino:
        return None
    with open(camino, "rb") as f:
        datos = base64.b64encode(f.read()).decode("ascii")
    return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": datos}}


def borrar(nombres):
    for nombre in nombres:
        camino = ruta(nombre)
        if camino:
            try:
                os.remove(camino)
            except OSError:
                pass
