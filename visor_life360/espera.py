"""Cuánto esperar antes de volver a preguntarle a Life360 después de un error."""

TOPE = 3600  # nunca más de una hora

# status -> (espera del primer error, máximo), en segundos
POLITICA = {
    0: (15, 60),        # falta el token o está mal: se revisa seguido
    -1: (15, 300),      # sin internet: suele volver rápido
    401: (600, TOPE),   # token vencido: hasta que lo cambies
    403: (300, TOPE),   # Life360 bloqueó la petición un rato
    429: (120, 1800),   # demasiadas peticiones: Life360 pide calma
}
OTROS = (60, 900)       # 5xx y lo demás


def espera_tras_error(status, intento, retry_after=None):
    """Segundos de espera. Se duplica con cada error seguido (backoff exponencial).

    status: -1 sin internet, 0 token, o el código HTTP de Life360.
    intento: cuántos errores seguidos van (1, 2, 3...).
    retry_after: lo que pidió Life360 en la cabecera Retry-After, si la mandó.
    """
    if retry_after is not None and retry_after > 0:
        return min(max(retry_after, 30), TOPE)
    base, tope = POLITICA.get(status, OTROS)
    return min(base * 2 ** max(intento - 1, 0), tope)
