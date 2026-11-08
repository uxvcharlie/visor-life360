"""Cliente mínimo de la API no oficial de Life360 (solo biblioteca estándar).

La API no está documentada: las rutas salen de proyectos como ha-life360 y
de probar con cuidado. Life360 la puede cambiar en cualquier momento.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

from . import credencial

API = "https://api-cloudfront.life360.com"
# Life360 rechaza clientes que no conoce: este es el de su app de Android
AGENTE = "com.life360.android.safetymapd/KOKO/23.50.0 android/13"
FORMULARIO = "application/x-www-form-urlencoded"
