# 🔐 Seguridad y privacidad

El visor maneja algo delicado: la ubicación de personas reales. Estas son las decisiones que se
tomaron para cuidarla.

## Tu token

- Se guarda solo en tu compu:
  - Windows: `%APPDATA%\visor-life360\token`
  - Linux: `~/.config/visor-life360/token` (permisos `600`; la carpeta, `700`)
- Se escribe primero en un archivo temporal y después se reemplaza: si algo falla a la mitad, no se
  pierde el anterior.
- Antes de guardarlo se revisa que tenga forma de token. Si pegas otra cosa (por ejemplo, una imagen
  que tenías copiada), no se guarda y el anterior sigue igual.
- Se pide con `getpass`: no se ve en pantalla mientras lo pegas y nunca se imprime.
- **Nunca llega al navegador.** La página no lo conoce.
- Para borrarlo: `python visor.py olvidar`.

