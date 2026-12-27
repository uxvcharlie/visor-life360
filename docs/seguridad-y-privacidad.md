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
- El campo del mapa oculta lo que pegas. Con `visor.py token`, la terminal tampoco lo muestra ni lo
  imprime; por esa vía solo se revisa la forma, y Life360 lo prueba en la siguiente consulta.
- La página solo lo ve cuando lo pegas. Viaja solo a `127.0.0.1` (tu propia compu). El servidor lo prueba con Life360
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

- Antes de mandar se valida que el círculo exista y el largo (1 a 200 caracteres).
- La página siempre te muestra a quién le va a llegar y pide confirmar. Si ese círculo desaparece
  mientras confirmas, el mensaje se cancela.
- **No hay privados:** Life360 ignora el destinatario y todo lo del chat le llega al círculo entero.
  Por eso el visor no ofrece "solo para…": para escribirle a una persona abre el círculo donde
  están solo ustedes dos. El servidor rechaza (409) un destinatario que no sea toda la gente del
  círculo.

## Qué datos se muestran (y cuáles no)

Se muestra lo que Life360 comparte con los miembros de tu círculo: ubicación, batería, movimiento,
lugares, teléfono y correo. **No** se muestran el PIN ni los datos médicos, aunque Life360 los mande.
Tampoco se intenta sacar la IP de nadie.

## Conexiones a internet

El visor (Python) solo habla con `api-cloudfront.life360.com`, con tu token. Lo demás lo pide tu
navegador, y nunca lleva el token:

| Servicio | Para qué | Qué recibe | Cuándo |
|---|---|---|---|
| `tiles.openfreemap.org` | Mapas *De día* y *Noche* | La zona del mapa que miras | Con esos mapas |
| `tile.openstreetmap.org` | Mapa de respaldo | La zona del mapa que miras | Solo si el de OpenFreeMap no carga |
| `server.arcgisonline.com` (Esri) | Mapa *Satélite* | La zona del mapa que miras | Solo si eliges *Satélite* |
| `cdn.jsdelivr.net` | Leaflet y MapLibre, las librerías del mapa | Nada tuyo | Al abrir la página |
| `router.project-osrm.org` | Tiempo en carro | Tu ubicación y la de esa persona | Al abrir su ficha |
| Servidores de fotos de Life360 | Fotos de perfil | Nada más que la petición | Si alguien tiene foto |

Como en cualquier página web, todos ven tu dirección IP. No hay analíticas ni rastreo.

Al abrir la ficha de alguien, el navegador le pide a `router.project-osrm.org` (OSRM, servidor
público y gratuito) cuánto se tarda en carro: le llegan tu ubicación y la de esa persona, nada más
(ni nombres ni token). Se pide solo con la ficha abierta y se guarda 5 minutos.

Los **avisos** los muestra tu navegador desde la pestaña abierta; no pasan por ningún servidor.

Solo si tocas **Waze** o **Maps** en la ficha de alguien, se abre esa página con la ruta: le llegan
la ubicación de esa persona (el destino) y la tuya según Life360 (el punto de salida).

## Lo que el visor no puede evitar

- **Otros usuarios de la misma compu.** `127.0.0.1` es de toda la máquina: mientras el visor está
  abierto, otra persona con su propia sesión en esa compu, o un programa que corras, puede pedirle las
  ubicaciones o mandar mensajes. Si compartes la compu, ciérralo al terminar (`visor.py parar`).
- **Quien pueda leer tus archivos** (un administrador o un programa malicioso) puede leer el token. No
  está cifrado.

## ¿Encontraste un problema de seguridad?

Repórtalo en privado, como explica [SECURITY.md](../SECURITY.md).
