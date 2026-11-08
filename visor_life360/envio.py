"""Mandar mensajes y Quick Notes, con las comprobaciones de seguridad."""

import json
import time

from . import rutas
from .api import ErrorLife360

LARGO_MAX = 200


def privados_comprobados():
    """True si ya se vio que Life360 respeta a quién va un mensaje privado."""
    try:
        datos = json.loads(rutas.archivo_privados().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return datos.get("funciona") is True
