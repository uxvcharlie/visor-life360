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
