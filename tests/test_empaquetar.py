"""Lo que va dentro de los paquetes."""

import importlib.util
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("construir", RAIZ / "empaquetar" / "construir.py")
construir = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(construir)


class Contenido(unittest.TestCase):
    def setUp(self):
        self.dentro = [d for _, d in construir.archivos_del_programa()]

    def test_lleva_la_pagina_completa(self):
        for nombre in ("index.html", "app.js", "apariencia.js", "mapas.js", "i18n.js", "estilos.css", "fuentes/fraunces.woff2"):
            self.assertIn(f"visor_life360/web/{nombre}", self.dentro)

    def test_no_lleva_sobras(self):
        """Ni comprimidos, ni cachés, ni datos de una cuenta que hayan quedado en la carpeta."""
        for d in self.dentro:
            self.assertFalse(d.endswith((".zip", ".pyc", ".tmp", ".log")), d)
            self.assertNotIn(Path(d).name, ("token", "circulos.json", "ultimo.json"))


if __name__ == "__main__":
    unittest.main()
