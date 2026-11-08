import unittest

from tests.base import ConLifeFalsa, puerto_libre
from visor_life360 import credencial
from visor_life360.api import Cliente, ErrorLife360, leer_retry_after


class PruebasCliente(ConLifeFalsa):
    def test_yo(self):
        """Pide tu propia cuenta."""
        self.assertEqual(self.cliente.yo()["id"], "u-ana")

    def test_circulos(self):
        nombres = [c["name"] for c in self.cliente.circulos()]
        self.assertEqual(nombres, ["Familia", "Amigos"])

    def test_miembros(self):
        self.assertEqual(len(self.cliente.miembros("c-familia")), 4)

    def test_mensajes(self):
        datos = self.cliente.mensajes("c-familia")
        self.assertIn("messages", datos)
        self.assertIn("names", datos)

    def test_lugares_y_alertas(self):
        self.assertEqual(len(self.cliente.lugares("c-familia")), 2)
        self.assertTrue(any(a["lowBattery"] for a in self.cliente.alertas("c-familia")))

    def test_circulo(self):
        self.assertEqual(self.cliente.circulo("c-amigos")["memberCount"], "2")

    def test_enviar_mensaje(self):
        """Lo que se manda llega con type=message y el texto."""
        self.cliente.enviar_mensaje("c-amigos", "👋 ¡Hola!")
        self.assertEqual(self.falsa.enviados[-1]["text"], "👋 ¡Hola!")
        self.assertEqual(self.falsa.enviados[-1]["toUserId"], [])

    def test_enviar_privado(self):
        """Con destinatario, viaja en toUserId[]."""
        self.cliente.enviar_mensaje("c-familia", "solo para ti", ["u-caro"])
        self.assertEqual(self.falsa.enviados[-1]["toUserId"], ["u-caro"])


class PruebasErrores(ConLifeFalsa):
    def test_token_malo(self):
        """Un token que Life360 no acepta da 401."""
        cliente = Cliente(base=self.base, leer_token=lambda: "x" * 30, tiempo=5)
        with self.assertRaises(ErrorLife360) as error:
            cliente.yo()
        self.assertEqual(error.exception.status, 401)

    def test_motivo_en_el_mensaje(self):
        """El errorMessage de Life360 aparece en el error."""
        with self.assertRaises(ErrorLife360) as error:
            self.cliente.pedir("/v3/no-existe")
        self.assertIn("Not Found", str(error.exception))

    def test_retry_after(self):
        """Un 429 trae cuántos segundos pidió esperar Life360."""
        self.falsa.siguiente_error = (429, {"retry-after": "42"})
        with self.assertRaises(ErrorLife360) as error:
            self.cliente.yo()
        self.assertEqual((error.exception.status, error.exception.retry_after), (429, 42.0))

    def test_sin_token(self):
        """Sin token guardado, el error tiene status 0 y dice qué hacer."""
        cliente = Cliente(base=self.base, leer_token=credencial.leer, tiempo=5)
        with self.assertRaises(ErrorLife360) as error:
            cliente.yo()
        self.assertEqual(error.exception.status, 0)

    def test_sin_conexion(self):
        """Si no hay nada escuchando, status -1."""
        cliente = Cliente(base=f"http://127.0.0.1:{puerto_libre()}", leer_token=lambda: "x" * 30, tiempo=2)
        with self.assertRaises(ErrorLife360) as error:
            cliente.yo()
        self.assertEqual(error.exception.status, -1)


class PruebasRetryAfter(unittest.TestCase):
    def test_valores(self):
        self.assertEqual(leer_retry_after({"retry-after": "10"}), 10.0)
        self.assertIsNone(leer_retry_after({}))
        self.assertIsNone(leer_retry_after({"retry-after": "Wed, 21 Oct 2015 07:28:00 GMT"}))


if __name__ == "__main__":
    unittest.main()
