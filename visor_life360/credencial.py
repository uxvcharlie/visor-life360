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


class SinToken(TokenInvalido):
    """Todavía no se guardó ningún token."""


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


def guardar(texto):
    """Valida y guarda el token. Si no es válido, no toca el que ya había.

    Devuelve cuántos caracteres tiene el token guardado.
    """
    token = limpiar(texto)
    rutas.crear_carpeta()
    destino = rutas.archivo_token()
    temporal = destino.with_suffix(".tmp")
    mascara = os.umask(0o077) if sys.platform != "win32" else None
    try:
        temporal.write_text(token, encoding="ascii")
    finally:
        if mascara is not None:
            os.umask(mascara)
    os.replace(temporal, destino)
    return len(token)


def leer():
    """Devuelve el token guardado o lanza TokenInvalido con un mensaje claro."""
    archivo = rutas.archivo_token()
    if not archivo.exists():
        raise SinToken("Todavía no hay token: conecta tu cuenta desde el mapa (Cuenta de Life360).")
    try:
        contenido = archivo.read_text(encoding="ascii")
    except (UnicodeDecodeError, ValueError):
        raise TokenInvalido("El token guardado no es texto. Vuelve a correr: python visor.py token") from None
    return limpiar(contenido)


def borrar():
    """Borra el token guardado (por ejemplo, antes de prestar la compu).

    También borra la última foto del mapa, que trae las ubicaciones.
    """
    try:
        rutas.archivo_ultimo().unlink()
    except FileNotFoundError:
        pass
    try:
        rutas.archivo_token().unlink()
        return True
    except FileNotFoundError:
        return False
