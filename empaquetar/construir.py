#!/usr/bin/env python3
"""Arma los paquetes para compartir el visor.

    python3 empaquetar/construir.py            los dos
    python3 empaquetar/construir.py windows    solo Windows
    python3 empaquetar/construir.py linux      solo Linux

Windows: un .zip con Python adentro (la versión "embeddable" oficial de python.org).
Quien lo baja no instala nada: descomprime y le da doble clic a "Abrir Visor Life360".

Linux: un .tar.gz con el programa y un instalador del acceso en el menú. Usa el python3
que traen casi todas las distribuciones.

Los paquetes quedan en dist/. Nunca se pisa uno que ya existe: si ya está, se avisa.
"""

import hashlib
import io
import sys
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from visor_life360 import __version__  # noqa: E402

CACHE = RAIZ / "empaquetar" / ".cache"
DIST = RAIZ / "dist"

# Python 3.12.10 embeddable (64 bits), el último 3.12 con binarios para Windows.
# Hash comprobado el 2026-11-26 contra la firma GPG de python.org
# (Steve Dower, 7ED1 0B65 31D7 C8E1 BC29 6021 FC62 4643 4870 34E5).
PY_URL = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"
PY_SHA256 = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"
PY_PTH = "python312._pth"

# Lo que va en los dos paquetes
SOBRAS = {".pyc", ".zip", ".tmp", ".log"}
PROGRAMA = ["visor.py", "visor_life360", "LICENSE", "TERCEROS.md", "README.md", "docs"]


