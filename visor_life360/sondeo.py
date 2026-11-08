"""Pregunta a Life360 cada cierto tiempo, solo mientras alguien mira el mapa."""

import json
import time

from . import resumen, rutas
from .api import ErrorLife360
from .espera import espera_tras_error

REFRESCO = 30        # segundos entre consultas de ubicaciones
EXTRAS_CADA = 120    # chat, lugares y alertas: cada 2 minutos
SIN_VISTA = 120      # si nadie mira el mapa, deja de consultar
APAGAR_TRAS = 900    # y a los 15 minutos sin nadie, se cierra solo
