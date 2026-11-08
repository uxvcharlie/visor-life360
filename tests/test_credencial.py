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

    def test_quita_comillas_y_espacios(self):
        """Comillas, espacios y saltos de línea al copiar no estorban."""
        self.assertEqual(credencial.limpiar(f'  "{EJEMPLO}"\n'), EJEMPLO)

    def test_quita_punto_y_coma_final(self):
        """Al copiar de la cabecera Cookie a veces queda un ';' al final."""
        self.assertEqual(credencial.limpiar(f"{EJEMPLO};"), EJEMPLO)
