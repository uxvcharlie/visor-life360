"""Pregunta a Life360 cada cierto tiempo, solo mientras alguien mira el mapa.

Cada vuelta va en dos fases, con las peticiones en paralelo:
1. Ubicaciones de todos los círculos a la vez: el mapa se pinta apenas llegan.
2. Chat, lugares y datos del círculo (cada 2 minutos), también a la vez.
"""

import json
import os
import time
from contextlib import nullcontext
from concurrent.futures import ThreadPoolExecutor

from . import resumen, rutas
from .api import ErrorLife360
from .espera import espera_tras_error

REFRESCO = 30        # segundos entre consultas de ubicaciones
EXTRAS_CADA = 120    # chat, lugares y datos del círculo: cada 2 minutos
SIN_VISTA = 120      # si nadie mira el mapa, deja de consultar
APAGAR_TRAS = 900    # y a los 15 minutos sin nadie, se cierra solo
HILOS = 5            # peticiones a la vez (Life360 aguanta pocas; más no acelera)
CIRCULOS_CADA = 1800  # la lista de círculos se vuelve a pedir cada 30 min (y con "Actualizar")


def leer_circulos_guardados(archivo):
    try:
        return json.loads(archivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def cargar_circulos(cliente, refrescar=False):
    """La lista de círculos casi no cambia y Life360 limita mucho esa consulta
    (/v4/circles), así que se guarda en disco y se vuelve a pedir cada
    CIRCULOS_CADA o con "Actualizar" (`refrescar`). Así aparecen los círculos
    a los que entres después. Si Life360 la limita o no hay conexión, se sigue
    con la guardada; si la limitó, no se reintenta hasta la próxima vez que toque."""
    archivo = rutas.archivo_circulos()
    guardados = leer_circulos_guardados(archivo) if archivo.exists() else None
    if guardados is not None and not refrescar and time.time() - archivo.stat().st_mtime < CIRCULOS_CADA:
        return guardados
    try:
        nuevos = cliente.circulos()
    except ErrorLife360 as e:
        if guardados is None or e.status in (0, 401):  # sin lista o con el token malo: hay que avisar
            raise
        print(f"[circulos] sigo con la lista guardada: {e}", flush=True)
        if e.status != -1:  # sin conexión no hay límite que cuidar: se pide apenas vuelva
            # Si Life360 pide esperar más que CIRCULOS_CADA, la fecha queda en el futuro
            fecha = time.time() + max(0, (e.retry_after or 0) - CIRCULOS_CADA)
            os.utime(archivo, (fecha, fecha))
        return guardados
    circulos = [{"id": c["id"], "nombre": c.get("name") or "Círculo"} for c in nuevos]
    rutas.crear_carpeta()
    archivo.write_text(json.dumps(circulos, ensure_ascii=False, indent=2), encoding="utf-8")
    return circulos


def pasos_extras(cliente, cid, yo=None):
    """Lo que se pide como extra de un círculo: (clave, función) por cada cosa."""
    return (
        ("mensajes", lambda: resumen.mensajes(cliente.mensajes(cid), yo=yo)),
        ("info", lambda: resumen.info_circulo(cliente.circulo(cid))),
        ("lugares", lambda: [resumen.lugar(p) for p in cliente.lugares(cid)]),
    )


def juntar_miembros(circulos, futuros, anteriores):
    """(miembros, ¿son de antes?) de cada círculo. Si uno solo falla (por ejemplo, un 404 porque te sacaron),
    se queda con lo último que se supo de él y los demás siguen. Los errores que son de todos
    (token, conexión, límites) o que falle hasta el último sí se pasan hacia arriba."""
    salida, fallo, buenos = [], None, 0
    for c, futuro in zip(circulos, futuros):
        try:
            salida.append(([resumen.miembro(m) for m in futuro.result()], False))
            buenos += 1
        except ErrorLife360 as e:
            if e.status in (-1, 0, 401, 403, 429):
                raise
            print(f"[miembros] un círculo falló: {e}", flush=True)
            fallo = e
            salida.append((anteriores.get(c["id"], {}).get("miembros", []), True))
    if fallo and not buenos:
        raise fallo
    return salida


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


def consultar(cliente, estado, con_extras, pool=None, al_tener_ubicaciones=None, refrescar_circulos=False):
    """Una vuelta completa: miembros de todos los círculos (y extras si toca).

    `al_tener_ubicaciones(circulos)` se llama apenas llegan las ubicaciones,
    antes de pedir los extras, para que el mapa no espere por el chat.
    """
    sesion = estado.sesion
    circulos = cargar_circulos(cliente, refrescar_circulos)
    # Sin pool propio, se usa uno de un solo uso (las pruebas)
    with ThreadPoolExecutor(HILOS) if pool is None else nullcontext(pool) as ejecutor:
        # Fase 1: tu id (si falta) y los miembros de cada círculo, todo a la vez
        pedir_yo = ejecutor.submit(cliente.yo) if estado.yo is None else None
        miembros = [ejecutor.submit(cliente.miembros, c["id"]) for c in circulos]
        if pedir_yo is not None:
            estado.publicar(de_sesion=sesion, yo=pedir_yo.result().get("id"))
        anteriores = {c["id"]: c for c in estado.circulos}
        salida = []
        for c, (gente, de_antes) in zip(circulos, juntar_miembros(circulos, miembros, anteriores)):
            previo = anteriores.get(c["id"], {})
            salida.append({
                "id": c["id"],
                "nombre": c["nombre"],
                "miembros": gente,
                "de_antes": de_antes,  # no se sabe quién está ahora: envio.py no deja escribir
                "mensajes": previo.get("mensajes", []),
                "info": previo.get("info", {}),
                "lugares": previo.get("lugares", []),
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


def anotar_error(estado, mensaje, espera, clave=None, datos=None, sesion=None):
    print(f"[error] {mensaje} (reintento en {espera:.0f} s)", flush=True)
    estado.publicar(de_sesion=sesion, error=mensaje, error_clave=clave, error_datos=datos, proxima=time.time() + espera)


def una_vuelta(cliente, estado, intento, ultimos_extras, pool=None):
    """Consulta una vez. Devuelve (errores seguidos, cuándo se pidieron extras)."""
    sesion = estado.sesion
    forzado = estado.forzar.is_set()
    estado.forzar.clear()
    # Solo "Actualizar" vuelve a pedir la lista de círculos; mandar un mensaje trae el chat y ya
    refrescar_circulos, estado.pedir_circulos = estado.pedir_circulos, False
    con_extras = forzado or time.time() - ultimos_extras >= EXTRAS_CADA

    def publicar(circulos):
        estado.publicar(de_sesion=sesion, circulos=circulos, actualizado=time.time(), error=None, error_clave=None,
                        error_datos=None, guardado=False, proxima=time.time() + REFRESCO)

    try:
        circulos = consultar(cliente, estado, con_extras, pool, publicar, refrescar_circulos)
    except ErrorLife360 as e:
        intento += 1
        mensaje = str(e)
        if e.status == 401:
            mensaje = "El token venció o no es válido. Vuelve a ponerlo desde el mapa (Cuenta de Life360)."
        anotar_error(estado, mensaje, espera_tras_error(e.status, intento, e.retry_after),
                     e.clave, {"status": e.status}, sesion)
        return intento, ultimos_extras
    except Exception as e:  # que un error raro no congele el mapa
        intento += 1
        detalle = f"{type(e).__name__}: {e}"
        anotar_error(estado, f"Error inesperado: {detalle}", 60, "inesperado", {"detalle": detalle}, sesion)
        return intento, ultimos_extras
    finally:
        if estado.sesion != sesion:  # la cuenta cambió a media vuelta: la lista es de la anterior
            rutas.borrar(rutas.archivo_circulos())
            estado.forzar.set()  # y esta vuelta pudo gastar el aviso de la cuenta nueva
    publicar(circulos)
    if con_extras:
        try:
            estado.guardar(de_sesion=sesion)  # cada 2 minutos basta para abrir rápido la próxima vez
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
