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
- Se pega en el mapa y viaja solo a `127.0.0.1` (tu propia compu). El servidor lo prueba con Life360
  antes de guardarlo y **nunca lo devuelve**: la página no lo puede volver a leer.
- `POST /api/token` y `POST /api/olvidar` tienen las mismas protecciones que mandar mensajes
  (ver abajo): otra página web no puede cambiar ni borrar tu token.
- Para borrarlo: **Cuenta de Life360 → Olvidar mi token en esta compu** (o `python visor.py olvidar`).

## La última foto del mapa

- Para abrir rápido, el visor guarda lo último que vio en `ultimo.json`, junto al token. Trae las
  ubicaciones, la batería y los últimos mensajes de tus círculos.
- En Linux tiene permisos `600`, igual que el token. Solo se guarda la última foto, no un historial.
- `python visor.py olvidar` la borra junto con el token.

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
- **No hay privados:** Life360 ignora el destinatario y todo lo del chat le llega al círculo entero.
  Por eso el visor no ofrece "solo para…": para escribirle a una persona abre el círculo donde
  están solo ustedes dos. El servidor rechaza (409) un destinatario que no sea toda la gente del
  círculo.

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

Al abrir la ficha de alguien, el navegador le pide a `router.project-osrm.org` (OSRM, servidor
público y gratuito) cuánto se tarda en carro: le llegan tu ubicación y la de esa persona, nada más
(ni nombres ni token). Se pide solo con la ficha abierta y se guarda 5 minutos.

Los **avisos** los muestra tu navegador desde la pestaña abierta; no pasan por ningún servidor.

Solo si tocas **Waze** o **Maps** en la ficha de alguien, se abre esa página con la ruta: le llegan
la ubicación de esa persona (el destino) y la tuya según Life360 (el punto de salida).

## ¿Encontraste un problema de seguridad?

Abre un *issue* sin poner datos reales, o escríbele al autor del repositorio.
