"""Convierte las respuestas de Life360 en datos simples para la página."""


def numero(valor):
    """Life360 manda muchos números como texto ("82", "12.3"). None si no hay."""
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def si(valor):
    """Life360 manda los sí/no como "1"/"0", True/False o "true"/"false"."""
    return str(valor).lower() in ("1", "true")


def unir(*partes):
    """Une las partes que no estén vacías: ("Calle 1", None, "Centro") -> "Calle 1, Centro"."""
    return ", ".join(p for p in partes if p) or None


def contacto(miembro, canal, respaldo):
    """Teléfono ("Voice") o correo ("Email") de la lista communications."""
    for c in miembro.get("communications") or []:
        if c.get("channel") == canal and c.get("value"):
            return c["value"]
    return miembro.get(respaldo) or None
