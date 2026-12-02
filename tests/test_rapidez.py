"""Lo que hace que el visor abra y refresque rápido."""

import gzip
import http.client
import json
import os
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tests.base import ConConfig, ConLifeFalsa, puerto_libre
from visor_life360 import credencial, rutas, sondeo
from visor_life360.api import Cliente
from visor_life360.estado import Estado, foto_sirve
from visor_life360.servidor import crear_servidor


class ServidorKeepAlive:
    """HTTP/1.1 de prueba que cuenta conexiones; puede comprimir o cortar."""

    def __init__(self, comprimir=False, cortar=False, colgar=False):
        self.conexiones = 0
        dueno = self

        class Manejador(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def setup(self):
                super().setup()
                dueno.conexiones += 1
                self.atendidas = 0

            def do_GET(self):
                self.atendidas += 1
                if colgar and self.atendidas == 2:
                    time.sleep(1)  # la conexión "murió": no contesta a tiempo
                    self.close_connection = True
                    return
                cuerpo = json.dumps({"ruta": self.path}).encode()
                self.send_response(200)
                if comprimir and "gzip" in (self.headers.get("accept-encoding") or ""):
                    cuerpo = gzip.compress(cuerpo)
                    self.send_header("content-encoding", "gzip")
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)
                # Cierra sin avisar, como Life360 con una conexión quieta
                self.close_connection = cortar

        self.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.servidor.server_address[1]}"

    def detener(self):
        self.servidor.shutdown()
        self.servidor.server_close()


