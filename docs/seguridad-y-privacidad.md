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

## El servidor local

- Solo escucha en `127.0.0.1`: otros equipos de tu red no lo pueden abrir.
- **Protección contra otras páginas web.** Cualquier página que visites podría intentar mandar
  peticiones a `127.0.0.1:8360`. Por eso:
  - Toda petición debe traer `Host: 127.0.0.1:8360` (o `localhost`). Eso frena el
    *DNS rebinding* (un dominio que apunta a tu propia compu para leer los datos).
  - Los `POST` (mandar mensajes, actualizar, apagar) además necesitan la cabecera
    `x-visor-life360: 1`, `content-type: application/json` y, si viene, un `Origin` local.
    Con esas cabeceras el navegador tiene que pedir permiso (CORS) antes, y el visor nunca lo da.
- Solo sirve archivos de su carpeta `web/`: no se puede pedir `/../algo`.
- Lo de arriba tiene pruebas en `tests/test_servidor.py`.

## Mensajes

- Antes de mandar se valida el círculo, el largo (1 a 200 caracteres) y que el destinatario sea de
  ese círculo (y no tú).
- La página siempre te muestra a quién le va a llegar y pide confirmar.
- **Privados:** si Life360 ignorara el destinatario, un privado le llegaría a todo el círculo. Por eso
  el primer privado solo se permite en un círculo de 2 personas (donde da igual), y el visor revisa cómo
  quedó guardado antes de habilitarlos en los demás.

## Qué datos se muestran (y cuáles no)

Se muestra lo que Life360 comparte con los miembros de tu círculo: ubicación, batería, movimiento,
lugares, teléfono y correo. **No** se muestran el PIN ni los datos médicos, aunque Life360 los mande.
Tampoco se intenta sacar la IP de nadie.

## Conexiones a internet

Solo dos:

1. `api-cloudfront.life360.com`, con tu token.
2. `tile.openstreetmap.org`, para el mapa (lo pide tu navegador; OpenStreetMap ve qué zona del mapa
   estás mirando, como en cualquier página con mapa).

La página también descarga Leaflet desde `cdnjs.cloudflare.com`. No hay analíticas ni rastreo.

## ¿Encontraste un problema de seguridad?

Abre un *issue* sin poner datos reales, o escríbele al autor del repositorio.
