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


def validar(estado, cid, texto, para):
    """Devuelve (código, error) si algo está mal, o None si se puede mandar."""
    circulo = estado.circulo(cid)
    if circulo is None:
        return 400, {"error": "Ese círculo no existe"}
    if not isinstance(texto, str) or not texto.strip() or len(texto) > LARGO_MAX:
        return 400, {"error": f"El mensaje debe tener entre 1 y {LARGO_MAX} caracteres"}
    otros = {m["id"] for m in circulo["miembros"]} - {estado.yo}
    if not isinstance(para, list) or not set(para) <= otros:
        return 400, {"error": "Destinatario inválido"}
    # Si Life360 ignorara el destinatario, un privado le llegaría a todo el
    # círculo. En un círculo de 2 (tú + 1) da igual, por eso ahí se comprueba.
    if para and len(otros) > 1 and not privados_comprobados():
        return 409, {"error": "Primero comprueba los privados: manda uno en un círculo de 2 personas."}
    return None


def enviar(cliente, estado, cid, texto, para=None):
    """Valida y manda. Devuelve (código HTTP, respuesta para la página)."""
    para = para if para is not None else []
    problema = validar(estado, cid, texto, para)
    if problema:
        return problema
    texto = texto.strip()
    try:
        cliente.enviar_mensaje(cid, texto, para)
    except ErrorLife360 as e:
        return 502, {"error": str(e)}
    respuesta = {"ok": True}
    if para and not privados_comprobados():
        try:
            funciona = comprobar_privado(cliente, cid, estado.yo, texto, para)
        except ErrorLife360:
            funciona = None
        if funciona is not None:
            guardar_comprobacion(funciona)
        respuesta["comprobacion"] = funciona
    estado.forzar.set()  # trae el chat otra vez para que se vea lo que mandaste
    return 200, respuesta
