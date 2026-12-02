"""Pregunta a Life360 cada cierto tiempo, solo mientras alguien mira el mapa.

Cada vuelta va en dos fases, con las peticiones en paralelo:
1. Ubicaciones de todos los círculos a la vez: el mapa se pinta apenas llegan.
2. Chat, lugares, datos del círculo y alertas (cada 2 minutos), también a la vez.
"""

import json
import time
from contextlib import nullcontext
from concurrent.futures import ThreadPoolExecutor

from . import resumen, rutas
from .api import ErrorLife360
from .espera import espera_tras_error

REFRESCO = 30        # segundos entre consultas de ubicaciones
EXTRAS_CADA = 120    # chat, lugares y alertas: cada 2 minutos
SIN_VISTA = 120      # si nadie mira el mapa, deja de consultar
APAGAR_TRAS = 900    # y a los 15 minutos sin nadie, se cierra solo
HILOS = 5            # peticiones a la vez (Life360 aguanta pocas; más no acelera)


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


def pasos_extras(cliente, cid, yo=None):
    """Lo que se pide como extra de un círculo: (clave, función) por cada cosa."""
    return (
        ("mensajes", lambda: resumen.mensajes(cliente.mensajes(cid), yo=yo)),
        ("info", lambda: resumen.info_circulo(cliente.circulo(cid))),
        ("lugares", lambda: [resumen.lugar(p) for p in cliente.lugares(cid)]),
        ("bateria_baja", lambda: resumen.con_bateria_baja(cliente.alertas(cid))),
    )


def juntar_extras(trabajos):
    """Recoge los extras ya pedidos: {cid: {clave: valor}}.

    Si uno falla (por ejemplo, un 404), se devuelve lo que sí se pudo. Los
    errores de token o de conexión sí se pasan hacia arriba.
    """
    salida = {}
    for cid, clave, futuro in trabajos:
        try:
            salida.setdefault(cid, {})[clave] = futuro.result()
        except ErrorLife360 as e:
            if e.status in (-1, 0, 401):
                raise
            print(f"[extras] {clave}: {e}", flush=True)
    return salida


def consultar(cliente, estado, con_extras, pool=None, al_tener_ubicaciones=None):
    """Una vuelta completa: miembros de todos los círculos (y extras si toca).

    `al_tener_ubicaciones(circulos)` se llama apenas llegan las ubicaciones,
    antes de pedir los extras, para que el mapa no espere por el chat.
    """
    circulos = cargar_circulos(cliente)
    # Sin pool propio, se usa uno de un solo uso (las pruebas)
    with ThreadPoolExecutor(HILOS) if pool is None else nullcontext(pool) as ejecutor:
        # Fase 1: tu id (si falta) y los miembros de cada círculo, todo a la vez
        pedir_yo = ejecutor.submit(cliente.yo) if estado.yo is None else None
        miembros = [ejecutor.submit(cliente.miembros, c["id"]) for c in circulos]
        if pedir_yo is not None:
            estado.yo = pedir_yo.result().get("id")
        anteriores = {c["id"]: c for c in estado.circulos}
        salida = []
        for c, futuro in zip(circulos, miembros):
            previo = anteriores.get(c["id"], {})
            salida.append({
                "id": c["id"],
                "nombre": c["nombre"],
                "miembros": [resumen.miembro(m) for m in futuro.result()],
                "mensajes": previo.get("mensajes", []),
                "info": previo.get("info", {}),
                "lugares": previo.get("lugares", []),
                "bateria_baja": previo.get("bateria_baja", []),
            })
        if not con_extras:
            return salida
        if al_tener_ubicaciones:
            al_tener_ubicaciones([dict(c) for c in salida])
        # Fase 2: los extras de todos los círculos, todo a la vez
        trabajos = [(c["id"], clave, ejecutor.submit(paso))
                    for c in salida for clave, paso in pasos_extras(cliente, c["id"], estado.yo)]
        nuevos = juntar_extras(trabajos)
    for c in salida:
        c.update(nuevos.get(c["id"], {}))
    return salida


def anotar_error(estado, mensaje, espera, clave=None, datos=None):
    print(f"[error] {mensaje} (reintento en {espera:.0f} s)", flush=True)
    estado.publicar(error=mensaje, error_clave=clave, error_datos=datos, proxima=time.time() + espera)


def una_vuelta(cliente, estado, intento, ultimos_extras, pool=None):
    """Consulta una vez. Devuelve (errores seguidos, cuándo se pidieron extras)."""
    forzado = estado.forzar.is_set()
    estado.forzar.clear()
    con_extras = forzado or time.time() - ultimos_extras >= EXTRAS_CADA

    def publicar(circulos):
        estado.publicar(circulos=circulos, actualizado=time.time(), error=None, error_clave=None,
                        error_datos=None, guardado=False, proxima=time.time() + REFRESCO)

    try:
        circulos = consultar(cliente, estado, con_extras, pool, publicar)
    except ErrorLife360 as e:
        intento += 1
        mensaje = str(e)
        if e.status == 401:
            mensaje = "El token venció o no es válido. Vuelve a ponerlo desde el mapa (Cuenta de Life360)."
        anotar_error(estado, mensaje, espera_tras_error(e.status, intento, e.retry_after),
                     e.clave, {"status": e.status})
        return intento, ultimos_extras
    except Exception as e:  # que un error raro no congele el mapa
        intento += 1
        detalle = f"{type(e).__name__}: {e}"
        anotar_error(estado, f"Error inesperado: {detalle}", 60, "inesperado", {"detalle": detalle})
        return intento, ultimos_extras
    publicar(circulos)
    if con_extras:
        try:
            estado.guardar()  # cada 2 minutos basta para abrir rápido la próxima vez
        except OSError as e:
            print(f"[aviso] no se pudo guardar la última foto: {e}", flush=True)
    return 0, (time.time() if con_extras else ultimos_extras)


def bucle(cliente, estado, apagar):
    """Corre en un hilo aparte mientras el servidor esté encendido.

    El pool de hilos dura lo mismo que el bucle: así cada hilo conserva su
    conexión abierta con Life360 entre una vuelta y otra.
    """
    intento, ultimos_extras = 0, 0.0
    with ThreadPoolExecutor(HILOS, thread_name_prefix="life360") as pool:
        while True:
            ahora = time.time()
            if ahora - estado.ultima_vista > APAGAR_TRAS:
                print("Nadie mira el mapa hace 15 minutos: me cierro.", flush=True)
                apagar()
                return
            mirando = ahora - estado.ultima_vista < SIN_VISTA
            if mirando and (ahora >= estado.proxima or estado.forzar.is_set()):
                intento, ultimos_extras = una_vuelta(cliente, estado, intento, ultimos_extras, pool)
            estado.forzar.wait(1)
