"""
sse.py — Lector de "Server-Sent Events" para las respuestas en tiempo real.

Groq, DeepSeek y Gemini mandan la respuesta por pedacitos con este formato:

    data: {"choices": [{"delta": {"content": "Hola"}}]}
    data: {"choices": [{"delta": {"content": ", señor"}}]}
    data: [DONE]

Así el chat del modo escritorio puede ir pintando el texto mientras la IA
lo escribe, en vez de esperar a que termine toda la respuesta.
"""
import json


def eventos(respuesta):
    """Recorre una respuesta de requests (stream=True) y devuelve cada evento JSON."""
    if not getattr(respuesta, "encoding", None):
        respuesta.encoding = "utf-8"  # sin esto, los acentos llegarían como bytes sueltos
    for linea in respuesta.iter_lines(decode_unicode=True):
        if not linea or not linea.startswith("data:"):
            continue
        dato = linea[5:].strip()
        if dato == "[DONE]":
            break
        try:
            yield json.loads(dato)
        except ValueError:
            continue
