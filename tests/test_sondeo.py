import json
import os
import time
import unittest

from tests.base import ConLifeFalsa
from visor_life360 import rutas, sondeo
from visor_life360.api import ErrorLife360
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
        """Con extras vienen chat, datos del círculo y lugares."""
        familia = sondeo.consultar(self.cliente, self.estado, con_extras=True)[0]
        self.assertTrue(familia["mensajes"])
        self.assertEqual(familia["info"]["miembros"], 4.0)
        self.assertEqual(len(familia["lugares"]), 2)

    def test_no_pide_alertas_de_bateria(self):
        """/member/alerts es la preferencia de avisos ("avísame si se le baja"),
        no el estado: Life360 marca lowBattery a gente con 95 %. La batería baja
        se calcula en la página con el porcentaje real, así que no se pide."""
        self.cliente.alertas = lambda cid: self.fail("no debe pedir /member/alerts")
        familia = sondeo.consultar(self.cliente, self.estado, con_extras=True)[0]
        self.assertNotIn("bateria_baja", familia)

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

    def _guardar_viejos(self, hace):
        """Lista guardada con un solo círculo, escrita hace `hace` segundos."""
        rutas.crear_carpeta()
        archivo = rutas.archivo_circulos()
        archivo.write_text('[{"id": "c-amigos", "nombre": "Solo amigos"}]', encoding="utf-8")
        viejo = time.time() - hace
        os.utime(archivo, (viejo, viejo))

    def test_lista_vieja_se_vuelve_a_pedir(self):
        """Entraste a un círculo nuevo: pasado CIRCULOS_CADA, la lista se pide otra vez."""
        self._guardar_viejos(sondeo.CIRCULOS_CADA + 60)
        circulos = sondeo.consultar(self.cliente, self.estado, con_extras=False)
        self.assertEqual([c["nombre"] for c in circulos], ["Familia", "Amigos"])
        guardados = json.loads(rutas.archivo_circulos().read_text(encoding="utf-8"))
        self.assertEqual(len(guardados), 2)

    def test_actualizar_pide_la_lista(self):
        """Con "Actualizar" en la página se pide aunque la guardada sea reciente."""
        self._guardar_viejos(10)
        circulos = sondeo.consultar(self.cliente, self.estado, con_extras=False, refrescar_circulos=True)
        self.assertEqual([c["nombre"] for c in circulos], ["Familia", "Amigos"])

    def test_mandar_un_mensaje_no_pide_la_lista(self):
        """Enviar trae el chat de nuevo, pero no gasta la consulta que Life360 más limita."""
        self._guardar_viejos(hace=60)
        self.cliente.circulos = lambda: self.fail("no debe pedir /v4/circles")
        self.estado.forzar.set()
        sondeo.una_vuelta(self.cliente, self.estado, 0, 0.0)
        self.assertIsNone(self.estado.error)

    def test_el_boton_actualizar_si_pide_la_lista(self):
        self._guardar_viejos(hace=60)
        self.estado.pedir_circulos = True
        self.estado.forzar.set()
        sondeo.una_vuelta(self.cliente, self.estado, 0, 0.0)
        self.assertEqual(len(self.estado.circulos), 2)
        self.assertFalse(self.estado.pedir_circulos)

    def test_sin_internet_no_alarga_la_lista_vieja(self):
        """Al volver la conexión se pide la lista, sin esperar otros 30 minutos."""
        self._guardar_viejos(hace=sondeo.CIRCULOS_CADA + 60)
        antes = rutas.archivo_circulos().stat().st_mtime

        def sin_red():
            raise ErrorLife360(-1, "Sin conexión")

        self.cliente.circulos = sin_red
        self.assertEqual(len(sondeo.cargar_circulos(self.cliente)), 1)
        self.assertEqual(rutas.archivo_circulos().stat().st_mtime, antes)

    def test_un_circulo_que_falla_no_tumba_a_los_demas(self):
        """Si te sacaron de un círculo (404), los otros siguen en el mapa."""
        original = self.cliente.miembros

        def miembros(cid):
            if cid == "c-amigos":
                raise ErrorLife360(404, "Not Found")
            return original(cid)

        self.cliente.miembros = miembros
        familia, amigos = sondeo.consultar(self.cliente, self.estado, con_extras=False)
        self.assertEqual((len(familia["miembros"]), amigos["miembros"]), (4, []))
        self.assertEqual((familia["de_antes"], amigos["de_antes"]), (False, True))

    def test_respeta_el_retry_after_de_la_lista(self):
        self._guardar_viejos(hace=sondeo.CIRCULOS_CADA + 60)

        def limitada():
            raise ErrorLife360(429, "Too Many Requests", retry_after=3600)

        self.cliente.circulos = limitada
        sondeo.cargar_circulos(self.cliente)
        toca = rutas.archivo_circulos().stat().st_mtime + sondeo.CIRCULOS_CADA
        self.assertAlmostEqual(toca, time.time() + 3600, delta=5)

    def test_lista_limitada_usa_la_guardada(self):
        """Si Life360 limita /v4/circles (429), sigue con la guardada, sin error."""
        self._guardar_viejos(sondeo.CIRCULOS_CADA + 60)

        def limitado():
            raise ErrorLife360(429, "Demasiadas")
        self.cliente.circulos = limitado
        circulos = sondeo.consultar(self.cliente, self.estado, con_extras=False)
        self.assertEqual([c["nombre"] for c in circulos], ["Solo amigos"])
        # No lo vuelve a intentar en cada vuelta: espera otro CIRCULOS_CADA
        self.assertLess(time.time() - rutas.archivo_circulos().stat().st_mtime, 5)

    def test_token_malo_al_pedir_la_lista_si_avisa(self):
        """Un token vencido no se esconde detrás de la lista guardada."""
        self._guardar_viejos(sondeo.CIRCULOS_CADA + 60)

        def vencido():
            raise ErrorLife360(401, "Vencido")
        self.cliente.circulos = vencido
        with self.assertRaises(ErrorLife360):
            sondeo.consultar(self.cliente, self.estado, con_extras=False)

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
