<p align="center"><img src="banner/banner-readme.svg" alt="Visor Life360 — Constelación" width="880"></p>

# Identidad visual — Visor Life360 (Constelación)

Sistema gráfico oficial de **Visor Life360**: un **instrumento cartográfico nocturno de escritorio**, 100 % independiente de la marca registrada Life360 (sin su espiral ni su paleta morada).

El isotipo **Constelación** representa lo que hace distinto al visor: un arco orbital en vino que enmarca a las personas de tu círculo conectadas por vectores punteados de distancia.

## Logos e ícono

| Vista | Archivo | Para qué |
| --- | --- | --- |
| <img src="logo/constelacion-horizontal.svg" alt="Logo horizontal oscuro" width="260"> | `logo/constelacion-horizontal.svg` | Logo principal sobre fondos oscuros. |
| <img src="logo/constelacion-horizontal-claro.svg" alt="Logo horizontal claro" width="260"> | `logo/constelacion-horizontal-claro.svg` | Logo principal sobre fondos claros o papel. |
| <img src="logo/constelacion-apilado.svg" alt="Logo apilado" width="120"> | `logo/constelacion-apilado.svg` | Espacios cuadrados, fichas y portadas. |
| <img src="logo/insignia.svg" alt="Insignia" width="110"> | `logo/insignia.svg` | Chapa / sello anodizado del proyecto. |
| <img src="icono/icono.svg" alt="Ícono oficial" width="72"> | `icono/icono.svg` | Ícono oficial de la app, favicon y base del `.ico`. |
| <img src="icono/icono-animado.svg" alt="Ícono animado" width="72"> | `icono/icono-animado.svg` | Estado «Conectando / Sincronizando» (vectores y nodos vivos). |
| <img src="icono/icono-mono-claro.svg" alt="Monocromo claro" width="64"> | `icono/icono-mono-claro.svg` | Sello monocromo sobre fondos oscuros. |
| <img src="icono/icono-mono-oscuro.svg" alt="Monocromo oscuro" width="64"> | `icono/icono-mono-oscuro.svg` | Sello monocromo sobre fondos claros. |

Las copias rasterizadas del ícono viven en `png/` (`16`, `32`, `64`, `128`, `256` y `512 px`) y el ícono multi-resolución de Windows se genera en `empaquetar/icono.ico`.

## Paleta oficial

<p align="center"><img src="colores/paleta.svg" alt="Paleta oficial Constelación" width="820"></p>

| Color | Hex | Rol |
| --- | --- | --- |
| Tinta | `#121014` | Fondo del mapa y lienzo profundo |
| Chasis | `#1a171d` | Consola principal, fichas y diálogos anodizados |
| Chasis superior | `#221e26` | Placas superiores y cabeceras |
| Pozo LCD | `#0d0b10` | Displays hundidos, pistas y bandejas de teclas |
| Vino marca | `#8e3b50` | Arco orbital del isotipo y teclas primarias |
| Vino claro | `#d18297` | Acentos legibles (AA), nodos, líneas de distancia y foco |
| Ciruela | `#4f3852` | Contornos de soporte, avatares y curvas de alcance |
| Marfil tecla | `#e8dfd6` | Punto focal de alto contraste (tecla enviar en chat) |
| Texto principal | `#f0ebe6` | Títulos y lectura principal sobre oscuro |
| LED Movimiento | `#d4ae63` | Personas en ruta, lugares guardados y avisos activos |
| LED En línea | `#82a87d` | Conexión al día y batería alta |
| LED Alerta | `#d97a70` | Batería baja, ubicación apagada y errores |

## Tipografía

- **Interfaz y marca:** `IBM Plex Sans` (pesos `400` y `600`; respaldo nativo `"Noto Sans", "Segoe UI", system-ui, sans-serif`, sin cargar fuentes por internet).
- **Telemetría, canales y distancias:** `IBM Plex Mono` (`font-variant-numeric: tabular-nums`; respaldo `ui-monospace, Consolas, monospace`).

## Lenguaje físico de botones e interfaz

El visor se comporta como un **instrumento físico nocturno** (inspiración Braun / Teenage Engineering):

- **Teclas esculpidas con recorrido real (`3 px`):** faldón inferior moldeado que se comprime en `65 ms` al presionar y rebota en `145 ms`.
- **Switches con enclavamiento + LED pinhole:** botones de estado (avisos) quedan hundidos `1.5 px` con su LED mate encendido; sin neón ni brillos difusos.
- **Selector mecánico deslizable (`Personas ↔ Chat`):** tapa física con estrías verticales que recorre una pista hundida.
- **Displays hundidos y batería segmentada:** telemetría en pozo oscuro `#0d0b10` y medidor de batería en 5 barras discretas.
- **Retención de seguridad (`12 LEDs`):** olvidar el token exige sostener `1.2 s` mientras se llenan los 12 segmentos para evitar borrados accidentales.
- **Accesibilidad:** contraste mínimo `4.5:1` (WCAG AA), áreas táctiles `≥ 40 px`, hover filtrado a puntero fino y respeto total a `prefers-reduced-motion`.

## Banners

- **Cabecera de README:** `banner/banner-readme.svg` (`1200×320`)
- **Social Preview de GitHub:** `banner/social-preview.png` (`1280×640`, lista para subir en *Settings → Social preview*)

## Reglas de uso

- **Sí:** usar el isotipo sobre tinta `#121014` o chasis `#1a171d`, o las versiones monocromo sobre fondos planos con contraste suficiente.
- **No:** estirar, girar, aplicar brillos neón o degradados sobre el isotipo, ni combinarlo con el logo oficial de Life360.
