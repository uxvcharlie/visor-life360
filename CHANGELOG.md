# Cambios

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
- 114 pruebas automáticas sin cuenta ni internet.
