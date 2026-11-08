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


def guardar_comprobacion(funciona):
    rutas.crear_carpeta()
    datos = {"funciona": funciona, "fecha": time.strftime("%Y-%m-%d %H:%M:%S")}
    rutas.archivo_privados().write_text(json.dumps(datos), encoding="utf-8")


def comprobar_privado(cliente, cid, yo, texto, para):
    """Busca el mensaje recién mandado y mira si Life360 guardó el destinatario.

    Devuelve True o False, o None si no lo encontró.
    """
    for m in cliente.mensajes(cid, 10).get("messages", []):
        if m.get("userId") == yo and (m.get("text") or "").strip() == texto:
            return set(para) <= set(m.get("toUserId") or [])
    return None
