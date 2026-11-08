import contextlib
import io
import unittest
from unittest import mock

from tests.base import ConConfig
from visor_life360 import cli, credencial, rutas

EJEMPLO = "abcDEF0123456789abcdef0123456789"


def correr(*argumentos):
    """Corre el comando y devuelve (código de salida, lo que imprimió)."""
    salida = io.StringIO()
    with contextlib.redirect_stdout(salida):
        codigo = cli.main(list(argumentos) + ["--puerto", "1"])
    return codigo, salida.getvalue()


class PruebasComandos(ConConfig):
    def test_token_bueno(self):
        with mock.patch("getpass.getpass", return_value=f"LIFE360_AUTH_TOKEN={EJEMPLO}"):
            codigo, texto = correr("token")
        self.assertEqual(codigo, 0)
        self.assertIn("[OK]", texto)
        self.assertEqual(credencial.leer(), EJEMPLO)
