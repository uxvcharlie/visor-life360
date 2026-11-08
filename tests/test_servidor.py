import http.client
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
