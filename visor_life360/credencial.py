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
