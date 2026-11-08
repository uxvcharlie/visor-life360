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
