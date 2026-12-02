import http.client
import os
import json
import threading
import time
import unittest

from tests.base import ConLifeFalsa, puerto_libre
from visor_life360 import sondeo
from visor_life360.servidor import crear_servidor


class PruebasServidor(ConLifeFalsa):
    def setUp(self):
        super().setUp()
        self.puerto = puerto_libre()
        self.servidor, self.estado, _ = crear_servidor(self.cliente, self.puerto, {"demo": True})
        self.estado.circulos = sondeo.consultar(self.cliente, self.estado, con_extras=True)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        super().tearDown()

    def pedir(self, metodo, ruta, cuerpo=None, cabeceras=None, host=None):
        conexion = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=5)
        todas = {"Host": host or f"127.0.0.1:{self.puerto}"}
        todas.update(cabeceras or {})
        conexion.request(metodo, ruta, body=cuerpo, headers=todas)
        respuesta = conexion.getresponse()
        datos = respuesta.read()
        conexion.close()
        return respuesta.status, datos

    def post(self, ruta, cuerpo, **extra):
        cabeceras = {"content-type": "application/json", "x-visor-life360": "1"}
        cabeceras.update(extra)
        return self.pedir("POST", ruta, json.dumps(cuerpo), cabeceras)

    def test_pagina(self):
        """La raíz devuelve la página."""
        status, datos = self.pedir("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Visor", datos)

    def test_archivos_de_la_pagina(self):
        for ruta in ("/app.js", "/estilos.css", "/icono.svg", "/icono-animado.svg"):
            self.assertEqual(self.pedir("GET", ruta)[0], 200, ruta)

    def test_no_se_sale_de_la_carpeta(self):
        """No se pueden leer archivos fuera de la carpeta web."""
        self.assertEqual(self.pedir("GET", "/../servidor.py")[0], 404)
        self.assertEqual(self.pedir("GET", "/%2e%2e/servidor.py")[0], 404)

    def test_estado(self):
        status, datos = self.pedir("GET", "/api/estado")
        estado = json.loads(datos)
        self.assertEqual(status, 200)
        self.assertEqual(len(estado["circulos"]), 2)
        self.assertTrue(estado["demo"])
        self.assertIn("version", estado)

    def test_estado_trae_la_version_de_la_pagina(self):
        """Con ella, la página abierta sabe cuándo recargarse sola."""
        estado = json.loads(self.pedir("GET", "/api/estado")[1])
        self.assertTrue(estado["web"].isdigit())

    def test_version_de_la_pagina_cambia_al_editar(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        from visor_life360 import servidor
        with tempfile.TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "app.js"
            archivo.write_text("1")
            with mock.patch.object(servidor, "WEB", Path(carpeta)):
                antes = servidor.version_web()
                os.utime(archivo, ns=(1, archivo.stat().st_mtime_ns + 10**9))
                self.assertNotEqual(servidor.version_web(), antes)

    def test_estado_nunca_trae_el_token(self):
        """El token no aparece en nada de lo que recibe la página."""
        self.assertNotIn(b"demo-token", self.pedir("GET", "/api/estado")[1])

    def test_rechaza_otro_host(self):
        """Frena el DNS rebinding: con otro Host no se leen ubicaciones."""
        self.assertEqual(self.pedir("GET", "/api/estado", host="malo.ejemplo:80")[0], 403)

    def test_post_sin_cabecera_propia(self):
        """Un formulario de otra página no puede mandar mensajes."""
        status, _ = self.pedir("POST", "/api/mensaje", '{"circulo":"c-familia","texto":"x"}',
                               {"content-type": "text/plain"})
        self.assertEqual(status, 403)
        self.assertEqual(self.falsa.enviados, [])

    def test_post_desde_otro_origen(self):
        status, _ = self.post("/api/mensaje", {"circulo": "c-familia", "texto": "x"}, origin="https://malo.ejemplo")
        self.assertEqual(status, 403)

    def test_post_json_invalido(self):
        status, _ = self.pedir("POST", "/api/recargar", "esto no es json",
                               {"content-type": "application/json", "x-visor-life360": "1"})
        self.assertEqual(status, 400)

    def test_recargar(self):
        self.assertEqual(self.post("/api/recargar", {})[0], 202)
        self.assertTrue(self.estado.forzar.is_set())

    def test_mandar_mensaje(self):
        status, datos = self.post("/api/mensaje", {"circulo": "c-familia", "texto": "👍 ¡Ok!"},
                                  origin=f"http://127.0.0.1:{self.puerto}")
        self.assertEqual(status, 200, datos)
        self.assertEqual(self.falsa.enviados[-1]["text"], "👍 ¡Ok!")

    def test_ruta_desconocida(self):
        self.assertEqual(self.post("/api/otra", {})[0], 404)
        self.assertEqual(self.pedir("GET", "/no-existe")[0], 404)

    def test_apagar(self):
        """POST /api/apagar cierra el servidor."""
        self.assertEqual(self.post("/api/apagar", {})[0], 202)
        time.sleep(0.5)
        with self.assertRaises(OSError):
            self.pedir("GET", "/api/estado")


if __name__ == "__main__":
    unittest.main()
