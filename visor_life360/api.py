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


class ErrorLife360(Exception):
    """Algo salió mal al hablar con Life360.

    status: el código HTTP, 0 si el problema es el token, -1 si no hay conexión.
    retry_after: segundos que pidió esperar Life360 (cabecera Retry-After).
    """

    def __init__(self, status, mensaje, retry_after=None):
        super().__init__(mensaje)
        self.status = status
        self.retry_after = retry_after


def leer_retry_after(cabeceras):
    """Retry-After en segundos, o None si no vino o no es un número."""
    try:
        return float(cabeceras.get("retry-after") or "")
    except (TypeError, ValueError):
        return None


def leer_motivo(error):
    """Life360 explica sus errores en el campo errorMessage del JSON."""
    try:
        return json.loads(error.read() or b"{}").get("errorMessage")
    except (ValueError, AttributeError, OSError):
        return None


class Cliente:
    """Habla con Life360 usando tu token. `base` y `leer_token` se pueden
    cambiar (el modo demo y las pruebas usan una Life360 falsa)."""

    def __init__(self, base=API, leer_token=credencial.leer, tiempo=20):
        self.base = base.rstrip("/")
        self.leer_token = leer_token
        self.tiempo = tiempo

    def pedir(self, ruta, metodo="GET", datos=None, tipo=FORMULARIO):
        """Hace la petición y devuelve el JSON. Lanza ErrorLife360 si falla."""
        try:
            token = self.leer_token()
        except credencial.TokenInvalido as e:
            raise ErrorLife360(0, str(e)) from None
        cabeceras = {
            "accept": "application/json",
            "cache-control": "no-cache",
            "user-agent": AGENTE,
            "authorization": f"Bearer {token}",
        }
        if datos is not None:
            cabeceras["content-type"] = tipo
        req = urllib.request.Request(self.base + ruta, data=datos, method=metodo, headers=cabeceras)
        try:
            with urllib.request.urlopen(req, timeout=self.tiempo) as respuesta:
                cuerpo = respuesta.read()
        except urllib.error.HTTPError as e:
            motivo = leer_motivo(e)
            e.close()
            texto = f"Life360 respondió {e.code} en {ruta.split('?')[0]}"
            if motivo:
                texto += f": {motivo}"
            raise ErrorLife360(e.code, texto, leer_retry_after(e.headers)) from None
        except (urllib.error.URLError, OSError) as e:
            raise ErrorLife360(-1, f"Sin conexión con Life360 ({e})") from None
        return json.loads(cuerpo) if cuerpo.strip() else {}

    # --- Leer -------------------------------------------------------------

    def yo(self):
        """Tu propia cuenta (sirve para saber cuál de los miembros eres tú)."""
        return self.pedir("/v3/users/me")

    def circulos(self):
        """Tus círculos. Ojo: Life360 limita mucho esta consulta."""
        return self.pedir("/v4/circles").get("circles", [])

    def circulo(self, cid):
        """Datos del círculo: color, fecha, cuántos son, Premium."""
        return self.pedir(f"/v3/circles/{cid}")

    def miembros(self, cid):
        """Los miembros con su ubicación, batería y estado."""
        return self.pedir(f"/v3/circles/{cid}/members").get("members", [])

    def mensajes(self, cid, cuantos=20):
        """El chat del círculo (incluye las Quick Notes)."""
        return self.pedir(f"/v3/circles/{cid}/messages?count={int(cuantos)}")

    def lugares(self, cid):
        """Los lugares guardados del círculo (Casa, Escuela...)."""
        return self.pedir(f"/v3/circles/{cid}/places").get("places", [])

    def alertas(self, cid):
        """Alertas por miembro (por ahora, batería baja)."""
        return self.pedir(f"/v3/circles/{cid}/member/alerts").get("alerts", [])

    # --- Escribir ---------------------------------------------------------

    def enviar_mensaje(self, cid, texto, para=()):
        """Manda un mensaje al chat del círculo; con `para`, solo a esas personas.

        Se mandan "message" y "text" con el mismo valor, y "toUserId[]" y
        "receiverIds[]" con los mismos ids, porque no está documentado cuál lee
        Life360. Los que sobran, los ignora.
        """
        campos = [("type", "message"), ("message", texto), ("text", texto)]
        for persona in para:
            campos += [("toUserId[]", persona), ("receiverIds[]", persona)]
        datos = urllib.parse.urlencode(campos).encode()
        return self.pedir(f"/v3/circles/{cid}/messages", "POST", datos)
