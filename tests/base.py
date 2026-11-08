"""Ayudas para las pruebas: carpeta de configuración temporal y Life360 falsa."""

import os
import shutil
import socket
import tempfile
import unittest

from visor_life360.api import Cliente
from visor_life360.demo import TOKEN, LifeFalsa


def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class ConConfig(unittest.TestCase):
    """Cada prueba usa su propia carpeta de configuración (nunca la tuya)."""

    def setUp(self):
        self.carpeta = tempfile.mkdtemp(prefix="visor-prueba-")
        self.antes = os.environ.get("VISOR_LIFE360_CONFIG")
        os.environ["VISOR_LIFE360_CONFIG"] = self.carpeta

    def tearDown(self):
        if self.antes is None:
            os.environ.pop("VISOR_LIFE360_CONFIG", None)
        else:
            os.environ["VISOR_LIFE360_CONFIG"] = self.antes
        shutil.rmtree(self.carpeta, ignore_errors=True)


class ConLifeFalsa(ConConfig):
    """Además, una Life360 falsa con datos inventados y un cliente que la usa."""

    respetar_destinatario = True

    def setUp(self):
        super().setUp()
        self.falsa = LifeFalsa(respetar_destinatario=self.respetar_destinatario)
        self.base = self.falsa.iniciar()
        self.cliente = Cliente(base=self.base, leer_token=lambda: TOKEN, tiempo=5)

    def tearDown(self):
        self.falsa.detener()
        super().tearDown()
