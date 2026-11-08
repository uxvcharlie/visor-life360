"""Ayudas para las pruebas: carpeta de configuración temporal y Life360 falsa."""

import os
import shutil
import socket
import tempfile
import unittest

from visor_life360.api import Cliente
from visor_life360.demo import TOKEN, LifeFalsa
