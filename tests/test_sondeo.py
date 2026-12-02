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

    def test_extras(self):
        """Con extras vienen chat, datos del círculo, lugares y batería baja."""
        familia = sondeo.consultar(self.cliente, self.estado, con_extras=True)[0]
        self.assertTrue(familia["mensajes"])
        self.assertEqual(familia["info"]["miembros"], 4.0)
        self.assertEqual(len(familia["lugares"]), 2)
        self.assertEqual(familia["bateria_baja"], ["u-beto"])

    def test_mensajes_mios(self):
        """Los mensajes que mandaste tú vienen marcados."""
        self.falsa.mensajes["c-amigos"].append({"id": "x", "userId": "u-ana", "text": "hola", "toUserId": [], "timestamp": 1})
        amigos = sondeo.consultar(self.cliente, self.estado, con_extras=True)[1]
        self.assertEqual([m["mio"] for m in amigos["mensajes"]], [True])

    def test_sin_extras_reusa_los_anteriores(self):
        """Entre vueltas sin extras, se conservan los de antes."""
        self.estado.circulos = sondeo.consultar(self.cliente, self.estado, con_extras=True)
        otra = sondeo.consultar(self.cliente, self.estado, con_extras=False)
        self.assertEqual(otra[0]["lugares"], self.estado.circulos[0]["lugares"])

    def test_guarda_los_circulos(self):
        """La lista de círculos se guarda en disco para no pedirla siempre."""
        sondeo.consultar(self.cliente, self.estado, con_extras=False)
        guardados = json.loads(rutas.archivo_circulos().read_text(encoding="utf-8"))
        self.assertEqual(guardados[0], {"id": "c-familia", "nombre": "Familia"})

    def test_usa_los_circulos_guardados(self):
        """Si ya están guardados, no se le piden a Life360."""
        rutas.crear_carpeta()
        rutas.archivo_circulos().write_text('[{"id": "c-amigos", "nombre": "Solo amigos"}]', encoding="utf-8")
        circulos = sondeo.consultar(self.cliente, self.estado, con_extras=False)
        self.assertEqual([c["nombre"] for c in circulos], ["Solo amigos"])

    def test_vuelta_buena(self):
        """Una vuelta sin errores limpia el error y agenda la siguiente."""
        self.estado.error = "algo viejo"
        intento, _ = sondeo.una_vuelta(self.cliente, self.estado, 3, 0.0)
        self.assertEqual(intento, 0)
        self.assertIsNone(self.estado.error)
        self.assertGreater(self.estado.proxima, time.time())

    def test_vuelta_con_error(self):
        """Un 429 queda anotado y la siguiente vuelta se aplaza."""
        self.falsa.siguiente_error = (429, {})
        intento, _ = sondeo.una_vuelta(self.cliente, self.estado, 0, 0.0)
        self.assertEqual(intento, 1)
        self.assertIn("429", self.estado.error)
        self.assertGreaterEqual(self.estado.proxima - time.time(), 100)

    def test_token_vencido(self):
        """Un 401 explica cómo poner el token otra vez."""
        self.falsa.siguiente_error = (401, {})
        sondeo.una_vuelta(self.cliente, self.estado, 0, 0.0)
        self.assertEqual(self.estado.error_clave, "token_vencido")
        self.assertIn("Cuenta de Life360", self.estado.error)

    def test_error_raro_no_congela(self):
        """Un error inesperado se muestra y se reintenta en 1 minuto."""
        self.cliente.miembros = lambda cid: 1 / 0
        intento, _ = sondeo.una_vuelta(self.cliente, self.estado, 0, 0.0)
        self.assertEqual(intento, 1)
        self.assertIn("ZeroDivisionError", self.estado.error)

    def test_se_apaga_sin_nadie(self):
        """Si nadie mira el mapa en 15 min, el bucle apaga el servidor."""
        apagado = []
        self.estado.ultima_vista = time.time() - sondeo.APAGAR_TRAS - 1
        sondeo.bucle(self.cliente, self.estado, lambda: apagado.append(True))
        self.assertEqual(apagado, [True])


if __name__ == "__main__":
    unittest.main()
