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
