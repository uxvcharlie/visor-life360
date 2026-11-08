import unittest

from visor_life360 import resumen

MIEMBRO = {
    "id": "u-1",
    "firstName": "Ana",
    "lastName": "Ejemplo",
    "isAdmin": "1",
    "createdAt": "1600000000",
    "pinNumber": "1234",
    "medical": {"bloodType": "O+"},
    "features": {"shareLocation": "1", "disconnected": "0"},
    "issues": {"title": "Location Services Off"},
    "communications": [
        {"channel": "Voice", "value": "+10000000000", "type": "Mobile"},
        {"channel": "Email", "value": "ana@ejemplo.com", "type": None},
    ],
    "location": {
        "latitude": "40.4168", "longitude": "-3.7038", "accuracy": "25",
        "timestamp": "1700000000", "since": "1699990000", "battery": "76",
        "charge": "1", "wifiState": "1", "name": "Casa",
        "address1": "Calle Inventada 1", "address2": "Madrid", "shortAddress": "Calle Inventada",
        "isDriving": "0", "inTransit": "0", "userActivity": "unknown", "speed": -1,
    },
}
