"""Modo demo: una Life360 falsa con datos inventados.

Sirve para probar el visor sin cuenta, para las capturas del README y para
las pruebas automáticas. Escucha solo en 127.0.0.1: nada sale de tu compu.
Los nombres, teléfonos y lugares son inventados; el mapa está centrado en la
Puerta del Sol (Madrid), un lugar público.
"""

import json
import math
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "demo-token-0123456789abcdef"
CENTRO = (40.4168, -3.7038)
HACE_UN_ANIO = 365 * 24 * 3600


def ahora():
    return int(time.time())


def persona(uid, nombre, apellido, dlat, dlon, bateria, **extra):
    """Un miembro inventado, con la misma forma que los de Life360."""
    t = ahora()
    loc = {
        "latitude": str(CENTRO[0] + dlat), "longitude": str(CENTRO[1] + dlon),
        "accuracy": "20", "timestamp": str(t - 120), "since": str(t - 2 * 3600),
        "battery": str(bateria), "charge": "0", "wifiState": "1",
        "name": None, "address1": "Calle Inventada 1", "address2": "Madrid",
        "shortAddress": "Calle Inventada", "isDriving": "0", "inTransit": "0",
        "userActivity": "unknown", "speed": 0,
    }
    loc.update(extra.pop("loc", {}))
    numero = "+346000000" + str(sum(map(ord, uid)) % 100).zfill(2)  # inventado
    datos = {
        "id": uid, "firstName": nombre, "lastName": apellido, "avatar": None,
        "isAdmin": "0", "createdAt": str(t - HACE_UN_ANIO),
        "features": {"shareLocation": "1", "disconnected": "0"},
        "issues": {"title": None},
        "communications": [
            {"channel": "Voice", "value": numero, "type": "Mobile"},
            {"channel": "Email", "value": f"{nombre.lower()}@ejemplo.com", "type": None},
        ],
        "location": loc,
    }
    datos.update(extra)
    return datos


def beto_en_camino():
    """Beto va manejando: se mueve en círculo alrededor del centro."""
    angulo = (time.time() / 60) % (2 * math.pi)
    return {"latitude": str(CENTRO[0] + 0.015 * math.sin(angulo)),
            "longitude": str(CENTRO[1] + 0.02 * math.cos(angulo)),
            "isDriving": "1", "inTransit": "1", "userActivity": "in_vehicle",
            "speed": 13.4, "timestamp": str(ahora() - 20), "address1": "Gran Vía"}


def miembros():
    return {
        "u-ana": persona("u-ana", "Ana", "García", 0.0, 0.0, 82, isAdmin="1",
                         loc={"name": "Casa", "charge": "1"}),
        "u-beto": persona("u-beto", "Beto", "Ruiz", 0.0, 0.0, 15, loc=beto_en_camino()),
        "u-caro": persona("u-caro", "Caro", "López", -0.006, -0.009, 54,
                          loc={"userActivity": "os_walking", "inTransit": "1", "speed": 1.4,
                               "wifiState": "0", "address1": "Parque del Retiro"}),
        "u-dani": persona("u-dani", "Dani", "Torres", 0.011, -0.016, 67,
                          issues={"title": "Location Services Off"},
                          loc={"name": "Oficina", "timestamp": str(ahora() - 50 * 60)}),
    }


CIRCULOS = {
    "c-familia": {"name": "Familia", "color": "#8e3b50", "personas": ["u-ana", "u-beto", "u-caro", "u-dani"]},
    "c-amigos": {"name": "Amigos", "color": "#4f3852", "personas": ["u-ana", "u-caro"]},
}
LUGARES = [
    {"name": "Casa", "latitude": str(CENTRO[0]), "longitude": str(CENTRO[1]), "radius": "120"},
    {"name": "Oficina", "latitude": str(CENTRO[0] + 0.011), "longitude": str(CENTRO[1] - 0.016), "radius": "200"},
]


def mensajes_iniciales():
    t = ahora()
    return {
        "c-familia": [
            {"id": "m1", "userId": "u-beto", "text": "🚗 Voy en camino", "toUserId": [], "timestamp": t - 300},
            {"id": "m2", "userId": "u-caro", "text": "❤️ ¡Te quiero!", "toUserId": [], "timestamp": t - 3600},
            {"id": "m3", "userId": "u-dani", "text": "Llego tarde hoy", "toUserId": ["u-ana"], "timestamp": t - 7200},
        ],
        "c-amigos": [],
    }


class LifeFalsa:
    """Servidor con la forma de la API de Life360 y datos inventados.

    respetar_destinatario=False imita una Life360 que ignora a quién va un
    mensaje (sirve para probar la comprobación de privados).
    """

    def __init__(self, respetar_destinatario=True):
        self.respetar_destinatario = respetar_destinatario
        self.mensajes = mensajes_iniciales()
        self.enviados = []
        self.siguiente_error = None  # (status, cabeceras) para simular fallas
        self.servidor = None
