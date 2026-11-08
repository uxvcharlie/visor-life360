#!/bin/sh
# Abre el visor en Linux.
#   ./iniciar.sh            abre el mapa
#   ./iniciar.sh token      guarda tu token
#   ./iniciar.sh --demo     prueba con datos inventados
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "No encontré python3. Instálalo con el gestor de paquetes de tu distro (por ejemplo: sudo apt install python3)."
  exit 1
fi
exec python3 visor.py "$@"
