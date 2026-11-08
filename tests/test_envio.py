import unittest

from tests.base import ConLifeFalsa
from visor_life360 import envio, sondeo
from visor_life360.estado import Estado


class PruebasEnvio(ConLifeFalsa):
    def setUp(self):
        super().setUp()
        self.estado = Estado()
        self.estado.circulos = sondeo.consultar(self.cliente, self.estado, con_extras=False)

    def enviar(self, cid, texto, para=None):
        return envio.enviar(self.cliente, self.estado, cid, texto, para)

    def test_a_todo_el_circulo(self):
        codigo, respuesta = self.enviar("c-familia", "❤️ ¡Te quiero!")
        self.assertEqual((codigo, respuesta), (200, {"ok": True}))
        self.assertEqual(self.falsa.enviados[-1]["text"], "❤️ ¡Te quiero!")
