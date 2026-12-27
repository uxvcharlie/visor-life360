"""Dónde guarda el visor su configuración, según el sistema."""

import os
import sys
from pathlib import Path

NOMBRE = "visor-life360"


def carpeta_config():
    """Carpeta del token y de los datos guardados.

    - Windows: %APPDATA%\\visor-life360
    - Linux: $XDG_CONFIG_HOME/visor-life360 (normalmente ~/.config/visor-life360)

    La variable de entorno VISOR_LIFE360_CONFIG la cambia por otra carpeta
    (la usan el modo demo y las pruebas para no tocar tu configuración).
    """
    propia = os.environ.get("VISOR_LIFE360_CONFIG")
    if propia:
        return Path(propia)
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / NOMBRE
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / NOMBRE


def archivo_token():
    """El token de tu sesión de Life360."""
    return carpeta_config() / "token"


def archivo_circulos():
    """La lista de tus círculos (Life360 limita mucho esa consulta)."""
    return carpeta_config() / "circulos.json"


def archivo_ultimo():
    """Lo último que se vio en el mapa, para mostrarlo al instante al abrir."""
    return carpeta_config() / "ultimo.json"


def borrar(*archivos):
    """Borra los que existan."""
    for archivo in archivos:
        try:
            archivo.unlink()
        except FileNotFoundError:
            pass


def crear_carpeta():
    """Crea la carpeta de configuración; en Linux, solo tú puedes entrar."""
    carpeta = carpeta_config()
    carpeta.mkdir(parents=True, exist_ok=True)
    if sys.platform != "win32":
        os.chmod(carpeta, 0o700)
    return carpeta
