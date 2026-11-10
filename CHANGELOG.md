# Cambios

## Sin publicar

### Diseño renovado (mismos colores: tinta, vino, ciruela y dorado)
- Mapa en gris tinta con un toque ciruela en vez de los colores invertidos de OpenStreetMap: queda
  de fondo y lo único con color son las personas. Los parques y el agua ya no se distinguen por color.
- Marcadores redondos con la foto centrada justo en la ubicación y un aro del color del estado
  (vino, dorado si se mueve, gris si la ubicación es vieja). El elegido crece y lleva un halo.
- Lista de personas en filas planas en vez de tarjetas con sombra; la elegida queda en vino.
  Si alguien está en un lugar guardado, ya no se repite el nombre del lugar en dos líneas.
- Cabecera más corta: el estado va debajo del nombre, el selector muestra el color del círculo y
  los datos del círculo van en una sola línea.
- Pestañas con un subrayado que se desliza a la elegida.
- Ficha sin franja de color: el estado va en el aro de la foto, los cuatro datos en una sola caja
  con líneas finas, y un único botón principal (Mandarle un mensaje). Entra creciendo desde la
  punta que señala a la persona.
- Superficies separadas con líneas de 1 px; la sombra queda solo para lo que flota sobre el mapa.
- Al apretar, los botones se encogen un 3 %. El color al pasar el ratón solo sale con ratón de
  verdad (en pantallas táctiles se quedaba pegado).
- Con "reducir movimiento" se quitan los desplazamientos y las escalas, pero se quedan los cambios
  de color y de opacidad.
- Texto secundario y terciario con contraste de 4.5:1 o más sobre todos los fondos donde sale.

## 1.2.0

### Diseño nuevo
- El mapa ocupa toda la ventana y el panel flota encima, a la izquierda, con esquinas redondas.
- Marcadores en forma de gota con la foto adentro y el nombre debajo: vino, dorado si la persona se
  mueve y gris si su ubicación es vieja. El de la ficha abierta crece y brilla.
- La ficha tiene una franja de color según el estado y la foto más grande.
- En el chat sale la foto de quien escribe, y los mensajes seguidos de la misma persona van juntos.
- Al tocar a alguien en la lista, el mapa lo deja en el centro de la parte que se ve, con espacio
  para la ficha encima.
- Los nombres de los lugares van a la derecha del círculo y nunca tapan a una persona.
- Las frases rápidas del chat bajan a una segunda fila en vez de esconderse a la derecha.
- La X de la ficha y el + y − del mapa usan los mismos íconos de Lucide que el resto. El + se ve
  apagado cuando ya no se puede acercar más.
- Grosor de los íconos según el texto de al lado, esquinas concéntricas, salida suave del aviso
  flotante y el aro de estado al mismo ritmo que la tarjeta.

### Accesibilidad
- Contraste de 4.5:1 en todo el texto chico: el gris tenue, el vino claro y el rojo son el mismo tono
  de antes, un poco más claro.
- Las tarjetas de la lista se recorren con Tab y se abren con Enter; al refrescar, el foco se queda
  donde estaba. Las pestañas Personas y Chat se cambian con las flechas.
- Áreas de clic de al menos 40 px (44 px en pantallas táctiles).
- Con "reducir movimiento" activado en el sistema, el mapa salta directo en vez de volar.
- Acercar, Alejar y Cerrar ficha en español; cada marcador se lee con el nombre de la persona y el
  punto de mensajes nuevos también se anuncia.
- Etiquetas de 11 px como mínimo.

### Otros cambios
- El círculo y la pestaña quedan en la URL (`#circulo=…&vista=chat`) y en el navegador: F5 o abrirlo
  de nuevo desde el menú vuelve a lo mismo.
- Si un mensaje no se puede enviar, el error sale debajo del campo. Contador de caracteres desde 160.
- Ventana angosta: el mapa queda fijo arriba y la página se desplaza entera.
- Cada mensaje del chat trae el id de quien lo escribió (`autor_id`).
- Las etiquetas del mapa ya no usan desenfoque de fondo, que se recalculaba en cada cuadro.

## 1.1.0

### Arreglos
- Tocar la foto de alguien en el mapa ya abre su ficha. Antes se abría y se cerraba al instante, y
  solo funcionaba desde la lista.
- La ficha abierta se actualiza sola en vez de quedarse con datos viejos.
- Si otro programa usa el puerto 8360, el visor lo avisa en vez de abrir ese otro programa.

### Nuevo
- Distancia entre personas: a ti en cada tarjeta, a cada uno en la ficha y líneas con los km en el mapa.
- Pestañas **Personas** y **Chat**, con un punto cuando llega un mensaje nuevo.
- Tus mensajes salen a la derecha, como en cualquier chat.

### Diseño
- Íconos SVG ([Lucide](https://lucide.dev)) en lugar de emojis en los controles.
- Tarjetas con elevación, estado de cada persona en su foto y pila de batería con su nivel.
- Ficha con recuadros (distancia, batería, actualizado, precisión) y botones grandes para Waze y Google Maps.
- Selectores, campo de mensaje, avisos flotantes y controles del mapa con el mismo tema.
- Tarjetas de carga mientras llega la primera respuesta.
- Los colores y el mapa base no cambiaron.

## 1.0.0

Primera versión.

### Mapa
- Mapa oscuro de OpenStreetMap con todas las personas del círculo y su precisión.
- Selector de círculos y resumen (miembros, lugares, fecha, Premium, sin leer).
- Lugares guardados dibujados con su radio y su nombre.
- Avatares grises cuando la ubicación tiene más de 30 minutos.

### Personas
- Movimiento: manejando (con km/h), caminando, corriendo, en bici, quieto o "en X desde hace…".
- Batería, cargando, WiFi y avisos de Life360 traducidos al español.
- Ficha al tocar el ícono: distancia a ti, teléfono, correo, admin, desde cuándo está en Life360,
  coordenadas y botones para Waze, Google Maps, llamar, WhatsApp y mensaje.

### Mensajes
- Chat del círculo con Quick Notes y mensajes privados marcados con 🔒.
- Quick Notes y texto libre, siempre con confirmación de a quién le llega.
- Privados con comprobación en un círculo de 2 antes de habilitarlos en los demás.

### Uso
- Comandos `token`, `circulos`, `olvidar`, `parar`, `--demo`, `--puerto` y `--no-abrir`.
- Lanzadores para Windows (`iniciar.bat`, `poner-token.bat`, `demo.bat`) y Linux (`iniciar.sh`).
- Accesos directos para el Escritorio de Windows y el menú de Linux.
- Modo demo con una Life360 falsa y datos inventados.

### Seguridad
- Token con permisos `600` en Linux, nunca en el navegador ni en pantalla.
- Servidor solo en `127.0.0.1`, con protección contra DNS rebinding y peticiones de otras páginas.
- Esperas con backoff exponencial y respeto de `Retry-After`.
- 114 pruebas automáticas sin cuenta ni internet (117 desde la 1.1.0).
