# 🔑 Cómo sacar tu token de Life360

El visor necesita el **token** de tu sesión web de Life360. Es un texto largo que Life360 le da a tu
navegador cuando inicias sesión en su página. Con él, el visor puede ver tu círculo como lo ves tú.

> [!WARNING]
> El token funciona **como tu contraseña**: quien lo tenga puede ver la ubicación de tu círculo.
> No lo mandes por chat, no lo pongas en capturas y no lo subas a ningún lado.

## 1. Inicia sesión en la web

1. Abre <https://life360.com/login> en tu navegador de siempre.
2. Escribe tu correo o teléfono. Life360 te puede mandar un **código** por SMS o correo: escríbelo.
3. Cuando entres, deja esa pestaña abierta.

## 2. Abre las herramientas del navegador

Presiona **F12** (o clic derecho en la página → **Inspeccionar**).

### Chrome, Edge, Brave, Opera

1. Arriba, entra a la pestaña **Application** (si no se ve, búscala con `»`).
2. En la columna de la izquierda: **Storage → Cookies → `https://life360.com`**.

### Firefox, Zen, LibreWolf

1. Arriba, entra a la pestaña **Almacenamiento** (*Storage*).
2. En la columna de la izquierda: **Cookies → `https://life360.com`**.

## 3. Copia el valor

1. En la lista, busca la fila **`LIFE360_AUTH_TOKEN`**. Puedes escribir `LIFE360` en el filtro.
2. Haz **doble clic en la columna Value** (Valor) de esa fila.
3. Presiona **Ctrl+C**.

Copia solo el **valor**, no el nombre. Si sin querer copias `LIFE360_AUTH_TOKEN=…` completo,
tampoco pasa nada: el visor lo limpia.

## 4. Pégalo en el visor

Abre el visor. Si todavía no tiene token, el mapa te muestra **"Conecta tu cuenta de Life360"**:
pega el valor en el campo y presiona **Conectar**. (Si ya tenías uno, entra por
**Cuenta de Life360** en el pie del panel.)

El visor lo prueba con Life360 antes de guardarlo. Si sale *"¡Listo!"* con tu nombre, ya está.

> [!NOTE]
> El campo oculta lo que pegas, para que nadie lo lea en tu pantalla.

Desde la terminal también se puede: `python3 visor.py token` (pegas y presionas Enter).

## ¿Y si sale un error?

| Mensaje | Qué pasó |
|---|---|
| `Eso no parece un token` | Copiaste otra cosa. Vuelve al paso 3. Tu token anterior no se tocó. |
| `Life360 no aceptó ese token` | Copiaste solo una parte, o cerraste sesión en la web. Repite desde el paso 1. |
| `El token venció o no es válido` (en el mapa) | Life360 vence los tokens cada cierto tiempo. El mapa te lo vuelve a pedir. |

## ¿Cada cuánto hay que repetirlo?

Solo cuando el mapa diga que el token venció. Puede durar semanas. Si cierras sesión en la web de
Life360, el token deja de servir.

## ¿Cómo lo borro?

**Cuenta de Life360** (pie del panel) → **Olvidar mi token en esta compu**. Borra el token, la
lista de círculos y lo último que se vio en el mapa. Hazlo si vas a prestar o vender la compu.
