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

    def test_token_se_revisa_seguido(self):
        """Si falta el token, se revisa cada poco para notar cuando lo pongas."""
        self.assertEqual(espera_tras_error(0, 1), 15)
        self.assertEqual(espera_tras_error(0, 10), 60)

    def test_errores_desconocidos(self):
        """Un 500 o cualquier otro error espera 1 min y sube hasta 15."""
        self.assertEqual(espera_tras_error(500, 1), 60)
        self.assertEqual(espera_tras_error(502, 20), 900)

    def test_intento_cero(self):
        """Un intento 0 o negativo se trata como el primero."""
        self.assertEqual(espera_tras_error(-1, 0), 15)


if __name__ == "__main__":
    unittest.main()
