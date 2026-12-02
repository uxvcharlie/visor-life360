#!/bin/sh
# Crea el acceso "Visor Life360" en el menú de aplicaciones (Linux).
set -e
carpeta=$(cd "$(dirname "$0")/.." && pwd)
destino="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$destino"
cat > "$destino/visor-life360.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=Visor Life360
Comment=Tu círculo de Life360 en un mapa (no oficial)
Comment[en]=Your Life360 circle on a map (unofficial)
Exec="$carpeta/iniciar.sh"
Icon=$carpeta/visor_life360/web/icono.svg
Terminal=false
Categories=Utility;
Keywords=life360;mapa;ubicacion;familia;
FIN
chmod +x "$carpeta/iniciar.sh"
echo "Listo: busca \"Visor Life360\" en tu menú de aplicaciones."
