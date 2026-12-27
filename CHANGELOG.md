# Cambios

## 1.3.1 (2026-12-26)

- **Mapas nuevos de día y de noche**, parecidos al de la app: suelo claro, calles blancas, carreteras
  amarillas y parques verdes. El de noche era el de día con los colores invertidos y salía naranja y
  rosa; ahora tiene sus propios colores, en azul pizarra.
- El mapa **de día** es el que sale si no has elegido otro, con cualquier paleta.
- Los nombres se ven nítidos a cualquier zoom y ya no sale cada parada de bus.
- Vienen de OpenFreeMap, sin clave. Si no cargan, el visor usa el mapa normal de OpenStreetMap.
- El navegador comprueba que las librerías del mapa sean exactamente las esperadas (`integrity`).

## 1.3.0 (2026-12-26)

### Mapas y colores
- **Vista satelital** (fotos de Esri con calles y nombres encima) y mapa **de día**, además del de noche.
- El mapa **de noche** recupera sus colores: parques verdes, agua azul y avenidas naranjas.
- **Seis paletas:** Ciruela, Océano, Selva, Atardecer, Neón y Clara. Se eligen con el botón de capas y se
  recuerdan. Todas cumplen 4.5:1 de contraste (`tests/test_paletas.py`).
- Quien no tiene foto lleva su propio color, siempre el mismo.

### Seguridad y privacidad
- **Nombres con comillas:** el nombre de alguien del círculo podía meter código en la página. Ahora las
  comillas también se escapan.
- **Olvidar la cuenta** mientras llegaba una respuesta de Life360 volvía a guardar las ubicaciones. Lo que
  llega tarde se descarta, y `visor.py olvidar` también limpia el visor que esté abierto.
- `visor.py token` ya no deja a la vista los círculos de la cuenta anterior.
- Si el círculo desaparece mientras confirmas un mensaje, se cancela: antes se iba al primero de la lista.

### Otros arreglos
- Mandar un mensaje ya no vuelve a pedir la lista de círculos, la consulta que Life360 más limita.
- Si un círculo falla (por ejemplo, porque te sacaron), los demás se siguen viendo. En ese no se puede
  escribir hasta saber quién está.
- Con Python 3.9, el visor no reintentaba si la conexión se quedaba callada.
- Los paquetes ya no pueden llevarse archivos `.zip`, `.tmp` o `.log` que hayan quedado en la carpeta.

### Arreglos con datos reales (2026-12-18)
- **Batería baja falsa:** salía "batería baja" a gente con 75–95 %. `/member/alerts` es la
  preferencia de avisos de Life360, no el estado; ya no se pide (4 peticiones menos cada 2 min) y el
  aviso sale con el porcentaje real (20 % o menos, sin cargar).
- El aviso de Android **Power Save Mode** salía en inglés crudo: ahora se traduce como el de iPhone.
- **Nombre de círculo largo** sacaba de la pantalla el botón de actualizar: la cabecera ya no se
  ensancha y el nombre se corta con "…". La g, p, y del nombre ya no salen cortadas.
- **Punto de color del círculo invisible:** Life360 manda el color sin `#`; el servidor lo arregla
  y descarta lo que no sea un hexadecimal.
- **Gotas encimadas** al ver el país entero (sobre todo en el celular): se separan en elipse hacia
  el lado donde está cada persona, y la ficha sale sobre la gota que se ve.
- **Círculos nuevos no aparecían:** la lista de círculos se guardaba en disco una vez y no se
  volvía a pedir nunca. Ahora se pide cada 30 min y al tocar Actualizar; si Life360 la limita
  (429/403), se sigue con la guardada.
- **Esconder el panel** (escritorio): botón junto a Actualizar para ver el mapa entero; el de la
  esquina lo vuelve a sacar. Se recuerda en el navegador.
- Interfaz de escritorio **15 % más chica** (`--escala: .85` en `estilos.css`): panel, ficha,
  gotas y botones del mapa. El celular queda igual.
- Los nombres de los lugares guardados se ocultan con zoom lejano (se enciman) y vuelven al acercar.

### Identidad visual Constelación e interfaz física
- **Isotipo oficial Constelación** y kit de marca completo en `docs/brand/` (logos horizontales y
  apilados, monocromos, insignia, paleta, banner del README, vista previa social `1280×640`, PNGs
  `16–512 px` e `empaquetar/icono.ico` multi-resolución). Versión animada (`icono-animado.svg`) que
  se activa solo al sincronizar o probar la conexión.
- **Paleta oficial tinta, vino, ciruela y marfil cálido** (`#121014`, `#1a171d`, `#8e3b50`,
  `#4f3852`, `#e8dfd6`) con mapa OSM teñido a tinta-ciruela y contraste AA (4.5:1 o más) en todo el
  texto. Los colores de estado se quedan en LEDs de punto fino: dorado = en movimiento, verde = al
  día, rojo = aviso.
