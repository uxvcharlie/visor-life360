import unittest

from visor_life360.espera import TOPE, espera_tras_error


class PruebasEspera(unittest.TestCase):
    def test_sin_internet_reintenta_rapido(self):
        """Un corte de internet se reintenta a los 15 s, no a los 10 min."""
        self.assertEqual(espera_tras_error(-1, 1), 15)
