import unittest

from visor_life360.espera import TOPE, espera_tras_error


class PruebasEspera(unittest.TestCase):
    def test_sin_internet_reintenta_rapido(self):
        """Un corte de internet se reintenta a los 15 s, no a los 10 min."""
        self.assertEqual(espera_tras_error(-1, 1), 15)

    def test_se_duplica(self):
        """Cada error seguido duplica la espera."""
        self.assertEqual([espera_tras_error(-1, i) for i in (1, 2, 3)], [15, 30, 60])

    def test_tiene_tope(self):
        """La espera nunca pasa del máximo de cada caso."""
        self.assertEqual(espera_tras_error(-1, 50), 300)
        self.assertEqual(espera_tras_error(429, 50), 1800)

    def test_demasiadas_peticiones(self):
        """Con 429 se espera más que con un corte de internet."""
        self.assertGreater(espera_tras_error(429, 1), espera_tras_error(-1, 1))

    def test_respeta_retry_after(self):
        """Si Life360 dice cuánto esperar, se le hace caso."""
        self.assertEqual(espera_tras_error(429, 1, retry_after=90), 90)

    def test_retry_after_minimo(self):
        """Pero nunca menos de 30 s, para no insistir."""
        self.assertEqual(espera_tras_error(429, 1, retry_after=2), 30)

    def test_retry_after_maximo(self):
        self.assertEqual(espera_tras_error(429, 1, retry_after=99999), TOPE)
