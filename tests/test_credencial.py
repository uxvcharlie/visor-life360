import os
import sys
import unittest

from tests.base import ConConfig
from visor_life360 import credencial, rutas

EJEMPLO = "abcDEF0123456789abcdef0123456789"


class PruebasLimpiar(unittest.TestCase):
    def test_token_tal_cual(self):
        """Un token normal queda igual."""
        self.assertEqual(credencial.limpiar(EJEMPLO), EJEMPLO)
