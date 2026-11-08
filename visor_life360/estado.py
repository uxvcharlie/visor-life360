"""Lo último que se supo de Life360. Lo comparten el sondeo y el servidor web."""

import threading
import time


class Estado:
    def __init__(self):
        self.lock = threading.Lock()
        self.circulos = []           # lo que se muestra en el mapa
        self.actualizado = None      # cuándo fue la última consulta buena
        self.error = None            # último error, para mostrarlo en la página
        self.proxima = 0.0           # cuándo toca la siguiente consulta
        self.ultima_vista = time.time()
        self.forzar = threading.Event()  # "Actualizar" en la página
        self.yo = None               # tu id de Life360

    def foto(self, extra=None):
        """Copia de lo que necesita la página, más lo que venga en `extra`."""
        with self.lock:
            datos = {
                "circulos": self.circulos,
                "actualizado": self.actualizado,
                "error": self.error,
                "proxima": self.proxima,
                "yo": self.yo,
            }
        datos.update(extra or {})
        return datos

    def circulo(self, cid):
        """El círculo con ese id, o None."""
        with self.lock:
            return next((c for c in self.circulos if c["id"] == cid), None)
