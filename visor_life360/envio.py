"""Mandar mensajes y Quick Notes, con las comprobaciones de seguridad."""

import json
import time

from . import rutas
from .api import ErrorLife360

LARGO_MAX = 200
