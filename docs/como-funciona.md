# 🛠️ Cómo funciona

El visor tiene dos partes que corren en tu compu:

1. **`visor.py`**: un servidor pequeño en `127.0.0.1:8360`. Guarda tu token, le pregunta a Life360 y
   le pasa a la página solo lo que hace falta.
2. **La página** (`visor_life360/web/`): el mapa, la lista y el chat. Habla solo con el servidor local.

```mermaid
sequenceDiagram
    participant P as Página (navegador)
    participant V as visor.py (127.0.0.1)
    participant L as Life360
    loop cada 30 s, mientras miras el mapa
        V->>L: GET /v3/circles/{id}/members
        L-->>V: ubicaciones, batería, avisos
    end
    loop cada 5 s
        P->>V: GET /api/estado
        V-->>P: datos resumidos (sin el token)
    end
    P->>V: POST /api/mensaje
    V->>L: POST /v3/circles/{id}/messages
```

## Qué le pide a Life360

Todo va a `https://api-cloudfront.life360.com` con la cabecera `authorization: Bearer <token>`.

| Ruta | Para qué | Cada cuánto |
|---|---|---|
| `GET /v3/users/me` | Saber cuál de los miembros eres tú | Una vez |
| `GET /v4/circles` | Lista de tus círculos | Una vez (se guarda en disco) |
| `GET /v3/circles/{id}/members` | Ubicación, batería, movimiento, avisos | Cada 30 s |
| `GET /v3/circles/{id}/messages` | Chat y Quick Notes | Cada 2 min |
| `GET /v3/circles/{id}` | Color, fecha, Premium | Cada 2 min |
| `GET /v3/circles/{id}/places` | Lugares guardados | Cada 2 min |
| `GET /v3/circles/{id}/member/alerts` | Batería baja | Cada 2 min |
| `POST /v3/circles/{id}/messages` | Mandar mensajes y Quick Notes | Cuando tú mandas |

Al mandar se usan los campos `type=message`, `message`, `text` y, para privados, `toUserId[]` y
`receiverIds[]`. Se mandan nombres repetidos porque Life360 no documenta cuál lee.

## Qué se le pasa a la página

`visor_life360/resumen.py` convierte cada respuesta en algo simple. Por ejemplo, un miembro:

```json
{
  "id": "u-ana",
  "nombre": "Ana García",
  "lat": 40.4168,
  "lon": -3.7038,
  "bateria": 82.0,
  "manejando": false,
  "actividad": "unknown",
  "velocidad": 0.0,
  "lugar": "Casa",
  "telefono": "+34600000066"
}
```

*(Datos del modo demo.)* No se pasan el PIN ni los datos médicos que Life360 guarda.

## Cuando algo falla

`visor_life360/espera.py` decide cuánto esperar antes de reintentar. La espera se duplica con cada
error seguido (*backoff exponencial*), con un máximo:

| Error | Primera espera | Máximo |
|---|---|---|
| Sin internet | 15 s | 5 min |
| Falta el token | 15 s | 1 min |
| 429 (demasiadas peticiones) | 2 min | 30 min |
| 403 (bloqueo) | 5 min | 1 h |
| 401 (token vencido) | 10 min | 1 h |
| Otros (5xx) | 1 min | 15 min |

Si Life360 manda `Retry-After`, se respeta (con un mínimo de 30 s). El botón **Actualizar** salta la
espera.

## Archivos

```text
visor.py                 punto de entrada
visor_life360/
  cli.py                 comandos (token, circulos, olvidar, parar, --demo)
  api.py                 cliente de Life360
  credencial.py          leer, validar y guardar el token
  rutas.py               dónde se guarda todo en Windows y Linux
  resumen.py             respuestas de Life360 -> datos para la página
  sondeo.py              el bucle que pregunta cada 30 s
  espera.py              cuánto esperar tras un error
  envio.py               mandar mensajes (con la comprobación de privados)
  servidor.py            servidor web local y su seguridad
  estado.py              lo último que se supo
  demo.py                Life360 falsa con datos inventados
  web/                   la página (HTML, CSS, JS)
tests/                   pruebas (usan demo.py)
```
