"""Modo demo: una Life360 falsa con datos inventados.

Sirve para probar el visor sin cuenta, para las capturas del README y para
las pruebas automáticas. Escucha solo en 127.0.0.1: nada sale de tu compu.
Los nombres, teléfonos y lugares son inventados; el mapa está centrado en la
Puerta del Sol (Madrid), un lugar público.
"""

import json
import math
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "demo-token-0123456789abcdef"
CENTRO = (40.4168, -3.7038)
HACE_UN_ANIO = 365 * 24 * 3600


def ahora():
    return int(time.time())
