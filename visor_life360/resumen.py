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


def miembro(m):
    """Un miembro del círculo. A propósito NO se pasan pinNumber ni medical."""
    loc = m.get("location") or {}
    rasgos = m.get("features") or {}
    nombre = " ".join(p for p in (m.get("firstName"), m.get("lastName")) if p) or "¿?"
    return {
        "id": m.get("id"),
        "nombre": nombre,
        "avatar": m.get("avatar") or None,
        "comparte": si(rasgos.get("shareLocation", "1")),
        "desconectado": si(rasgos.get("disconnected")),
        "aviso": (m.get("issues") or {}).get("title") or None,
        "admin": si(m.get("isAdmin")),
        "cuenta_desde": numero(m.get("createdAt")),
        "telefono": contacto(m, "Voice", "loginPhone"),
        "correo": contacto(m, "Email", "loginEmail"),
        # Dónde está
        "lat": numero(loc.get("latitude")),
        "lon": numero(loc.get("longitude")),
        "precision": numero(loc.get("accuracy")),
        "ts": numero(loc.get("timestamp")),
        "desde": numero(loc.get("since")),
        "lugar": loc.get("name") or None,
        "direccion": unir(loc.get("address1"), loc.get("address2")),
        "direccion_corta": loc.get("shortAddress") or None,
        # Su teléfono
        "bateria": numero(loc.get("battery")),
        "cargando": si(loc.get("charge")),
        "wifi": si(loc.get("wifiState")),
        # Movimiento (la velocidad viene en m/s; -1 = no se sabe)
        "manejando": si(loc.get("isDriving")),
        "en_transito": si(loc.get("inTransit")),
        "actividad": loc.get("userActivity") or "unknown",
        "velocidad": numero(loc.get("speed")),
    }


def mensajes(datos, cuantos=20, yo=None):
    """Chat del círculo. Ahí llegan también las Quick Notes ("❤️ ¡Te quiero!").

    Con `yo` (tu id), cada mensaje dice si lo mandaste tú ("mio").
    """
    nombres = datos.get("names") or {}

    def nombre(uid):
        n = nombres.get(uid) or {}
        return n.get("name") if isinstance(n, dict) else str(n)

    salida = []
    for msg in datos.get("messages") or []:
        salida.append({
            "id": msg.get("id"),
            "autor": nombre(msg.get("userId")),
            "autor_id": msg.get("userId"),  # para poner su foto junto al mensaje
            "mio": yo is not None and msg.get("userId") == yo,
            "para": [nombre(u) or "¿?" for u in (msg.get("toUserId") or [])],
            "texto": msg.get("text") or msg.get("title") or "",
            "ts": numero(msg.get("timestamp")),
            "foto": bool(msg.get("photo")),
        })
    # Life360 no siempre devuelve el chat en orden cronológico: ordenamos del más nuevo al más viejo
    # antes de recortar para no perder mensajes recientes escondidos al final de la respuesta.
    salida.sort(key=lambda m: (m["ts"] is not None, m["ts"] or 0.0), reverse=True)
    return salida[:cuantos]


def color_css(valor):
    """El color del círculo listo para CSS: Life360 lo manda sin # ("da22d5").

    Solo pasa un hexadecimal de 3, 4, 6 u 8 cifras; cualquier otra cosa da None
    (va a un estilo de la página, no se mete texto que no sea un color).
    """
    if not isinstance(valor, str):
        return None
    hexa = valor.strip().removeprefix("#")
    if len(hexa) in (3, 4, 6, 8) and all(ch in "0123456789abcdefABCDEF" for ch in hexa):
        return "#" + hexa
    return None


def info_circulo(c):
    """Color, fecha de creación, cuántos son y si el círculo tiene Premium."""
    rasgos = c.get("features") or {}
    return {
        "color": color_css(c.get("color")),
        "creado": numero(c.get("createdAt")),
        "miembros": numero(c.get("memberCount")),
        "sin_leer": numero(c.get("unreadMessages")),
        "premium": si(rasgos.get("premium")),
    }


def lugar(p):
    """Un lugar guardado del círculo (Casa, Escuela...). El radio viene en metros."""
    return {
        "nombre": p.get("name") or "Lugar",
        "lat": numero(p.get("latitude")),
        "lon": numero(p.get("longitude")),
        "radio": numero(p.get("radius")),
    }

