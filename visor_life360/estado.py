"""Lo último que se supo de Life360. Lo comparten el sondeo y el servidor web."""

import json
import os
import sys
import threading
import time

from . import rutas

ESPERA_MAX = 25  # la página espera cambios hasta 25 s por pedido (long polling)
EDAD_MAX = 24 * 3600  # la foto guardada se muestra al abrir si tiene hasta un día
FUTURO_MAX = 300      # y se aceptan 5 min "en el futuro" (relojes un poco desfasados)


class Estado:
    def __init__(self):
        self.lock = threading.Lock()
        self.cambio = threading.Condition(self.lock)  # avisa a las páginas que esperan
        # Arranca en la hora en ms: así no se repite aunque el visor se reinicie
        self.rev = int(time.time() * 1000)
        self.circulos = []           # lo que se muestra en el mapa
        self.actualizado = None      # cuándo fue la última consulta buena
        self.error = None            # último error, para mostrarlo en la página
        self.error_clave = None      # y su clave, para traducirlo (err.* en i18n.js)
        self.error_datos = None
        self.proxima = 0.0           # cuándo toca la siguiente consulta
        self.ultima_vista = time.time()
        self.forzar = threading.Event()  # "Actualizar" en la página
        self.pedir_circulos = False  # y que de paso vuelva a pedir la lista de círculos
        self.yo = None               # tu id de Life360
        # Sube al olvidar o cambiar de cuenta. Lo que se pidió con la sesión anterior y llega
        # tarde se descarta: si no, reaparecerían las ubicaciones que se acaban de borrar.
        self.sesion = 0
        self.disco = threading.Lock()  # guardar la foto y borrarla no pueden pasar a la vez
        self.guardado = False        # True = lo que se ve es la foto de disco, aún sin refrescar

    def foto(self, extra=None):
        """Copia de lo que necesita la página, más lo que venga en `extra`."""
        with self.lock:
            datos = {
                "circulos": self.circulos,
                "actualizado": self.actualizado,
                "error": self.error,
                "error_clave": self.error_clave,
                "error_datos": self.error_datos,
                "proxima": self.proxima,
                "yo": self.yo,
                "rev": self.rev,
                "guardado": self.guardado,
            }
        datos.update(extra or {})
        return datos

    def publicar(self, de_sesion=None, **campos):
        """Cambia campos y despierta a las páginas que esperan un cambio.

        Con `de_sesion`, no hace nada si esa sesión ya terminó.
        """
        with self.cambio:
            if de_sesion is not None and de_sesion != self.sesion:
                return
            for clave, valor in campos.items():
                setattr(self, clave, valor)
            self.rev += 1
            self.cambio.notify_all()

    def nueva_sesion(self, **campos):
        """Se olvidó o cambió la cuenta: suelta lo de la anterior y borra lo guardado en disco."""
        with self.disco:
            with self.cambio:
                self.sesion += 1
            rutas.borrar(rutas.archivo_circulos(), rutas.archivo_ultimo())
        self.publicar(**{"circulos": [], "actualizado": None, "guardado": False, "yo": None, **campos})

    def esperar_cambio(self, rev, tope=ESPERA_MAX):
        """Bloquea hasta que haya algo más nuevo que `rev` (o pase `tope`)."""
        with self.cambio:
            self.cambio.wait_for(lambda: self.rev != rev, tope)

    def circulo(self, cid):
        """El círculo con ese id, o None."""
        with self.lock:
            return next((c for c in self.circulos if c["id"] == cid), None)

    # --- Foto en disco: al abrir, se ve lo último al instante -------------

    def guardar(self, de_sesion=None):
        """Escribe la última foto buena (solo tú puedes leerla, como el token)."""
        with self.disco:
            if de_sesion is None or de_sesion == self.sesion:
                self._escribir_foto()

    def _escribir_foto(self):
        with self.lock:
            foto = {"circulos": self.circulos, "actualizado": self.actualizado, "yo": self.yo}
        rutas.crear_carpeta()
        destino = rutas.archivo_ultimo()
        temporal = destino.with_suffix(".tmp")
        mascara = os.umask(0o077) if sys.platform != "win32" else None
        try:
            temporal.write_text(json.dumps(foto, ensure_ascii=False), encoding="utf-8")
        finally:
            if mascara is not None:
                os.umask(mascara)
        os.replace(temporal, destino)

    def cargar(self, ahora=None):
        """Carga la foto guardada si sirve. Devuelve True si la cargó."""
        try:
            foto = json.loads(rutas.archivo_ultimo().read_text(encoding="utf-8"))
            circulos, actualizado = foto["circulos"], float(foto["actualizado"])
        except (OSError, ValueError, KeyError, TypeError):
            return False
        if not isinstance(circulos, list) or not foto_sirve(actualizado, ahora or time.time()):
            return False
        self.publicar(circulos=circulos, actualizado=actualizado, yo=foto.get("yo"), guardado=True)
        return True


def foto_sirve(actualizado, ahora):
    """¿Se muestra al abrir la foto guardada en `actualizado` (segundos epoch)?

    Mientras llega lo nuevo de Life360 (~1 s), el mapa enseña esta foto.
    Cada persona trae su "hace X min", así que se nota que es vieja.
    """
    edad = ahora - actualizado
    # Más vieja que un día ya no ayuda: mejor esqueletos que gente donde estuvo ayer.
    # Con fecha en el futuro, el reloj de la PC cambió y no se sabe qué tan vieja es.
    return -FUTURO_MAX <= edad <= EDAD_MAX
