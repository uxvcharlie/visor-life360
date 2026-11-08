"""Cliente mínimo de la API no oficial de Life360 (solo biblioteca estándar).

La API no está documentada: las rutas salen de proyectos como ha-life360 y
de probar con cuidado. Life360 la puede cambiar en cualquier momento.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

from . import credencial
