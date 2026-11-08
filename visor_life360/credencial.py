"""Leer, validar y guardar el token de Life360 (la cookie LIFE360_AUTH_TOKEN).

El archivo se llama credencial.py y no token.py para no tapar el módulo
`token` de Python.
"""

import os
import re
import sys
import urllib.parse

from . import rutas

FORMATO = re.compile(r"[A-Za-z0-9._~+/=-]{20,4096}")
PREFIJOS = ("LIFE360_AUTH_TOKEN=", "Bearer ", "bearer ")


class TokenInvalido(ValueError):
    """El texto no tiene forma de token, o no hay token guardado."""


def limpiar(texto):
    """Devuelve el token limpio.

    Acepta el valor tal cual o como suele quedar al copiarlo:
    'LIFE360_AUTH_TOKEN=abc', 'Bearer abc', entre comillas, con espacios,
    con un salto de línea al final o con caracteres escapados como %2B.
    Un token nunca lleva espacios en medio: si los trae, no es un token.
    """
    t = urllib.parse.unquote((texto or "").strip())
    for prefijo in PREFIJOS:
        if t.startswith(prefijo):
            t = t[len(prefijo):]
    t = t.strip().strip("\"'").rstrip(";").strip()
    if not FORMATO.fullmatch(t):
        raise TokenInvalido("Eso no parece un token: copia solo el valor de LIFE360_AUTH_TOKEN.")
    return t