class PruebasConexion(unittest.TestCase):
    def cliente(self, **opciones):
        self.falso = ServidorKeepAlive(**opciones)
        self.addCleanup(self.falso.detener)
        c = Cliente(base=self.falso.base, leer_token=lambda: "x" * 30, tiempo=5)
        self.addCleanup(c.cerrar)
        return c

    def test_reutiliza_la_conexion(self):
        """Tres peticiones seguidas van por la misma conexión."""
        c = self.cliente()
        for i in range(3):
            self.assertEqual(c.pedir(f"/v3/{i}"), {"ruta": f"/v3/{i}"})
        self.assertEqual(self.falso.conexiones, 1)

    def test_reintenta_si_se_corto(self):
        """Si la conexión guardada se cortó, abre otra y repite el GET."""
        c = self.cliente(cortar=True)
        c.pedir("/v3/uno")
        time.sleep(0.1)
        self.assertEqual(c.pedir("/v3/dos"), {"ruta": "/v3/dos"})
        self.assertEqual(self.falso.conexiones, 2)

    def test_reintenta_si_no_contesta(self):
        """Si la conexión guardada se queda callada, no espera los 20 s: abre otra."""
        c = self.cliente(colgar=True)
        c.tiempo_reusada = 0.3
        c.pedir("/v3/uno")
        inicio = time.time()
        self.assertEqual(c.pedir("/v3/dos"), {"ruta": "/v3/dos"})
        self.assertLess(time.time() - inicio, 1)
        self.assertEqual(self.falso.conexiones, 2)

    def test_descomprime_gzip(self):
        c = self.cliente(comprimir=True)
        self.assertEqual(c.pedir("/v3/gz"), {"ruta": "/v3/gz"})

    def test_cada_hilo_su_conexion(self):
        """Los hilos del sondeo no comparten conexión (http.client no lo aguanta)."""
        c = self.cliente()
        hilos = [threading.Thread(target=c.pedir, args=(f"/v3/{i}",)) for i in range(3)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        self.assertEqual(self.falso.conexiones, 3)


class PruebasLongPolling(ConLifeFalsa):
    def test_esperar_cambio(self):
        """Espera hasta que alguien publica, no hasta el tope."""
        estado = Estado()
        rev = estado.rev
        threading.Timer(0.2, lambda: estado.publicar(error="x")).start()
        inicio = time.time()
        estado.esperar_cambio(rev, tope=5)
        self.assertLess(time.time() - inicio, 2)
        self.assertEqual(estado.rev, rev + 1)

    def test_sin_cambio_espera_el_tope(self):
        estado = Estado()
        inicio = time.time()
        estado.esperar_cambio(estado.rev, tope=0.3)
        self.assertGreaterEqual(time.time() - inicio, 0.25)

    def test_servidor_contesta_al_cambiar(self):
        """GET /api/estado?rev=N vuelve apenas cambia algo."""
        puerto = puerto_libre()
        servidor, estado, _ = crear_servidor(self.cliente, puerto)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        rev = estado.rev
        threading.Timer(0.3, lambda: estado.publicar(actualizado=123.0)).start()
        conexion = http.client.HTTPConnection("127.0.0.1", puerto, timeout=10)
        inicio = time.time()
        conexion.request("GET", f"/api/estado?rev={rev}", headers={"Host": f"127.0.0.1:{puerto}"})
        datos = json.loads(conexion.getresponse().read())
        conexion.close()
        self.assertLess(time.time() - inicio, 3)
        self.assertEqual((datos["rev"], datos["actualizado"]), (rev + 1, 123.0))

    def test_ubicaciones_antes_que_extras(self):
        """El mapa recibe las ubicaciones antes de que lleguen el chat y lo demás."""
        vistos = []
        sondeo.consultar(self.cliente, Estado(), True, al_tener_ubicaciones=vistos.append)
        self.assertEqual(len(vistos), 1)
        self.assertEqual(len(vistos[0][0]["miembros"]), 4)
        self.assertEqual(vistos[0][0]["mensajes"], [])  # todavía sin chat


class PruebasFotoGuardada(ConLifeFalsa):
    def test_vuelta_con_extras_la_guarda(self):
        estado = Estado()
        sondeo.una_vuelta(self.cliente, estado, 0, 0.0)
        foto = json.loads(rutas.archivo_ultimo().read_text(encoding="utf-8"))
        self.assertEqual(len(foto["circulos"]), 2)
        self.assertEqual(foto["yo"], "u-ana")

    @unittest.skipIf(sys.platform == "win32", "permisos de Unix")
    def test_solo_tu_la_lees(self):
        sondeo.una_vuelta(self.cliente, Estado(), 0, 0.0)
        self.assertEqual(os.stat(rutas.archivo_ultimo()).st_mode & 0o777, 0o600)

    def test_al_abrir_se_carga(self):
        sondeo.una_vuelta(self.cliente, Estado(), 0, 0.0)
        nuevo = Estado()
        self.assertTrue(nuevo.cargar())
        self.assertTrue(nuevo.foto()["guardado"])
        self.assertEqual(nuevo.yo, "u-ana")
        self.assertEqual(len(nuevo.circulos), 2)

    def test_refrescar_quita_la_marca(self):
        """Tras la primera vuelta buena ya no es la foto guardada."""
        sondeo.una_vuelta(self.cliente, Estado(), 0, 0.0)
        estado = Estado()
        estado.cargar()
        sondeo.una_vuelta(self.cliente, estado, 0, 0.0)
        self.assertFalse(estado.guardado)

    def test_olvidar_la_borra(self):
        """`olvidar` también borra las ubicaciones guardadas."""
        sondeo.una_vuelta(self.cliente, Estado(), 0, 0.0)
        credencial.borrar()
        self.assertFalse(rutas.archivo_ultimo().exists())


class PruebasEdadDeLaFoto(unittest.TestCase):
    def test_reciente_sirve(self):
        self.assertTrue(foto_sirve(1000, 1000 + 3600))

    def test_de_hace_dos_dias_no(self):
        self.assertFalse(foto_sirve(1000, 1000 + 2 * 86400))

    def test_reloj_un_poco_adelantado_sirve(self):
        self.assertTrue(foto_sirve(1000 + 60, 1000))

    def test_fecha_en_el_futuro_no(self):
        """El reloj de la PC cambió: no se sabe qué tan vieja es."""
        self.assertFalse(foto_sirve(1000 + 86400, 1000))


class PruebasFotoVieja(ConLifeFalsa):
    def test_vieja_no_se_carga(self):
        """Al abrir días después, se esperan los datos nuevos en vez de enseñar los viejos."""
        sondeo.una_vuelta(self.cliente, Estado(), 0, 0.0)
        self.assertFalse(Estado().cargar(ahora=time.time() + 3 * 86400))


class PruebasFotoRota(ConConfig):
    def test_archivo_roto_no_rompe(self):
        rutas.crear_carpeta()
        rutas.archivo_ultimo().write_text("{esto no es json", encoding="utf-8")
        self.assertFalse(Estado().cargar())

    def test_sin_archivo(self):
        self.assertFalse(Estado().cargar())


if __name__ == "__main__":
    unittest.main()
