"""Convierte las respuestas de Life360 en datos simples para la página."""


def numero(valor):
    """Life360 manda muchos números como texto ("82", "12.3"). None si no hay."""
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None
