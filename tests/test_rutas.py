import os
import sys
import unittest
from pathlib import Path
from unittest import mock

from visor_life360 import rutas


class PruebasRutas(unittest.TestCase):
    def test_variable_propia(self):
        """VISOR_LIFE360_CONFIG cambia la carpeta (la usan el demo y las pruebas)."""
        with mock.patch.dict(os.environ, {"VISOR_LIFE360_CONFIG": "/tmp/otra"}):
            self.assertEqual(rutas.carpeta_config(), Path("/tmp/otra"))

    def test_linux_usa_xdg(self):
        """En Linux se respeta XDG_CONFIG_HOME."""
        entorno = {"XDG_CONFIG_HOME": "/tmp/xdg"}
        with mock.patch.dict(os.environ, entorno), mock.patch.object(sys, "platform", "linux"):
            os.environ.pop("VISOR_LIFE360_CONFIG", None)
            self.assertEqual(rutas.carpeta_config(), Path("/tmp/xdg/visor-life360"))

    def test_windows_usa_appdata(self):
        """En Windows va dentro de %APPDATA%."""
        entorno = {"APPDATA": "C:/Usuarios/ejemplo/AppData/Roaming"}
        with mock.patch.dict(os.environ, entorno), mock.patch.object(sys, "platform", "win32"):
            os.environ.pop("VISOR_LIFE360_CONFIG", None)
            self.assertEqual(rutas.carpeta_config().name, "visor-life360")
            self.assertIn("Roaming", str(rutas.carpeta_config()))

    def test_archivos_dentro_de_la_carpeta(self):
        """El token y los datos guardados viven en la misma carpeta."""
        with mock.patch.dict(os.environ, {"VISOR_LIFE360_CONFIG": "/tmp/otra"}):
            for archivo in (rutas.archivo_token(), rutas.archivo_circulos(), rutas.archivo_privados()):
                self.assertEqual(archivo.parent, Path("/tmp/otra"))


if __name__ == "__main__":
    unittest.main()
