"""Conectar y olvidar la cuenta de Life360 desde la página, sin terminal."""

from . import credencial
from .api import Cliente, ErrorLife360


def conectar(cliente, estado, texto, demo=False):
    """Prueba el token con Life360 y, si lo acepta, lo guarda.

    Devuelve (código HTTP, respuesta). Nunca devuelve el token. Si Life360 lo
    rechaza, no se guarda y el anterior sigue igual.
    """
    if demo:
        return 400, {"error": "En el modo demo no hace falta token.", "clave": "token_demo"}
    try:
        limpio = credencial.limpiar(texto if isinstance(texto, str) else "")
    except credencial.TokenInvalido as e:
        return 400, {"error": str(e), "clave": "token_formato"}
    prueba = Cliente(base=cliente.base, leer_token=lambda: limpio, tiempo=10)
    try:
        yo = prueba.yo()
    except ErrorLife360 as e:
        if e.status == 401:
            return 400, {"error": "Life360 no aceptó ese token.", "clave": "token_rechazado"}
        return 502, {"error": str(e), "clave": e.clave, "datos": {"status": e.status}}
    finally:
        prueba.cerrar()
    nuevo = yo.get("id")
    # Primero el token y después la sesión: al revés, una consulta que empiece justo en medio
    # usaría el token anterior y sus ubicaciones pasarían por las de la cuenta nueva
    credencial.guardar(limpio)
    if nuevo and nuevo != estado.yo:
        estado.nueva_sesion()  # otra cuenta: los círculos y la foto guardada son de la anterior
    estado.yo = nuevo
    estado.forzar.set()
    return 200, {"ok": True, "nombre": yo.get("firstName") or ""}


def cambio_por_terminal(estado):
    """`visor.py token` guardó otro token con el visor abierto: puede ser de otra cuenta."""
    estado.nueva_sesion()
    estado.forzar.set()


def olvidar(estado, demo=False):
    """Borra el token, la lista de círculos y la última foto (antes de prestar la compu)."""
    if demo:
        return 400, {"error": "En el modo demo no hace falta token.", "clave": "token_demo"}
    credencial.borrar()
    estado.nueva_sesion(error="Todavía no conectas tu cuenta de Life360.", error_clave="sin_token", error_datos=None)
    return 200, {"ok": True}
