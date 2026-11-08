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