def archivos_del_programa():
    """(ruta en el disco, ruta dentro del paquete), sin cachés de Python ni sobras."""
    for nombre in PROGRAMA:
        origen = RAIZ / nombre
        if origen.is_file():
            yield origen, nombre
            continue
        for f in sorted(origen.rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts and f.suffix not in SOBRAS:
                yield f, f.relative_to(RAIZ).as_posix()


def crlf(texto):
    """Los .bat y .txt de Windows con saltos de línea de Windows."""
    return texto.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")


def python_embebido():
    CACHE.mkdir(parents=True, exist_ok=True)
    zip_py = CACHE / PY_URL.rsplit("/", 1)[1]
    if not zip_py.exists():
        print(f"Bajando {PY_URL}")
        with urllib.request.urlopen(PY_URL, timeout=120) as r:
            zip_py.write_bytes(r.read())
    hash_real = hashlib.sha256(zip_py.read_bytes()).hexdigest()
    if hash_real != PY_SHA256:
        zip_py.unlink()
        sys.exit(f"[X] El Python bajado no coincide con el hash fijado ({hash_real}). No se usa.")
    return zip_py


LANZADOR = r"""@echo off
rem Abre el Visor Life360 (sin ventana negra). / Opens Visor Life360 (no console window).
start "" "%~dp0python\pythonw.exe" "%~dp0visor.py"
"""

DEMO = r"""@echo off
rem Prueba el visor con datos inventados, sin cuenta. / Try the viewer with made-up data, no account.
start "" "%~dp0python\pythonw.exe" "%~dp0visor.py" --demo
"""

ACCESO = r"""@echo off
rem Crea "Visor Life360" en el Escritorio y en el menu Inicio. / Adds "Visor Life360" to the Desktop and Start menu.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$c=(Get-Location).Path; $w=New-Object -ComObject WScript.Shell;" ^
  "foreach($d in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))){" ^
  "$s=$w.CreateShortcut((Join-Path $d 'Visor Life360.lnk')); $s.TargetPath=(Join-Path $c 'python\pythonw.exe');" ^
  "$s.Arguments='\"'+(Join-Path $c 'visor.py')+'\"'; $s.WorkingDirectory=$c; $s.IconLocation=(Join-Path $c 'icono.ico'); $s.Save()}"
if errorlevel 1 (
  echo No se pudo crear el acceso directo. / Could not create the shortcut.
) else (
  echo Listo: busca "Visor Life360" en el Escritorio o en el menu Inicio.
  echo Done: look for "Visor Life360" on your Desktop or in the Start menu.
)
pause
"""

LEEME_WINDOWS = """VISOR LIFE360 {version} para Windows (no oficial)
==================================================

1. Descomprime esta carpeta donde quieras (por ejemplo, en Documentos).
   No la abras desde dentro del .zip: tiene que estar descomprimida.
2. Doble clic en "Abrir Visor Life360.bat". Se abre el mapa en tu navegador.
3. La primera vez, el mapa te pide conectar tu cuenta de Life360 y te dice paso a paso cómo.
4. Opcional: "Crear acceso directo.bat" pone "Visor Life360" en el Escritorio y en el menú Inicio.

No hace falta instalar Python: viene adentro (carpeta "python").
Para probar sin cuenta: "Probar con datos inventados.bat".
Si Windows dice "Windows protegió tu PC": "Más información" > "Ejecutar de todas formas".
El visor se cierra solo a los 15 minutos de no usarlo. Si algo falla, el registro está en
%APPDATA%\\visor-life360\\visor.log

Proyecto no oficial, sin relación con Life360.


VISOR LIFE360 {version} for Windows (unofficial)
===============================================

1. Extract this folder anywhere (for example, Documents). Don't run it from inside the .zip.
2. Double-click "Abrir Visor Life360.bat". The map opens in your browser.
3. The first time, the map asks you to connect your Life360 account and shows you how, step by step.
4. Optional: "Crear acceso directo.bat" adds "Visor Life360" to your Desktop and Start menu.

You don't need to install Python: it comes inside (the "python" folder).
To try it without an account: "Probar con datos inventados.bat".
If Windows says "Windows protected your PC": "More info" > "Run anyway".
The viewer closes by itself after 15 minutes unused. If something fails, the log is at
%APPDATA%\\visor-life360\\visor.log

Unofficial project, not affiliated with Life360.
"""

LEEME_LINUX = """VISOR LIFE360 {version} para Linux (no oficial)
================================================

1. Descomprime la carpeta donde quieras.
2. Para tenerlo en el menú de aplicaciones: ./instalar/acceso-directo-linux.sh
   Después búscalo como "Visor Life360".
3. O ábrelo directo: ./iniciar.sh   (con datos inventados: ./iniciar.sh --demo)
4. La primera vez, el mapa te pide conectar tu cuenta de Life360 y te dice cómo.

Necesita python3 (ya viene en casi todas las distribuciones).

Proyecto no oficial, sin relación con Life360.


VISOR LIFE360 {version} for Linux (unofficial)
=============================================

1. Extract the folder anywhere.
2. To add it to your app menu: ./instalar/acceso-directo-linux.sh  then search for "Visor Life360".
3. Or open it directly: ./iniciar.sh   (with made-up data: ./iniciar.sh --demo)
4. The first time, the map asks you to connect your Life360 account and shows you how.

Needs python3 (already included in almost every distribution).

Unofficial project, not affiliated with Life360.
"""


def destino_libre(nombre):
    ruta = DIST / nombre
    if ruta.exists():
        print(f"[!] {ruta.relative_to(RAIZ)} ya existe: no se pisa. Bórralo o sube la versión.")
        return None
    DIST.mkdir(exist_ok=True)
    return ruta


def windows():
    carpeta = f"Visor-Life360-{__version__}-Windows"
    destino = destino_libre(f"{carpeta}.zip")
    if destino is None:
        return None
    zip_py = python_embebido()
    temporal = destino.with_suffix(".zip.tmp")
    with zipfile.ZipFile(temporal, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        with zipfile.ZipFile(zip_py) as py:
            for info in py.infolist():
                datos = py.read(info)
                if info.filename == PY_PTH:
                    # El Python embebido solo busca módulos donde dice este archivo: se le
                    # agrega la carpeta de arriba, que es donde está visor_life360
                    datos = datos.replace(b"\r\n", b"\n").rstrip(b"\n") + b"\n..\n"
                    datos = datos.replace(b"\n", b"\r\n")
                z.writestr(f"{carpeta}/python/{info.filename}", datos)
        for origen, dentro in archivos_del_programa():
            z.write(origen, f"{carpeta}/{dentro}")
        z.write(RAIZ / "empaquetar" / "icono.ico", f"{carpeta}/icono.ico")
        z.writestr(f"{carpeta}/Abrir Visor Life360.bat", crlf(LANZADOR))
        z.writestr(f"{carpeta}/Probar con datos inventados.bat", crlf(DEMO))
        z.writestr(f"{carpeta}/Crear acceso directo.bat", crlf(ACCESO))
        z.writestr(f"{carpeta}/LEEME - README.txt", crlf(LEEME_WINDOWS.format(version=__version__)))
    temporal.rename(destino)
    return destino


def linux():
    carpeta = f"Visor-Life360-{__version__}-Linux"
    destino = destino_libre(f"{carpeta}.tar.gz")
    if destino is None:
        return None
    temporal = destino.with_suffix(".gz.tmp")

    def agregar(tar, nombre, datos, ejecutable=False):
        info = tarfile.TarInfo(f"{carpeta}/{nombre}")
        info.size = len(datos)
        info.mode = 0o755 if ejecutable else 0o644
        info.mtime = int(time.time())
        tar.addfile(info, io.BytesIO(datos))

    with tarfile.open(temporal, "w:gz") as tar:
        for origen, dentro in archivos_del_programa():
            agregar(tar, dentro, origen.read_bytes(), ejecutable=dentro == "visor.py")
        agregar(tar, "iniciar.sh", (RAIZ / "iniciar.sh").read_bytes(), ejecutable=True)
        agregar(tar, "instalar/acceso-directo-linux.sh",
                (RAIZ / "instalar" / "acceso-directo-linux.sh").read_bytes(), ejecutable=True)
        agregar(tar, "LEEME - README.txt", LEEME_LINUX.format(version=__version__).encode("utf-8"))
    temporal.rename(destino)
    return destino


def main(argv):
    pedidos = argv or ["windows", "linux"]
    hechos = []
    for nombre in pedidos:
        if nombre not in ("windows", "linux"):
            sys.exit(f"Uso: {sys.argv[0]} [windows] [linux]")
        hechos.append({"windows": windows, "linux": linux}[nombre]())
    for ruta in filter(None, hechos):
        print(f"[OK] {ruta.relative_to(RAIZ)} ({ruta.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
