"""Los comandos del visor.

    python visor.py              abre el mapa
    python visor.py token        guarda tu token (lo pegas y no se ve)
    python visor.py circulos     vuelve a pedir la lista de círculos
    python visor.py olvidar      borra tu token de esta compu
    python visor.py parar        cierra el visor que esté abierto
    python visor.py --demo       prueba el visor con datos inventados
"""

import argparse
import getpass
import json
import os
import sys
import tempfile
import urllib.request
import webbrowser

from . import __version__, credencial, rutas
from .api import Cliente

PUERTO = 8360
PUERTO_DEMO = 8361


def url(puerto):
    return f"http://127.0.0.1:{puerto}"


def llamar(puerto, ruta, metodo="GET"):
    """Habla con un visor que ya esté abierto. Devuelve None si no hay ninguno."""
    datos = b"{}" if metodo == "POST" else None
    cabeceras = {"content-type": "application/json", "x-visor-life360": "1"}
    req = urllib.request.Request(url(puerto) + ruta, data=datos, method=metodo, headers=cabeceras)
    try:
        with urllib.request.urlopen(req, timeout=3) as respuesta:
            return json.loads(respuesta.read() or b"{}")
    except (OSError, ValueError):
        return None
