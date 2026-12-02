"""Conectar y olvidar la cuenta de Life360 desde la página, sin terminal."""

from . import credencial, rutas
from .api import Cliente, ErrorLife360


def _borrar(*archivos):
    for archivo in archivos:
        try:
            archivo.unlink()
        except FileNotFoundError:
            pass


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
    if nuevo and nuevo != estado.yo and estado.yo is not None:
        # Es otra cuenta: los círculos y la foto guardada son de la anterior
        _borrar(rutas.archivo_circulos(), rutas.archivo_ultimo())
        estado.publicar(circulos=[], actualizado=None, guardado=False)
    credencial.guardar(limpio)
    estado.yo = nuevo
    estado.forzar.set()
    return 200, {"ok": True, "nombre": yo.get("firstName") or ""}


def olvidar(estado, demo=False):
    """Borra el token, la lista de círculos y la última foto (antes de prestar la compu)."""
    if demo:
        return 400, {"error": "En el modo demo no hace falta token.", "clave": "token_demo"}
    credencial.borrar()
    _borrar(rutas.archivo_circulos())
    estado.publicar(circulos=[], actualizado=None, guardado=False, yo=None,
                    error="Todavía no conectas tu cuenta de Life360.", error_clave="sin_token", error_datos=None)
    return 200, {"ok": True}
