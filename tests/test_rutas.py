import os
import sys
import unittest
from pathlib import Path
from unittest import mock

from visor_life360 import rutas


class PruebasRutas(unittest.TestCase):
    def test_variable_propia(self):
        """VISOR_LIFE360_CONFIG cambia la carpeta (la usan el demo y las pruebas)."""
        with mock.patch.dict(os.environ, {"VISOR_LIFE360_CONFIG": "/tmp/otra"}):
            self.assertEqual(rutas.carpeta_config(), Path("/tmp/otra"))

    def test_linux_usa_xdg(self):
        """En Linux se respeta XDG_CONFIG_HOME."""
        entorno = {"XDG_CONFIG_HOME": "/tmp/xdg"}
        with mock.patch.dict(os.environ, entorno), mock.patch.object(sys, "platform", "linux"):
            os.environ.pop("VISOR_LIFE360_CONFIG", None)
            self.assertEqual(rutas.carpeta_config(), Path("/tmp/xdg/visor-life360"))
