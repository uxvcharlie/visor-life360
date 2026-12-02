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

    def test_decodifica_caracteres_escapados(self):
        """Las cookies a veces traen '+' como %2B."""
        self.assertEqual(credencial.limpiar("abc%2Bdef0123456789abcdef"), "abc+def0123456789abcdef")

    def test_rechaza_texto_corto(self):
        """Algo de menos de 20 caracteres no es un token."""
        with self.assertRaises(credencial.TokenInvalido):
            credencial.limpiar("hola")

    def test_rechaza_caracteres_raros(self):
        """Texto con caracteres que un token no tiene se rechaza."""
        with self.assertRaises(credencial.TokenInvalido):
            credencial.limpiar("esto no es un token <script>")

    def test_rechaza_frases(self):
        """Una frase sin espacios tendría forma de token: con espacios, no."""
        with self.assertRaises(credencial.TokenInvalido):
            credencial.limpiar("una imagen o cualquier otra cosa larga")

    def test_rechaza_vacio(self):
        """Vacío o None se rechazan con el mismo error."""
        for valor in ("", None, "   "):
            with self.assertRaises(credencial.TokenInvalido):
                credencial.limpiar(valor)


class PruebasGuardar(ConConfig):
    def test_guardar_y_leer(self):
        """Lo que se guarda es lo mismo que se lee."""
        credencial.guardar(EJEMPLO)
        self.assertEqual(credencial.leer(), EJEMPLO)

    def test_guardar_devuelve_el_largo(self):
        """guardar() devuelve cuántos caracteres tiene el token limpio."""
        self.assertEqual(credencial.guardar(f"Bearer {EJEMPLO}"), len(EJEMPLO))

    def test_token_invalido_no_borra_el_anterior(self):
        """Si pegas algo que no es token, el que ya tenías sigue igual."""
        credencial.guardar(EJEMPLO)
        with self.assertRaises(credencial.TokenInvalido):
            credencial.guardar("una imagen o cualquier otra cosa")
        self.assertEqual(credencial.leer(), EJEMPLO)

    def test_leer_sin_token(self):
        """Sin token guardado, el error dice qué hacer."""
        with self.assertRaises(credencial.TokenInvalido) as error:
            credencial.leer()
        self.assertIsInstance(error.exception, credencial.SinToken)

    def test_leer_archivo_binario(self):
        """Si el archivo tiene basura (por ejemplo, una imagen), se avisa claro."""
        rutas.crear_carpeta()
        rutas.archivo_token().write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe")
        with self.assertRaises(credencial.TokenInvalido) as error:
            credencial.leer()
        self.assertIn("no es texto", str(error.exception))

    def test_borrar(self):
        """borrar() quita el token y dice si había uno."""
        credencial.guardar(EJEMPLO)
        self.assertTrue(credencial.borrar())
        self.assertFalse(credencial.borrar())
        self.assertFalse(rutas.archivo_token().exists())

    @unittest.skipIf(sys.platform == "win32", "los permisos de Linux no aplican en Windows")
    def test_solo_tu_puedes_leerlo(self):
        """En Linux el archivo queda con permisos 600 y la carpeta con 700."""
        credencial.guardar(EJEMPLO)
        self.assertEqual(os.stat(rutas.archivo_token()).st_mode & 0o777, 0o600)
        self.assertEqual(os.stat(rutas.carpeta_config()).st_mode & 0o777, 0o700)


if __name__ == "__main__":
    unittest.main()
