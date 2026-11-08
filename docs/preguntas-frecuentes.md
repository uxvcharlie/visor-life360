# ❓ Preguntas frecuentes

## ¿Es oficial?

No. Es un proyecto independiente, sin relación con Life360. Usa la misma API que usa la app, pero
Life360 no la documenta ni la ofrece para otros programas. Puede dejar de funcionar sin aviso.

## ¿Necesito el teléfono conectado?

No. Esa es la idea: el visor habla directo con Life360 usando el token de tu sesión web.

## ¿Mi teléfono deja de compartir mi ubicación?

No. Tu teléfono sigue igual. El visor solo **mira** el círculo (y manda mensajes si tú lo pides).
No comparte la ubicación de tu computadora.

## ¿Puedo ver la IP de las personas?

No. Life360 no manda esa información y el visor no intenta sacarla de otras formas.

## ¿Por qué me pide un token y no mi contraseña?

Life360 ya casi no deja entrar con usuario y contraseña desde otros programas, sobre todo si tu cuenta
tiene un teléfono verificado. Con el token no tienes que escribir tu contraseña en ningún lado.

## Entré a un círculo nuevo y no aparece

La lista de círculos se guarda para no pedirla siempre (Life360 limita mucho esa consulta).
Pídela otra vez:

```bash
python visor.py circulos
```

## Los mensajes privados dicen "falta comprobar"

Manda un privado en un círculo donde solo estén tú y otra persona. El visor revisa que Life360 haya
guardado a quién iba y, si funcionó, los habilita en todos los círculos.
Si sale *"Life360 ignoró el destinatario"*, los privados quedan bloqueados en los círculos grandes:
así nunca le llega a todo el círculo algo que era para una persona.

## Dice "caminando" o "en bici" solo a veces

Life360 no siempre manda qué actividad está haciendo cada quien. Cuando no la manda pero la persona
se está moviendo, el visor muestra *En movimiento* con la velocidad.

## ¿Por qué Waze abre en el navegador?

En la computadora, Waze no tiene app: abre su mapa web con la ruta. Si abres el visor en un teléfono
con Waze instalado, abre la app.

## ¿Puedo abrirlo desde el teléfono o desde otra compu?

No, a propósito: solo escucha en `127.0.0.1` para que nadie más en tu red vea las ubicaciones.

## El puerto 8360 está ocupado

Ábrelo con otro:

```bash
python visor.py --puerto 8370
```

## ¿Funciona en macOS?

Todavía no está probado. Está pensado para Windows y Linux.

## ¿Gasta mucho internet o batería?

No. Pide los datos cada 30 segundos solo mientras tienes el mapa abierto. Si cierras la pestaña, deja
de pedir a los 2 minutos y se cierra solo a los 15.
