"""Mandar mensajes y Quick Notes al chat de un círculo.

Life360 no tiene mensajes privados: todo lo que entra al chat de un círculo
le llega a todos sus miembros. En sus datos cada mensaje dice "Me to All" y
`toUserId` viene vacío aunque se mande con destinatario (probado el
2026-11-13). Para escribirle solo a una persona hay que usar un círculo donde
estén solo ustedes dos.
"""

from .api import ErrorLife360

LARGO_MAX = 200
SIN_PRIVADOS = ("Life360 no tiene mensajes privados: esto le llegaría a todo el círculo. "
                "Escríbele en un círculo donde estén solo ustedes dos.")


def validar(estado, cid, texto, para):
    """Devuelve (código, error) si algo está mal, o None si se puede mandar."""
    circulo = estado.circulo(cid)
    if circulo is None:
        return 400, {"error": "Ese círculo no existe", "clave": "circulo_no_existe"}
    if not isinstance(texto, str) or not texto.strip() or len(texto) > LARGO_MAX:
        return 400, {"error": f"El mensaje debe tener entre 1 y {LARGO_MAX} caracteres",
                     "clave": "texto_largo", "datos": {"max": LARGO_MAX}}
    if circulo.get("de_antes"):
        # Pudo entrar alguien más: la página diría "solo ustedes dos" sin que sea verdad
        return 409, {"error": "Ahora no se sabe quién está en este círculo. Intenta en un momento.",
                     "clave": "miembros_de_antes"}
    otros = {m["id"] for m in circulo["miembros"]} - {estado.yo}
    if not isinstance(para, list) or not set(para) <= otros:
        return 400, {"error": "Destinatario inválido", "clave": "destinatario_invalido"}
    # "Solo para X" únicamente es verdad si X es la única otra persona del círculo
    if para and set(para) != otros:
        return 409, {"error": SIN_PRIVADOS, "clave": "sin_privados"}
    return None


def enviar(cliente, estado, cid, texto, para=None):
    """Valida y manda. Devuelve (código HTTP, respuesta para la página)."""
    para = para if para is not None else []
    problema = validar(estado, cid, texto, para)
    if problema:
        return problema
    try:
        cliente.enviar_mensaje(cid, texto.strip())
    except ErrorLife360 as e:
        return 502, {"error": str(e), "clave": "envio_fallo", "datos": {"status": e.status}}
    estado.forzar.set()  # trae el chat otra vez para que se vea lo que mandaste
    return 200, {"ok": True}
