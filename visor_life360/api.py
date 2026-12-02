"""Cliente mínimo de la API no oficial de Life360 (solo biblioteca estándar).

La API no está documentada: las rutas salen de proyectos como ha-life360 y
de probar con cuidado. Life360 la puede cambiar en cualquier momento.
"""

import gzip
import http.client
import json
import threading
import urllib.parse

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

    def __init__(self, status, mensaje, retry_after=None, clave=None):
        super().__init__(mensaje)
        self.status = status
        self.retry_after = retry_after
        self._clave = clave

    @property
    def clave(self):
        """Nombre corto del error; la página lo traduce (err.<clave> en i18n.js)."""
        if self._clave:
            return self._clave
        return CLAVES.get(self.status, "life360")


CLAVES = {0: "token_malo", -1: "sin_conexion", 401: "token_vencido", 403: "bloqueado", 429: "demasiadas"}


def leer_retry_after(cabeceras):
    """Retry-After en segundos, o None si no vino o no es un número."""
    try:
        return float(cabeceras.get("retry-after") or "")
    except (TypeError, ValueError):
        return None


def leer_motivo(cuerpo):
    """Life360 explica sus errores en el campo errorMessage del JSON."""
    try:
        return json.loads(cuerpo or b"{}").get("errorMessage")
    except (ValueError, AttributeError):
        return None


# La conexión guardada se cortó sin respuesta (Life360 cierra las que quedan quietas),
# o no contesta porque murió por el camino (se cayó el WiFi, cambió la red)
CORTADA = (http.client.RemoteDisconnected, http.client.CannotSendRequest,
           ConnectionResetError, BrokenPipeError, ConnectionAbortedError, TimeoutError)


class Cliente:
    """Habla con Life360 usando tu token. `base` y `leer_token` se pueden
    cambiar (el modo demo y las pruebas usan una Life360 falsa).

    Cada hilo guarda su conexión abierta y la reutiliza (keep-alive): abrir
    una nueva cuesta el saludo TCP + TLS, que desde Centroamérica son ~600 ms
    de los ~850 que tarda una petición. Reutilizada, tarda ~230 ms.
    """

    # Life360 contesta en ~250 ms: una conexión guardada que tarda más que
    # esto casi seguro está muerta, y es mejor abrir otra que esperar `tiempo`
    tiempo_reusada = 6

    def __init__(self, base=API, leer_token=credencial.leer, tiempo=20):
        self.base = base.rstrip("/")
        partes = urllib.parse.urlsplit(self.base)
        self._clase = http.client.HTTPSConnection if partes.scheme == "https" else http.client.HTTPConnection
        self._host = partes.netloc
        self._prefijo = partes.path
        self.leer_token = leer_token
        self.tiempo = tiempo
        self._local = threading.local()

    def _conexion(self):
        con = getattr(self._local, "con", None)
        if con is None:
            con = self._local.con = self._clase(self._host, timeout=self.tiempo)
        return con

    def cerrar(self):
        """Cierra la conexión de este hilo (la próxima petición abre otra)."""
        con = getattr(self._local, "con", None)
        self._local.con = None
        if con is not None:
            con.close()

    def _mandar(self, metodo, ruta, datos, cabeceras):
        """Devuelve (status, cabeceras, cuerpo). Si la conexión guardada se
        cortó mientras estaba quieta, abre otra y repite una vez, pero solo
        en GET: repetir un POST podría mandar el mismo mensaje dos veces."""
        if metodo != "GET":
            self.cerrar()  # los envíos siempre van por una conexión nueva
        for intento in (1, 2):
            con = self._conexion()
            nueva = con.sock is None
            if not nueva:
                con.sock.settimeout(min(self.tiempo, self.tiempo_reusada))
            try:
                con.request(metodo, self._prefijo + ruta, body=datos, headers=cabeceras)
                respuesta = con.getresponse()
                cuerpo = respuesta.read()
            except CORTADA:
                self.cerrar()
                if nueva or metodo != "GET" or intento == 2:
                    raise
                continue
            except BaseException:
                self.cerrar()
                raise
            if respuesta.getheader("content-encoding") == "gzip":
                cuerpo = gzip.decompress(cuerpo)
            if metodo != "GET":
                self.cerrar()
            return respuesta.status, respuesta.headers, cuerpo
        raise AssertionError("no se llega aquí")

    def pedir(self, ruta, metodo="GET", datos=None, tipo=FORMULARIO):
        """Hace la petición y devuelve el JSON. Lanza ErrorLife360 si falla."""
        try:
            token = self.leer_token()
        except credencial.TokenInvalido as e:
            clave = "sin_token" if isinstance(e, credencial.SinToken) else "token_malo"
            raise ErrorLife360(0, str(e), clave=clave) from None
        cabeceras = {
            "accept": "application/json",
            "accept-encoding": "gzip",
            "cache-control": "no-cache",
            "user-agent": AGENTE,
            "authorization": f"Bearer {token}",
        }
        if datos is not None:
            cabeceras["content-type"] = tipo
        try:
            status, cabeceras_resp, cuerpo = self._mandar(metodo, ruta, datos, cabeceras)
        except (OSError, http.client.HTTPException) as e:
            raise ErrorLife360(-1, f"Sin conexión con Life360 ({e})") from None
        if status >= 400:
            texto = f"Life360 respondió {status} en {ruta.split('?')[0]}"
            motivo = leer_motivo(cuerpo)
            if motivo:
                texto += f": {motivo}"
            raise ErrorLife360(status, texto, leer_retry_after(cabeceras_resp))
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

    def enviar_mensaje(self, cid, texto):
        """Manda un mensaje al chat del círculo: le llega a todos sus miembros.

        Se mandan "message" y "text" con el mismo valor porque no está
        documentado cuál lee Life360. No hay forma de mandarlo a una sola
        persona: Life360 ignora "toUserId[]" (ver envio.py).
        """
        campos = [("type", "message"), ("message", texto), ("text", texto)]
        datos = urllib.parse.urlencode(campos).encode()
        return self.pedir(f"/v3/circles/{cid}/messages", "POST", datos)
