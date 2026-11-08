import unittest

from tests.base import ConLifeFalsa, puerto_libre
from visor_life360 import credencial
from visor_life360.api import Cliente, ErrorLife360, leer_retry_after


class PruebasCliente(ConLifeFalsa):
    def test_yo(self):
        """Pide tu propia cuenta."""
        self.assertEqual(self.cliente.yo()["id"], "u-ana")

    def test_circulos(self):
        nombres = [c["name"] for c in self.cliente.circulos()]
        self.assertEqual(nombres, ["Familia", "Amigos"])

    def test_miembros(self):
        self.assertEqual(len(self.cliente.miembros("c-familia")), 4)

    def test_mensajes(self):
        datos = self.cliente.mensajes("c-familia")
        self.assertIn("messages", datos)
        self.assertIn("names", datos)
