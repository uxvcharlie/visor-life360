import unittest

from tests.base import ConLifeFalsa
from visor_life360 import envio, sondeo
from visor_life360.estado import Estado


class PruebasEnvio(ConLifeFalsa):
    def setUp(self):
        super().setUp()
        self.estado = Estado()
        self.estado.circulos = sondeo.consultar(self.cliente, self.estado, con_extras=False)

    def enviar(self, cid, texto, para=None):
        return envio.enviar(self.cliente, self.estado, cid, texto, para)

    def test_a_todo_el_circulo(self):
        codigo, respuesta = self.enviar("c-familia", "❤️ ¡Te quiero!")
        self.assertEqual((codigo, respuesta), (200, {"ok": True}))
        self.assertEqual(self.falsa.enviados[-1]["text"], "❤️ ¡Te quiero!")

    def test_quita_espacios(self):
        self.enviar("c-familia", "   hola   ")
        self.assertEqual(self.falsa.enviados[-1]["text"], "hola")

    def test_circulo_inexistente(self):
        self.assertEqual(self.enviar("c-otro", "hola")[0], 400)

    def test_texto_vacio_o_largo(self):
        self.assertEqual(self.enviar("c-familia", "   ")[0], 400)
        self.assertEqual(self.enviar("c-familia", "a" * (envio.LARGO_MAX + 1))[0], 400)
        self.assertEqual(self.falsa.enviados, [])

    def test_no_a_ti_mismo(self):
        """No te puedes mandar un privado a ti."""
        self.assertEqual(self.enviar("c-amigos", "hola", ["u-ana"])[0], 400)

    def test_no_a_alguien_de_otro_circulo(self):
        """Beto no está en Amigos: no se le puede escribir por ese círculo."""
        self.assertEqual(self.enviar("c-amigos", "hola", ["u-beto"])[0], 400)

    def test_privado_bloqueado_sin_comprobar(self):
        """En un círculo grande, los privados esperan a la comprobación."""
        codigo, respuesta = self.enviar("c-familia", "secreto", ["u-caro"])
        self.assertEqual(codigo, 409)
        self.assertIn("círculo de 2", respuesta["error"])
        self.assertEqual(self.falsa.enviados, [])

    def test_comprobacion_en_circulo_de_dos(self):
        """En un círculo de 2 se manda y se mira si Life360 guardó el destinatario."""
        codigo, respuesta = self.enviar("c-amigos", "prueba", ["u-caro"])
        self.assertEqual((codigo, respuesta.get("comprobacion")), (200, True))
        self.assertTrue(envio.privados_comprobados())

    def test_despues_de_comprobar(self):
        """Comprobado una vez, ya se pueden mandar en círculos grandes."""
        self.enviar("c-amigos", "prueba", ["u-caro"])
        codigo, _ = self.enviar("c-familia", "secreto", ["u-dani"])
        self.assertEqual(codigo, 200)
        self.assertEqual(self.falsa.enviados[-1]["toUserId"], ["u-dani"])

    def test_pide_actualizar(self):
        """Después de mandar, se trae el chat otra vez."""
        self.enviar("c-familia", "hola")
        self.assertTrue(self.estado.forzar.is_set())

    def test_error_de_life360(self):
        self.falsa.siguiente_error = (500, {})
        codigo, respuesta = self.enviar("c-familia", "hola")
        self.assertEqual(codigo, 502)
        self.assertIn("500", respuesta["error"])


class PruebasLife360IgnoraDestinatario(ConLifeFalsa):
    """Si Life360 ignorara a quién va, los privados quedan bloqueados."""

    respetar_destinatario = False

    def test_quedan_bloqueados(self):
        estado = Estado()
        estado.circulos = sondeo.consultar(self.cliente, estado, con_extras=False)
        codigo, respuesta = envio.enviar(self.cliente, estado, "c-amigos", "prueba", ["u-caro"])
        self.assertEqual((codigo, respuesta.get("comprobacion")), (200, False))
        self.assertFalse(envio.privados_comprobados())
        codigo, _ = envio.enviar(self.cliente, estado, "c-familia", "secreto", ["u-caro"])
        self.assertEqual(codigo, 409)


if __name__ == "__main__":
    unittest.main()
