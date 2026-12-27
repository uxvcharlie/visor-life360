"""Las paletas de estilos.css: completas y con contraste suficiente para leer."""

import re
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "visor_life360" / "web"
CSS = (WEB / "estilos.css").read_text(encoding="utf-8")
JS = (WEB / "apariencia.js").read_text(encoding="utf-8")


def variables(bloque):
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", bloque))


def lista_js(nombre):
    return re.findall(r'"(\w+)"', re.search(rf"const {nombre} = \[(.*?)\]", JS)[1])


def leer_paletas():
    base = variables(re.search(r":root \{(.*?)\n\}", CSS, re.S)[1])
    paletas = {"ciruela": base}
    for nombre, bloque in re.findall(r'\[data-paleta="(\w+)"\] \{(.*?)\n\}', CSS, re.S):
        paletas[nombre] = {**base, **variables(bloque)}
    return paletas


def luminancia(color):
    def canal(i):
        c = int(color[i:i + 2], 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * canal(1) + 0.7152 * canal(3) + 0.0722 * canal(5)


def contraste(a, b):
    alto, bajo = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (alto + 0.05) / (bajo + 0.05)


def mezcla(a, b, parte):
    """color-mix(in srgb, a parte%, b)"""
    return "#" + "".join(f"{round(int(a[i:i+2], 16) * parte + int(b[i:i+2], 16) * (1 - parte)):02x}" for i in (1, 3, 5))


class Paletas(unittest.TestCase):
    def setUp(self):
        self.paletas = leer_paletas()

    def test_el_menu_y_los_estilos_tienen_las_mismas(self):
        self.assertEqual(sorted(lista_js("PALETAS")), sorted(self.paletas))

    def test_todas_tienen_nombre_en_los_dos_idiomas_y_muestra(self):
        textos = (WEB / "i18n.js").read_text(encoding="utf-8")
        for grupo, valores in (("paleta", lista_js("PALETAS")), ("mapa", lista_js("MAPAS"))):
            for v in valores:
                self.assertEqual(textos.count(f'"{grupo}.{v}"'), 2, f"{grupo}.{v}")
                self.assertIn(f".muestra-{v}", CSS)

    def test_contraste(self):
        """4.5:1 en cada texto sobre los fondos donde sale."""
        for nombre, p in self.paletas.items():
            pares = [(t, f) for t in ("texto", "texto-2", "texto-3", "marca-clara", "dorado", "rojo") for f in ("hoja", "tarjeta")]
            pares += [("texto", "flotante"), ("texto-2", "flotante"), ("texto", "hondo"), ("texto-3", "hondo"), ("verde", "hoja")]
            for texto, fondo in pares:
                with self.subTest(paleta=nombre, texto=texto, fondo=fondo):
                    self.assertGreaterEqual(contraste(p[texto], p[fondo]), 4.5)
            for fondo in ("marca", "marca-hover"):
                with self.subTest(paleta=nombre, texto="blanco", fondo=fondo):
                    self.assertGreaterEqual(contraste("#ffffff", p[fondo]), 4.5)
            # La persona elegida: su fila lleva un tinte del 24 % de la marca
            elegida = mezcla(p["marca"], p["tarjeta"], 0.24)
            for texto in ("texto", "texto-2"):
                with self.subTest(paleta=nombre, texto=texto, fondo="fila elegida"):
                    self.assertGreaterEqual(contraste(p[texto], elegida), 4.5)

    def test_contraste_de_las_iniciales(self):
        tonos = re.findall(r"\.tono-\d \{ background-color: (#\w{6})", CSS)
        self.assertEqual(len(tonos), 8)
        for tono in tonos:
            with self.subTest(tono=tono):
                self.assertGreaterEqual(contraste("#ffffff", tono), 4.5)


class ProbarMapas(unittest.TestCase):
    MAPAS = (WEB / "mapas.js").read_text(encoding="utf-8")

    def test_nombres_legibles(self):
        """Los nombres de calles y lugares se leen sobre el suelo y los parques, de día y de noche."""
        for cual in ("colores", "noche"):
            c = dict(re.findall(r'(\w+): "(#\w{6})"', re.search(rf"\n  {cual}: \{{(.*?)\n  \}}", self.MAPAS, re.S)[1]))
            for texto in ("texto", "textoSuave"):
                for fondo in ("suelo", "calle", "parque"):
                    with self.subTest(mapa=cual, texto=texto, fondo=fondo):
                        self.assertGreaterEqual(contraste(c[texto], c[fondo]), 4)

    def test_librerias_con_integrity(self):
        """Nada de otro servidor se ejecuta sin comprobar que es el archivo revisado."""
        for etiqueta in re.findall(r'<(?:script|link rel="stylesheet")[^>]*https://[^>]*>', (WEB / "index.html").read_text(encoding="utf-8")):
            with self.subTest(etiqueta=etiqueta[:80]):
                self.assertIn('integrity="sha384-', etiqueta)
        rutas = re.findall(r'\["([^"]+\.js)", "(sha384-[^"]+)"\]', self.MAPAS)
        self.assertEqual(len(rutas), 2)


if __name__ == "__main__":
    unittest.main()
