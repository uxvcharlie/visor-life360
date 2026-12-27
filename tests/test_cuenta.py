"""Conectar y olvidar la cuenta desde la página (sin terminal)."""

import json
import unittest

from tests.base import ConLifeFalsa
from visor_life360 import credencial, cuenta, rutas, sondeo
from visor_life360.api import Cliente, ErrorLife360
from visor_life360.demo import TOKEN
from visor_life360.estado import Estado


class PruebasConectar(ConLifeFalsa):
    def setUp(self):
        super().setUp()
        self.estado = Estado()
        # El visor "de verdad" lee el token del disco (todavía no hay)
        self.real = Cliente(base=self.base, leer_token=credencial.leer, tiempo=5)

    def test_token_bueno_se_guarda(self):
        codigo, res = cuenta.conectar(self.real, self.estado, TOKEN)
        self.assertEqual((codigo, res), (200, {"ok": True, "nombre": "Ana"}))
        self.assertEqual(credencial.leer(), TOKEN)
        self.assertTrue(self.estado.forzar.is_set())

    def test_nunca_devuelve_el_token(self):
        _, res = cuenta.conectar(self.real, self.estado, TOKEN)
        self.assertNotIn(TOKEN, json.dumps(res))

    def test_limpia_lo_que_se_pega(self):
        """Acepta 'LIFE360_AUTH_TOKEN=…' con espacios, como sale al copiar."""
        codigo, _ = cuenta.conectar(self.real, self.estado, f"  LIFE360_AUTH_TOKEN={TOKEN}\n")
        self.assertEqual(codigo, 200)
        self.assertEqual(credencial.leer(), TOKEN)

    def test_formato_malo_no_toca_el_anterior(self):
        credencial.guardar(TOKEN)
        codigo, res = cuenta.conectar(self.real, self.estado, "una imagen copiada")
        self.assertEqual((codigo, res["clave"]), (400, "token_formato"))
        self.assertEqual(credencial.leer(), TOKEN)

    def test_life360_lo_rechaza(self):
        """Con forma de token pero Life360 dice 401: no se guarda."""
        codigo, res = cuenta.conectar(self.real, self.estado, "x" * 40)
        self.assertEqual((codigo, res["clave"]), (400, "token_rechazado"))
        self.assertFalse(rutas.archivo_token().exists())

    def test_sin_internet(self):
        self.falsa.detener()
        codigo, res = cuenta.conectar(self.real, self.estado, TOKEN)
        self.assertEqual((codigo, res["clave"]), (502, "sin_conexion"))
        self.assertFalse(rutas.archivo_token().exists())

    def test_en_demo_no(self):
        self.assertEqual(cuenta.conectar(self.real, self.estado, TOKEN, demo=True)[1]["clave"], "token_demo")

    def test_otra_cuenta_borra_lo_de_la_anterior(self):
        """Si el token es de otra persona, los círculos guardados ya no sirven."""
        credencial.guardar(TOKEN)
        sondeo.una_vuelta(self.real, self.estado, 0, 0.0)
        self.assertTrue(rutas.archivo_circulos().exists())
        self.estado.yo = "u-otra-cuenta"
        cuenta.conectar(self.real, self.estado, TOKEN)
        self.assertFalse(rutas.archivo_circulos().exists())
        self.assertFalse(rutas.archivo_ultimo().exists())
        self.assertEqual(self.estado.yo, "u-ana")

    def test_olvidar(self):
        credencial.guardar(TOKEN)
        sondeo.una_vuelta(self.real, self.estado, 0, 0.0)
        codigo, _ = cuenta.olvidar(self.estado)
        self.assertEqual(codigo, 200)
        for archivo in (rutas.archivo_token(), rutas.archivo_circulos(), rutas.archivo_ultimo()):
            self.assertFalse(archivo.exists(), archivo)
        self.assertEqual((self.estado.circulos, self.estado.error_clave), ([], "sin_token"))


    def test_el_token_nuevo_se_guarda_antes_de_empezar_la_sesion(self):
        """Al revés, una consulta en medio usaría el token viejo como si fuera de la cuenta nueva."""
        credencial.guardar("v" * 40)
        self.estado.yo = "u-otra-cuenta"
        vistos = []
        original = self.estado.nueva_sesion
        self.estado.nueva_sesion = lambda **c: (vistos.append(credencial.leer()), original(**c))
        cuenta.conectar(self.real, self.estado, TOKEN)
        self.assertEqual(vistos, [TOKEN])

    def test_cambiar_a_media_vuelta_pide_otra(self):
        """La vuelta que se descarta pudo gastar el "actualiza ya" de la cuenta nueva."""
        original = self.cliente.miembros

        def miembros(cid):
            self.estado.sesion += 1
            return original(cid)

        self.cliente.miembros = miembros
        sondeo.una_vuelta(self.cliente, self.estado, 0, 0.0)
        self.assertTrue(self.estado.forzar.is_set())
        self.assertEqual(self.estado.circulos, [])

    def test_olvidar_con_una_consulta_a_medias(self):
        """Si olvidas mientras Life360 contesta, esa respuesta no vuelve a guardar nada."""
        credencial.guardar(TOKEN)
        original = self.real.miembros

        def miembros_lentos(cid):
            if rutas.archivo_token().exists():
                cuenta.olvidar(self.estado)
            return original(cid) if rutas.archivo_token().exists() else {}

        self.real.miembros = miembros_lentos
        sondeo.una_vuelta(self.real, self.estado, 0, 0.0)
        for archivo in (rutas.archivo_token(), rutas.archivo_circulos(), rutas.archivo_ultimo()):
            self.assertFalse(archivo.exists(), archivo)
        self.assertEqual((self.estado.circulos, self.estado.yo, self.estado.error_clave), ([], None, "sin_token"))


class PruebasClaves(ConLifeFalsa):
    """Cada error lleva una clave: la página lo muestra en su idioma."""

    def test_sin_token(self):
        cliente = Cliente(base=self.base, leer_token=credencial.leer, tiempo=5)
        with self.assertRaises(ErrorLife360) as e:
            cliente.yo()
        self.assertEqual(e.exception.clave, "sin_token")

    def test_token_malo_guardado(self):
        rutas.crear_carpeta()
        rutas.archivo_token().write_text("tiene espacios en medio", encoding="ascii")
        cliente = Cliente(base=self.base, leer_token=credencial.leer, tiempo=5)
        with self.assertRaises(ErrorLife360) as e:
            cliente.yo()
        self.assertEqual(e.exception.clave, "token_malo")

    def test_por_status(self):
        for status, clave in ((401, "token_vencido"), (429, "demasiadas"), (403, "bloqueado"), (500, "life360")):
            self.assertEqual(ErrorLife360(status, "x").clave, clave)

    def test_vuelta_anota_la_clave(self):
        estado = Estado()
        self.falsa.siguiente_error = (429, {})
        sondeo.una_vuelta(self.cliente, estado, 0, 0.0)
        self.assertEqual((estado.error_clave, estado.error_datos), ("demasiadas", {"status": 429}))
        sondeo.una_vuelta(self.cliente, estado, 0, 0.0)
        self.assertIsNone(estado.error_clave)


if __name__ == "__main__":
    unittest.main()
