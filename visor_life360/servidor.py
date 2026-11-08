"""Servidor web local: sirve la página y la pequeña API que usa el mapa.

Solo escucha en 127.0.0.1, así que nadie más en tu red lo puede abrir.
El token nunca llega al navegador: solo este servidor habla con Life360.
"""

import json
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__, envio, sondeo
from .estado import Estado

WEB = Path(__file__).resolve().parent / "web"
TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}
LARGO_MAX_PETICION = 4096
CABECERA_PROPIA = "x-visor-life360"
