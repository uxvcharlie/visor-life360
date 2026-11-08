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

