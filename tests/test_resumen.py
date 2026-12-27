import unittest

from visor_life360 import resumen

MIEMBRO = {
    "id": "u-1",
    "firstName": "Ana",
    "lastName": "Ejemplo",
    "isAdmin": "1",
    "createdAt": "1600000000",
    "pinNumber": "1234",
    "medical": {"bloodType": "O+"},
    "features": {"shareLocation": "1", "disconnected": "0"},
    "issues": {"title": "Location Services Off"},
    "communications": [
        {"channel": "Voice", "value": "+10000000000", "type": "Mobile"},
        {"channel": "Email", "value": "ana@ejemplo.com", "type": None},
    ],
    "location": {
        "latitude": "40.4168", "longitude": "-3.7038", "accuracy": "25",
        "timestamp": "1700000000", "since": "1699990000", "battery": "76",
        "charge": "1", "wifiState": "1", "name": "Casa",
        "address1": "Calle Inventada 1", "address2": "Madrid", "shortAddress": "Calle Inventada",
        "isDriving": "0", "inTransit": "0", "userActivity": "unknown", "speed": -1,
    },
}


class PruebasAyudas(unittest.TestCase):
    def test_numero(self):
        """Los números en texto se convierten; lo demás da None."""
        self.assertEqual(resumen.numero("12.5"), 12.5)
        self.assertEqual(resumen.numero(3), 3.0)
        self.assertIsNone(resumen.numero(None))
        self.assertIsNone(resumen.numero("abc"))

    def test_si(self):
        """Life360 dice "sí" de varias formas."""
        for valor in ("1", 1, True, "true", "True"):
            self.assertTrue(resumen.si(valor))
        for valor in ("0", 0, False, None, "false", ""):
            self.assertFalse(resumen.si(valor))

    def test_unir(self):
        """Se saltan las partes vacías al armar una dirección."""
        self.assertEqual(resumen.unir("Calle 1", None, "", "Centro"), "Calle 1, Centro")
        self.assertIsNone(resumen.unir(None, ""))


class PruebasMiembro(unittest.TestCase):
    def setUp(self):
        self.m = resumen.miembro(MIEMBRO)

    def test_nombre_completo(self):
        self.assertEqual(self.m["nombre"], "Ana Ejemplo")

    def test_ubicacion(self):
        """Latitud, longitud y precisión salen como números."""
        self.assertEqual((self.m["lat"], self.m["lon"], self.m["precision"]), (40.4168, -3.7038, 25.0))

    def test_lugar_y_direccion(self):
        self.assertEqual(self.m["lugar"], "Casa")
        self.assertEqual(self.m["direccion"], "Calle Inventada 1, Madrid")
        self.assertEqual(self.m["direccion_corta"], "Calle Inventada")

    def test_bateria_y_wifi(self):
        self.assertEqual(self.m["bateria"], 76.0)
        self.assertTrue(self.m["cargando"])
        self.assertTrue(self.m["wifi"])

    def test_velocidad_desconocida(self):
        """-1 significa que Life360 no sabe la velocidad."""
        self.assertEqual(self.m["velocidad"], -1.0)
        self.assertFalse(self.m["manejando"])

    def test_contacto(self):
        """Teléfono y correo salen de la lista communications."""
        self.assertEqual(self.m["telefono"], "+10000000000")
        self.assertEqual(self.m["correo"], "ana@ejemplo.com")

    def test_contacto_de_respaldo(self):
        """Sin communications, se usan loginPhone y loginEmail."""
        m = resumen.miembro({"loginPhone": "+1555", "loginEmail": "x@ejemplo.com"})
        self.assertEqual((m["telefono"], m["correo"]), ("+1555", "x@ejemplo.com"))

    def test_admin_y_fecha(self):
        self.assertTrue(self.m["admin"])
        self.assertEqual(self.m["cuenta_desde"], 1600000000.0)

    def test_aviso(self):
        """El aviso de Life360 se pasa tal cual; la página lo traduce."""
        self.assertEqual(self.m["aviso"], "Location Services Off")

    def test_no_pasa_datos_sensibles(self):
        """El PIN y los datos médicos nunca llegan a la página."""
        texto = repr(self.m)
        self.assertNotIn("1234", texto)
        self.assertNotIn("O+", texto)
        self.assertNotIn("pin", texto.lower())

    def test_miembro_sin_ubicacion(self):
        """Alguien sin ubicación no rompe nada: todo queda en None."""
        m = resumen.miembro({"id": "u-2", "firstName": "Beto", "location": None})
        self.assertIsNone(m["lat"])
        self.assertIsNone(m["bateria"])
        self.assertEqual(m["actividad"], "unknown")

    def test_miembro_vacio(self):
        """Hasta un miembro vacío tiene nombre para mostrar."""
        self.assertEqual(resumen.miembro({})["nombre"], "¿?")

    def test_no_comparte(self):
        m = resumen.miembro({"features": {"shareLocation": "0"}})
        self.assertFalse(m["comparte"])


