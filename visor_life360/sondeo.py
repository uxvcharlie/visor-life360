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


def cargar_circulos(cliente):
    """La lista de círculos casi no cambia y Life360 limita mucho esa consulta,
    así que se guarda en disco. `python visor.py circulos` la vuelve a pedir."""
    archivo = rutas.archivo_circulos()
    if archivo.exists():
        try:
            return json.loads(archivo.read_text(encoding="utf-8"))
        except ValueError:
            pass
    circulos = [{"id": c["id"], "nombre": c.get("name") or "Círculo"} for c in cliente.circulos()]
    rutas.crear_carpeta()
    archivo.write_text(json.dumps(circulos, ensure_ascii=False, indent=2), encoding="utf-8")
    return circulos