- **Controles físicos con recorrido real (3 px):** botones con faldón inferior y rebote suave,
  campana de avisos que se queda hundida con LED ámbar al activarse, pozo LCD hundido para el canal
  del círculo (`CH 01` con teclas `< >`), interruptor mecánico deslizante entre **Personas** y
  **Chat**, medidor de batería de 5 segmentos, tecla marfil para enviar mensajes, balancín físico
  `+ / −` en el mapa y barra de 12 LEDs que pide mantener presionado 1.2 s para olvidar el token.
- Lista en filas planas con barra de estado a la izquierda, avisos en recuadro propio y hora en
  dorado cuando la ubicación ya es vieja. Si varias personas coinciden en el mismo punto (< 18 px),
  sus marcadores se separan con una guía fina hacia su punto GPS real.
- Punta del marcador anclada exactamente al punto GPS (con punto de precisión de 3 px y aro de
  precisión visible según el estado), zoom mínimo 16 al enfocar a alguien y zoom hasta 20 en el mapa.
- Chat siempre en orden cronológico (más viejo arriba, más nuevo abajo) tanto en el servidor
  (`resumen.mensajes`) como en el navegador, corrigiendo el desorden con el que responde Life360.
- Ficha con LCD de distancia/batería/visto, lugar y tiempo en carro juntos, y matriz 2×2 para Waze,
  Maps, Llamar y WhatsApp. Lista y chat vacíos con mensaje explicativo.

### Para compartirlo
- **Paquete para Windows sin instalar Python:** `.zip` con el Python oficial de python.org adentro;
  se abre con doble clic, sin ventana negra (`pythonw`). Lo impreso va a `visor.log`.
- **Paquete para Linux** (`.tar.gz`) con el acceso al menú de aplicaciones.
- `empaquetar/construir.py` arma los dos y comprueba el hash del Python que baja.
- **Conectar la cuenta desde el mapa:** guía paso a paso según tu navegador, campo para pegar el
  token, prueba con Life360 antes de guardarlo y botón para olvidarlo. Sin terminal.
- **Inglés**, además de español (`i18n.js`). Los errores del servidor llegan con una clave y la
  página los muestra en tu idioma.
- **Avisos del navegador** (campana): llegadas y salidas de lugares, batería bajo el 20 % y mensajes.
- **Tiempo en carro** en la ficha, desde tu celular hasta esa persona (OSRM).

### Más rápido
- Al abrir, el mapa muestra al instante lo último que se vio (guardado en disco) mientras llegan
  los datos nuevos, si es de menos de un día. `olvidar` también lo borra.
- Las ubicaciones de todos los círculos se piden a la vez y se pintan sin esperar al chat: de
  ~17.7 s a ~0.8 s con 4 círculos.
- Conexiones con Life360 reutilizadas (keep-alive) y respuestas con gzip: cada refresco tarda
  ~0.2 s en vez de ~0.85 s por petición.
- La página se entera de cada cambio al instante (long polling) en vez de preguntar cada 5 s.
- Si se actualizan los archivos de la página, la pestaña abierta se recarga sola (menos de 25 s),
  salvo que estés escribiendo un mensaje. Ya no hace falta F5 para ver lo nuevo.
- Si una conexión guardada no contesta en 6 s (se cayó el WiFi), se abre otra en vez de esperar 20 s.

### Mapa
- De vuelta a OpenStreetMap con filtro de tinta y ciruela: muestra nombres de lugares, tiendas,
  iglesias y el sentido de las calles. El mapa gris de Esri casi no traía nombres y solo tenía
  detalle hasta el zoom 16, así que al acercarse se veía borroso. Ahora el zoom llega a 19, el
  último que dibuja OSM, siempre nítido.

### Rutas
- **Waze** y **Maps** arrancan la ruta desde tu ubicación de Life360 (tu celular) y no desde la de
  la compu, que se ubica por IP y salía en otro lado. Waze usa su mapa web con `from=ll.…`, Maps
  el parámetro `origin`.

### Mensajes
- Fuera los "privados": Life360 no los tiene (ignora el destinatario y guarda todo como "Me to All").
  El aviso *"Life360 ignoró el destinatario"* ya no sale.
- **Mensaje** en la tarjeta o en la ficha de alguien abre el chat del círculo donde están solo tú y
  esa persona. Si no hay uno, lo explica.
- En vez del selector *Para*, una línea que dice a quién le llega: *"Caro López · solo ustedes dos"*
  o *"Todo el círculo · Beto, Caro, Dani"*.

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
