"""Servidor web local: sirve la página y la pequeña API que usa el mapa.

Solo escucha en 127.0.0.1, así que nadie más en tu red lo puede abrir.
El token nunca llega al navegador: solo este servidor habla con Life360.
"""

import json
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__, cuenta, envio, rutas, sondeo
from .estado import Estado

WEB = Path(__file__).resolve().parent / "web"
TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
}
LARGO_MAX_PETICION = 8192  # un token puede tener hasta 4096 caracteres
CABECERA_PROPIA = "x-visor-life360"


def version_web():
    """Cambia cada vez que se edita un archivo de la página. La página abierta la
    compara con la que vio al cargar y, si es otra, se recarga sola."""
    return str(max((f.stat().st_mtime_ns for f in WEB.iterdir() if f.is_file()), default=0))


def crear_manejador(cliente, estado, puerto, apagar, extra=None):
    """Arma la clase que atiende cada petición.

    `extra` se agrega a /api/estado (por ejemplo {"demo": True}).
    """
    propios = {f"127.0.0.1:{puerto}", f"localhost:{puerto}"}

    class Manejador(BaseHTTPRequestHandler):
        server_version = f"visor-life360/{__version__}"

        def log_message(self, *args):
            pass

        def responder(self, codigo, cuerpo, tipo="application/json; charset=utf-8"):
            if isinstance(cuerpo, (dict, list)):
                cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            self.send_header("content-type", tipo)
            self.send_header("cache-control", "no-store")
            self.send_header("x-content-type-options", "nosniff")
            self.end_headers()
            self.wfile.write(cuerpo)

        def host_propio(self):
            """Frena el "DNS rebinding": una página con un dominio que apunte a
            127.0.0.1 llega con otro Host y no puede leer tus ubicaciones."""
            return self.headers.get("host") in propios

        def peticion_propia(self):
            """Cualquier página que abras puede intentar un POST a 127.0.0.1.
            Solo se acepta si viene del mismo mapa: Host y Origin locales, la
            cabecera propia y JSON. Eso obliga al navegador a pedir permiso
            (CORS) antes, y este servidor nunca lo da."""
            origen = self.headers.get("origin")
            return (
                self.host_propio()
                and (origen is None or urllib.parse.urlparse(origen).netloc in propios)
                and self.headers.get(CABECERA_PROPIA) == "1"
                and (self.headers.get("content-type") or "").startswith("application/json")
            )

        def do_GET(self):
            if not self.host_propio():
                return self.responder(403, {"error": "petición rechazada"})
            partes = urllib.parse.urlparse(self.path)
            ruta = partes.path
            if ruta == "/api/estado":
                estado.ultima_vista = time.time()
                # Con ?rev=N la página espera aquí hasta que haya algo nuevo (o
                # 25 s): ve cada cambio al instante sin preguntar a cada rato.
                rev = urllib.parse.parse_qs(partes.query).get("rev", [""])[0]
                if rev.isdigit():
                    estado.esperar_cambio(int(rev))
                adicional = {"version": __version__, "web": version_web(), "token": rutas.archivo_token().exists()}
                adicional.update(extra or {})
                return self.responder(200, estado.foto(adicional))
            archivo = (WEB / ("index.html" if ruta == "/" else ruta.lstrip("/"))).resolve()
            if WEB in archivo.parents and archivo.is_file():
                tipo = TIPOS.get(archivo.suffix, "application/octet-stream")
                return self.responder(200, archivo.read_bytes(), tipo)
            self.responder(404, {"error": "no existe"})

        def leer_json(self):
            largo = min(int(self.headers.get("content-length") or 0), LARGO_MAX_PETICION)
            pedido = json.loads(self.rfile.read(largo) or b"{}")
            if not isinstance(pedido, dict):
                raise ValueError("se esperaba un objeto JSON")
            return pedido

        def do_POST(self):
            if not self.peticion_propia():
                return self.responder(403, {"error": "petición rechazada"})
            try:
                pedido = self.leer_json()
            except ValueError:
                return self.responder(400, {"error": "JSON inválido"})
            estado.ultima_vista = time.time()
            if self.path == "/api/recargar":
                if pedido.get("cuenta") is True:
                    cuenta.cambio_por_terminal(estado)
                estado.pedir_circulos = True
                estado.forzar.set()
                return self.responder(202, {"ok": True})
            if self.path == "/api/mensaje":
                codigo, respuesta = envio.enviar(cliente, estado, pedido.get("circulo"),
                                                 pedido.get("texto"), pedido.get("para"))
                return self.responder(codigo, respuesta)
            demo = bool((extra or {}).get("demo"))
            if self.path == "/api/token":
                return self.responder(*cuenta.conectar(cliente, estado, pedido.get("token"), demo))
            if self.path == "/api/olvidar":
                return self.responder(*cuenta.olvidar(estado, demo))
            if self.path == "/api/apagar":
                self.responder(202, {"ok": True})
                threading.Thread(target=apagar, daemon=True).start()
                return None
            return self.responder(404, {"error": "no existe"})

    return Manejador


def crear_servidor(cliente, puerto, extra=None):
    """Crea el servidor y el estado. Arrancarlo es cosa de `servir`."""
    estado = Estado()
    caja = {}

    def apagar():
        caja["servidor"].shutdown()

    manejador = crear_manejador(cliente, estado, puerto, apagar, extra)
    caja["servidor"] = ThreadingHTTPServer(("127.0.0.1", puerto), manejador)
    return caja["servidor"], estado, apagar


def servir(cliente, puerto, al_iniciar=None, extra=None):
    """Arranca el sondeo y el servidor web. Bloquea hasta que se apague."""
    servidor, estado, apagar = crear_servidor(cliente, puerto, extra)
    estado.cargar()  # lo último que se vio, mientras llega lo nuevo
    threading.Thread(target=sondeo.bucle, args=(cliente, estado, apagar), daemon=True).start()
    if al_iniciar:
        al_iniciar(servidor)
    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()
    return estado
