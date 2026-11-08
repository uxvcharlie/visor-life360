"""Pregunta a Life360 cada cierto tiempo, solo mientras alguien mira el mapa."""

import json
import time

from . import resumen, rutas
from .api import ErrorLife360
from .espera import espera_tras_error

REFRESCO = 30        # segundos entre consultas de ubicaciones
EXTRAS_CADA = 120    # chat, lugares y alertas: cada 2 minutos
SIN_VISTA = 120      # si nadie mira el mapa, deja de consultar
APAGAR_TRAS = 900    # y a los 15 minutos sin nadie, se cierra solo


def cargar_circulos(cliente):
    """La lista de círculos casi no cambia y Life360 limita mucho esa consulta,
    así que se guarda en disco. `python visor.py circulos` la vuelve a pedir."""
    archivo = rutas.archivo_circulos()
    if archivo.exists():
        try:
            return json.loads(archivo.read_text(encoding="utf-8"))
        except ValueError:
            pass
    circulos = [{"id": c["id"], "nombre": c.get("name") or "Círculo"} for c in cliente.circulos()]
    rutas.crear_carpeta()
    archivo.write_text(json.dumps(circulos, ensure_ascii=False, indent=2), encoding="utf-8")
    return circulos


def extras(cliente, cid):
    """Chat, datos del círculo, lugares guardados y alertas de batería baja.

    Si uno falla (por ejemplo, un 404), se devuelve lo que sí se pudo. Los
    errores de token o de conexión sí se pasan hacia arriba.
    """
    pasos = (
        ("mensajes", lambda: resumen.mensajes(cliente.mensajes(cid))),
        ("info", lambda: resumen.info_circulo(cliente.circulo(cid))),
        ("lugares", lambda: [resumen.lugar(p) for p in cliente.lugares(cid)]),
        ("bateria_baja", lambda: resumen.con_bateria_baja(cliente.alertas(cid))),
    )
    salida = {}
    for clave, paso in pasos:
        try:
            salida[clave] = paso()
        except ErrorLife360 as e:
            if e.status in (-1, 0, 401):
                raise
            print(f"[extras] {clave}: {e}", flush=True)
    return salida


def consultar(cliente, estado, con_extras):
    """Una vuelta completa: miembros de todos los círculos (y extras si toca)."""
    circulos = cargar_circulos(cliente)
    if estado.yo is None:
        estado.yo = cliente.yo().get("id")
    anteriores = {c["id"]: c for c in estado.circulos}
    salida = []
    for c in circulos:
        previo = anteriores.get(c["id"], {})
        nuevo = {
            "id": c["id"],
            "nombre": c["nombre"],
            "miembros": [resumen.miembro(m) for m in cliente.miembros(c["id"])],
            "mensajes": previo.get("mensajes", []),
            "info": previo.get("info", {}),
            "lugares": previo.get("lugares", []),
            "bateria_baja": previo.get("bateria_baja", []),
        }
        if con_extras:
            nuevo.update(extras(cliente, c["id"]))
        salida.append(nuevo)
    return salida


def anotar_error(estado, mensaje, espera):
    print(f"[error] {mensaje} (reintento en {espera:.0f} s)", flush=True)
    with estado.lock:
        estado.error = mensaje
        estado.proxima = time.time() + espera
