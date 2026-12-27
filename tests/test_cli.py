import contextlib
import io
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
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

    def test_token_malo(self):
        """Si pegas otra cosa, avisa y no guarda nada."""
        with mock.patch("getpass.getpass", return_value="hola"):
            codigo, texto = correr("token")
        self.assertEqual(codigo, 1)
        self.assertIn("no se tocó", texto)
        self.assertFalse(rutas.archivo_token().exists())

    def test_el_token_no_se_imprime(self):
        """El token nunca aparece en la pantalla."""
        with mock.patch("getpass.getpass", return_value=EJEMPLO):
            _, texto = correr("token")
        self.assertNotIn(EJEMPLO, texto)

    def test_olvidar(self):
        credencial.guardar(EJEMPLO)
        codigo, texto = correr("olvidar")
        self.assertEqual(codigo, 0)
        self.assertFalse(rutas.archivo_token().exists())

    def test_olvidar_borra_tambien_los_circulos_y_la_foto(self):
        credencial.guardar(EJEMPLO)
        for archivo in (rutas.archivo_circulos(), rutas.archivo_ultimo()):
            archivo.write_text("[]", encoding="utf-8")
        correr("olvidar")
        self.assertFalse(rutas.archivo_circulos().exists())
        self.assertFalse(rutas.archivo_ultimo().exists())

    def test_token_nuevo_no_hereda_datos_de_otra_cuenta(self):
        rutas.crear_carpeta()
        for archivo in (rutas.archivo_circulos(), rutas.archivo_ultimo()):
            archivo.write_text("[]", encoding="utf-8")
        with mock.patch("getpass.getpass", return_value=EJEMPLO):
            correr("token")
        self.assertFalse(rutas.archivo_circulos().exists())
        self.assertFalse(rutas.archivo_ultimo().exists())

    def test_olvidar_avisa_al_visor_abierto(self):
        """Si no, el mapa abierto seguiría con las ubicaciones en memoria."""
        with mock.patch.object(cli, "llamar", return_value={"ok": True}) as llamar:
            correr("olvidar")
        llamar.assert_called_with(1, "/api/olvidar", "POST")

    def test_circulos(self):
        rutas.crear_carpeta()
        rutas.archivo_circulos().write_text("[]", encoding="utf-8")
        correr("circulos")
        self.assertFalse(rutas.archivo_circulos().exists())

    def test_parar_sin_visor(self):
        """Si no hay visor abierto, lo dice."""
        codigo, texto = correr("parar")
        self.assertEqual(codigo, 1)
        self.assertIn("No hay", texto)

    def test_puerto_ocupado_por_otro_programa(self):
        """Si otro programa responde en el puerto, no se confunde con el visor."""

        class Otro(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"circulos": []}')

        otro = HTTPServer(("127.0.0.1", 0), Otro)
        threading.Thread(target=otro.serve_forever, daemon=True).start()
        try:
            salida = io.StringIO()
            with contextlib.redirect_stdout(salida):
                codigo = cli.main(["--puerto", str(otro.server_address[1]), "--no-abrir"])
        finally:
            otro.shutdown()
            otro.server_close()
        self.assertEqual(codigo, 1)
        self.assertIn("otro programa", salida.getvalue())

    def test_version(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()) as salida:
            cli.main(["--version"])
        self.assertIn("visor-life360", salida.getvalue())

    def test_puerto_por_defecto(self):
        """El demo usa otro puerto para poder abrir los dos a la vez."""
        p = cli.crear_parser()
        self.assertIsNone(p.parse_args([]).puerto)
        self.assertNotEqual(cli.PUERTO, cli.PUERTO_DEMO)


class PruebasSinConsola(ConConfig):
    """En Windows el paquete usa pythonw.exe: no hay consola y lo impreso va a visor.log."""

    def test_va_al_log(self):
        import sys
        from visor_life360 import cli, rutas
        antes = sys.stdout, sys.stderr
        try:
            sys.stdout = sys.stderr = None
            with self.assertRaises(SystemExit):
                cli.main(["--version"])
            sys.stdout.flush()
            log = sys.stdout
        finally:
            sys.stdout, sys.stderr = antes
        log.close()
        self.assertIn("visor-life360", (rutas.carpeta_config() / "visor.log").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
