import json
import time
import unittest

from tests.base import ConLifeFalsa
from visor_life360 import rutas, sondeo
from visor_life360.estado import Estado


class PruebasSondeo(ConLifeFalsa):
    def setUp(self):
        super().setUp()
        self.estado = Estado()

    def test_consulta_completa(self):
        """Una vuelta trae los dos círculos con sus miembros."""
        circulos = sondeo.consultar(self.cliente, self.estado, con_extras=True)
        self.assertEqual([c["nombre"] for c in circulos], ["Familia", "Amigos"])
        self.assertEqual(len(circulos[0]["miembros"]), 4)

    def test_sabe_quien_eres(self):
        sondeo.consultar(self.cliente, self.estado, con_extras=False)
        self.assertEqual(self.estado.yo, "u-ana")
