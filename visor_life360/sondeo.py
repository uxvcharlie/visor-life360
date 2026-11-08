"""Pregunta a Life360 cada cierto tiempo, solo mientras alguien mira el mapa."""

import json
import time

from . import resumen, rutas
from .api import ErrorLife360
from .espera import espera_tras_error
