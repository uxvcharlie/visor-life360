"""Los comandos del visor.

    python visor.py              abre el mapa
    python visor.py token        guarda tu token (lo pegas y no se ve)
    python visor.py circulos     vuelve a pedir la lista de círculos
    python visor.py olvidar      borra tu token de esta compu
    python visor.py parar        cierra el visor que esté abierto
    python visor.py --demo       prueba el visor con datos inventados
"""

import argparse
import getpass
import json
import os
import sys
import tempfile
import urllib.request
import webbrowser

from . import __version__, credencial, rutas
from .api import Cliente

PUERTO = 8360
PUERTO_DEMO = 8361


def url(puerto):
    return f"http://127.0.0.1:{puerto}"


def llamar(puerto, ruta, metodo="GET", cuerpo=None):
    """Habla con un visor que ya esté abierto. Devuelve None si no hay ninguno."""
    datos = json.dumps(cuerpo or {}).encode("utf-8") if metodo == "POST" else None
    cabeceras = {"content-type": "application/json", "x-visor-life360": "1"}
    req = urllib.request.Request(url(puerto) + ruta, data=datos, method=metodo, headers=cabeceras)
    try:
        with urllib.request.urlopen(req, timeout=3) as respuesta:
            return json.loads(respuesta.read() or b"{}")
    except (OSError, ValueError):
        return None


def cmd_token(args):
    print("Pega el token (el valor de LIFE360_AUTH_TOKEN) y presiona Enter.")
    print("Mientras pegas no se ve nada: es normal, es para que nadie lo lea en tu pantalla.")
    texto = getpass.getpass("Token: ")
    try:
        largo = credencial.guardar(texto)
    except credencial.TokenInvalido as e:
        print(f"\n[X] {e}\n    El token anterior no se tocó.")
        return 1
    print(f"[OK] Token guardado ({largo} caracteres) en {rutas.archivo_token()}")
    # Puede ser de otra cuenta: lo guardado de la anterior ya no sirve
    rutas.borrar(rutas.archivo_circulos(), rutas.archivo_ultimo())
    if llamar(args.puerto, "/api/recargar", "POST", {"cuenta": True}) is not None:
        print("     El visor abierto ya lo está usando.")
    return 0


def cmd_circulos(args):
    rutas.borrar(rutas.archivo_circulos())
    print("[OK] La lista de círculos se va a pedir otra vez.")
    llamar(args.puerto, "/api/recargar", "POST")
    return 0


def cmd_olvidar(args):
    if credencial.borrar():
        print(f"[OK] Token borrado de {rutas.archivo_token()}")
    else:
        print("No había token guardado.")
    llamar(args.puerto, "/api/olvidar", "POST")  # si hay un visor abierto, que lo suelte también
    return 0


def cmd_parar(args):
    if llamar(args.puerto, "/api/apagar", "POST") is None:
        print("No hay ningún visor abierto en ese puerto.")
        return 1
    print("[OK] Visor cerrado.")
    return 0


def preparar_demo():
    """Arranca la Life360 falsa y usa una carpeta temporal (no toca tu token)."""
    from .demo import TOKEN, LifeFalsa

    os.environ["VISOR_LIFE360_CONFIG"] = tempfile.mkdtemp(prefix="visor-life360-demo-")
    base = LifeFalsa().iniciar()
    return Cliente(base=base, leer_token=lambda: TOKEN)


def cmd_abrir(args):
    abierto = llamar(args.puerto, "/api/estado")
    if isinstance(abierto, dict) and "version" in abierto:
        print(f"El visor ya estaba abierto: {url(args.puerto)}")
        if not args.no_abrir:
            webbrowser.open(url(args.puerto))
        return 0
    if abierto is not None:
        # Algo responde en ese puerto, pero no es este visor (por ejemplo, otro programa)
        print(f"[X] El puerto {args.puerto} lo está usando otro programa. Prueba con: --puerto 8370")
        return 1
    if args.demo:
        cliente, extra = preparar_demo(), {"demo": True}
        print("Modo demo: datos inventados, no se usa tu cuenta.")
    else:
        cliente, extra = Cliente(), None
        if not rutas.archivo_token().exists():
            print("Todavía no hay token: el mapa te dice paso a paso cómo conectar tu cuenta.")

    def al_iniciar(_servidor):
        print(f"Visor abierto en {url(args.puerto)}")
        print("Para cerrarlo: Ctrl+C aquí, o cierra esta ventana. Se cierra solo a los 15 min sin uso.")
        if not args.no_abrir:
            webbrowser.open(url(args.puerto))

    from .servidor import servir

    try:
        servir(cliente, args.puerto, al_iniciar, extra)
    except OSError as e:
        print(f"[X] No se pudo usar el puerto {args.puerto} ({e}). Prueba con: --puerto 8370")
        return 1
    except KeyboardInterrupt:
        print("\nVisor cerrado.")
    return 0


def crear_parser():
    p = argparse.ArgumentParser(
        prog="visor.py",
        description="Visor no oficial de Life360: tu círculo en un mapa en la compu.",
    )
    p.add_argument("accion", nargs="?", default="abrir",
                   choices=["abrir", "token", "circulos", "olvidar", "parar"],
                   help="qué hacer (por defecto: abrir)")
    p.add_argument("--demo", action="store_true", help="usar datos inventados, sin cuenta")
    p.add_argument("--puerto", type=int, help=f"puerto local (por defecto {PUERTO}, demo {PUERTO_DEMO})")
    p.add_argument("--no-abrir", action="store_true", help="no abrir el navegador")
    p.add_argument("--version", action="version", version=f"visor-life360 {__version__}")
    return p


ACCIONES = {
    "abrir": cmd_abrir,
    "token": cmd_token,
    "circulos": cmd_circulos,
    "olvidar": cmd_olvidar,
    "parar": cmd_parar,
}


def sin_consola():
    """En Windows, el paquete abre el visor con pythonw.exe (sin ventana negra): ahí no hay
    stdout y lo que se imprime se perdería. Se manda a un log en la carpeta de configuración."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    rutas.crear_carpeta()
    log = open(rutas.carpeta_config() / "visor.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
    sys.stdout = sys.stdout or log
    sys.stderr = sys.stderr or log


def main(argv=None):
    sin_consola()
    # En la consola de Windows algunos caracteres no se pueden mostrar
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")
    args = crear_parser().parse_args(argv)
    if args.puerto is None:
        args.puerto = PUERTO_DEMO if args.demo else PUERTO
    return ACCIONES[args.accion](args)
