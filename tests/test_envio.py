import unittest

from tests.base import ConLifeFalsa
from visor_life360 import envio, sondeo
from visor_life360.estado import Estado


class PruebasEnvio(ConLifeFalsa):
    def setUp(self):
        super().setUp()
        self.estado = Estado()
        self.estado.circulos = sondeo.consultar(self.cliente, self.estado, con_extras=False)
