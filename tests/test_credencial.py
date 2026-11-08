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

    def test_quita_el_nombre_de_la_cookie(self):
        """Si copias 'LIFE360_AUTH_TOKEN=...', se queda solo el valor."""
        self.assertEqual(credencial.limpiar(f"LIFE360_AUTH_TOKEN={EJEMPLO}"), EJEMPLO)

    def test_quita_bearer(self):
        """También acepta 'Bearer ...' (como sale en la cabecera)."""
        self.assertEqual(credencial.limpiar(f"Bearer {EJEMPLO}"), EJEMPLO)
