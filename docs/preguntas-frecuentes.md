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

La lista de círculos se guarda para no pedirla siempre (Life360 limita mucho esa consulta) y se
vuelve a pedir sola cada 30 minutos. Para verlo ya, toca **Actualizar** (la flecha circular junto
al nombre del círculo). También se puede desde la terminal:

```bash
python visor.py circulos
```

## ¿Puedo mandarle un mensaje a una sola persona?

Solo si tienen un círculo donde estén ustedes dos. Life360 no tiene mensajes privados: todo lo que
entra al chat de un círculo le llega a todos sus miembros (se probó mandando con destinatario y
Life360 lo guardó como "Me to All"). Al tocar **Mensaje** en la tarjeta de alguien, el visor abre el
chat del círculo donde están solo tú y esa persona. Si no existe, te dice que lo creen en la app.

## Dice "caminando" o "en bici" solo a veces

Life360 no siempre manda qué actividad está haciendo cada quien. Cuando no la manda pero la persona
se está moviendo, el visor muestra *En movimiento* con la velocidad.

## ¿Cómo activo los avisos?

Toca la **campana** de arriba del panel y acepta el permiso del navegador. Te avisa cuando alguien
llega o sale de un lugar guardado, cuando a alguien le baja la batería del 20 % y cuando escriben en
el chat. Solo avisa si no estás mirando la pestaña, y la pestaña tiene que seguir abierta (puede
estar minimizada). Si el navegador los bloqueó, permítelos desde el ícono a la izquierda de la
dirección.

## ¿Cómo cambio el mapa o los colores?

Con el botón de capas, arriba a la derecha del mapa. Hay tres mapas (*Noche*, *De día* y *Satélite*) y
seis paletas. Se recuerda en ese navegador.

## El satélite se ve borroso de cerca

Las fotos llegan hasta cierto acercamiento. En el campo se estira la más cercana que haya en vez de
dejar cuadros vacíos. Las fotos no son en vivo: pueden tener meses o años.

## ¿Cómo lo actualizo o lo quito?

Para actualizar, baja la versión nueva y reemplaza la carpeta. El token se guarda aparte, así que no se
pierde. Para quitarlo, corre `python visor.py olvidar` (o usa **Cuenta de Life360 → Olvidar mi token**),
borra la carpeta y los accesos directos.

## ¿Cómo cambio el idioma?

En el pie del panel: **English** / **Español**. Al principio sale el idioma de tu navegador.

## No sale el tiempo en carro

Lo calcula un servidor público y gratuito (OSRM). Si está ocupado, no hay ruta o no se sabe dónde
estás tú, la línea simplemente no aparece. El resto de la ficha funciona igual.

## ¿Desde dónde arranca la ruta de Waze o Maps?

Desde tu celular: el visor les pasa tu ubicación de Life360 como punto de salida. Si no la pasara,
arrancarían donde el navegador cree que está la compu, que no tiene GPS y se ubica por la IP (puede
caer a kilómetros, por ejemplo en el centro de la ciudad). Si tu ubicación no está en Life360, se
abren sin punto de salida, como antes.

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