class PruebasMensajes(unittest.TestCase):
    DATOS = {
        "messages": [
            {"id": "1", "userId": "u-1", "text": "👋 ¡Hola!", "toUserId": [], "timestamp": 1700000000},
            {"id": "2", "userId": "u-2", "text": "solo para ti", "toUserId": ["u-1"], "timestamp": 1700000100},
            {"id": "3", "userId": "u-x", "title": "sin texto", "photo": "https://ejemplo.com/f.jpg"},
        ],
        "names": {"u-1": {"name": "Ana", "status": "A"}, "u-2": {"name": "Beto", "status": "A"}},
    }

    def test_autor(self):
        lista = resumen.mensajes(self.DATOS)
        self.assertEqual([m["autor"] for m in lista[:2]], ["Beto", "Ana"])

    def test_privado(self):
        """Los privados traen a quién iban."""
        lista = resumen.mensajes(self.DATOS)
        self.assertEqual(lista[0]["para"], ["Ana"])
        self.assertEqual(lista[1]["para"], [])

    def test_titulo_y_foto(self):
        """Sin texto se usa el título; las fotos se marcan."""
        tercero = resumen.mensajes(self.DATOS)[2]
        self.assertEqual(tercero["texto"], "sin texto")
        self.assertTrue(tercero["foto"])

    def test_mios(self):
        """Con tu id, se marcan los mensajes que mandaste tú."""
        lista = resumen.mensajes(self.DATOS, yo="u-1")
        self.assertEqual([m["mio"] for m in lista], [False, True, False])
        self.assertFalse(any(m["mio"] for m in resumen.mensajes(self.DATOS)))

    def test_autor_id(self):
        """Cada mensaje trae el id de quien lo escribió (la página busca su foto)."""
        lista = resumen.mensajes(self.DATOS)
        self.assertEqual([m["autor_id"] for m in lista], ["u-2", "u-1", "u-x"])

    def test_orden_cronologico_desordenado(self):
        """Si Life360 manda mensajes desordenados, se ordenan del más nuevo al más viejo antes de recortar."""
        desordenados = {
            "messages": [
                {"id": "a", "userId": "u-1", "text": "hace dos días", "timestamp": 1700000200},
                {"id": "b", "userId": "u-2", "text": "hace tres semanas", "timestamp": 1700000050},
                {"id": "c", "userId": "u-1", "text": "sin fecha"},
                {"id": "d", "userId": "u-1", "text": "hace una semana", "timestamp": 1700000100},
                {"id": "e", "userId": "u-2", "text": "recién enviado", "timestamp": 1700000900},
            ],
            "names": self.DATOS["names"],
        }
        lista = resumen.mensajes(desordenados, cuantos=3)
        self.assertEqual([m["id"] for m in lista], ["e", "a", "d"])

    def test_limite(self):
        self.assertEqual(len(resumen.mensajes(self.DATOS, cuantos=1)), 1)

    def test_sin_mensajes(self):
        self.assertEqual(resumen.mensajes({}), [])


class PruebasCirculo(unittest.TestCase):
    def test_info(self):
        info = resumen.info_circulo({"color": "#123456", "createdAt": "1600000000",
                                     "memberCount": "4", "unreadMessages": "2",
                                     "features": {"premium": "0"}})
        self.assertEqual(info, {"color": "#123456", "creado": 1600000000.0, "miembros": 4.0,
                                "sin_leer": 2.0, "premium": False})

    def test_color_sin_numeral(self):
        """Life360 manda "da22d5" sin #: así no sirve en CSS y el punto salía invisible."""
        self.assertEqual(resumen.info_circulo({"color": "da22d5"})["color"], "#da22d5")
        self.assertEqual(resumen.info_circulo({"color": "#ABC"})["color"], "#ABC")

    def test_color_raro_se_descarta(self):
        """Lo que no sea un hexadecimal no llega a la página (va a un estilo)."""
        self.assertIsNone(resumen.info_circulo({"color": "red;background:url(x)"})["color"])
        self.assertIsNone(resumen.info_circulo({})["color"])

    def test_lugar(self):
        p = resumen.lugar({"name": "Escuela", "latitude": "1.5", "longitude": "2.5", "radius": "150"})
        self.assertEqual(p, {"nombre": "Escuela", "lat": 1.5, "lon": 2.5, "radio": 150.0})

    def test_lugar_sin_nombre(self):
        self.assertEqual(resumen.lugar({})["nombre"], "Lugar")


if __name__ == "__main__":
    unittest.main()
