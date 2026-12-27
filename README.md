<div align="center">

<img src="docs/brand/banner/banner-readme.svg" alt="Visor Life360" width="900">

**Tu círculo de Life360 en la computadora, sin tener el teléfono a mano.**

[![Pruebas](https://github.com/uxvcharlie/visor-life360/actions/workflows/pruebas.yml/badge.svg)](https://github.com/uxvcharlie/visor-life360/actions/workflows/pruebas.yml)
[![Versión](https://img.shields.io/github/v/release/uxvcharlie/visor-life360?label=versi%C3%B3n&color=8e3b50)](https://github.com/uxvcharlie/visor-life360/releases/latest)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-4f3852)](LICENSE)

<img src="docs/img/demo.jpg" alt="El visor: a la izquierda la lista de personas, a la derecha el mapa de día y el menú para elegir mapa y colores" width="900">

<sub>Capturas del <a href="#pruébalo-sin-cuenta">modo demo</a>: las personas, los lugares y los números son inventados.</sub>

</div>

> [!IMPORTANT]
> Proyecto **no oficial**, sin relación con Life360. Usa su API interna, que no está documentada: puede
> cambiar, limitar tus consultas o cerrar tu sesión sin aviso. Úsalo solo con **tu propia cuenta**.

## Qué hace

- **Mapa** con cada persona de tu círculo: dónde está, si maneja (con km/h), camina o va en bici, y su batería.
- **Ficha** al tocar a alguien: dirección, distancia a ti y a los demás, cuánto tardas en carro, y botones
  para Waze, Google Maps, llamar y WhatsApp.
- **Chat del círculo** y Quick Notes, para escribir desde el teclado.
- **Avisos del navegador** cuando alguien llega o sale de un lugar guardado, se queda sin batería o escribe.
- **Tres mapas** (noche, de día y satélite) y **seis paletas de colores**.
- En **español e inglés**. Se actualiza cada 30 segundos y se cierra solo a los 15 minutos sin uso.

<table>
<tr>
<td width="50%"><img src="docs/img/satelite.jpg" alt="Mapa satelital con la ficha de una persona abierta"></td>
<td width="50%"><img src="docs/img/ficha.jpg" alt="Paleta clara con el mapa de día y la ficha de una persona"></td>
</tr>
<tr>
<td align="center"><sub>Satélite, paleta Océano</sub></td>
<td align="center"><sub>De día, paleta Clara</sub></td>
</tr>
</table>

## Instalación

Necesitas una cuenta de Life360 con la que puedas entrar en [life360.com/login](https://life360.com/login).

### Windows 10 y 11

1. Baja el `.zip` de Windows de la [última versión](https://github.com/uxvcharlie/visor-life360/releases/latest).
   Ya trae Python: no hay que instalar nada más.
2. Descomprímelo donde quieras. No lo abras desde dentro del `.zip`.
3. Doble clic en **`Abrir Visor Life360.bat`**. Si sale *"Windows protegió tu PC"*:
   **Más información → Ejecutar de todas formas**.

`Crear acceso directo.bat` lo pone en el Escritorio y en el menú Inicio.

### Linux

1. Baja el `.tar.gz` de la [última versión](https://github.com/uxvcharlie/visor-life360/releases/latest) y descomprímelo.
2. Ábrelo con `./iniciar.sh`, o agrégalo al menú de aplicaciones con `./instalar/acceso-directo-linux.sh`.

Usa el `python3` del sistema (3.9 o más nuevo) y ninguna otra dependencia.

### Desde el código

```bash
git clone https://github.com/uxvcharlie/visor-life360.git
cd visor-life360
python3 visor.py
```

En macOS no está probado.

## Conectar tu cuenta

La primera vez, el mapa te guía: entras en la web de Life360, copias el valor de la cookie
`LIFE360_AUTH_TOKEN` y lo pegas en el visor. Lo prueba con Life360 antes de guardarlo. Los pasos, con más
detalle, están en [docs/sacar-el-token.md](docs/sacar-el-token.md).

> [!WARNING]
> El token funciona como tu contraseña. No se lo mandes a nadie ni lo pongas en capturas.

Dura semanas. Cuando venza, el mapa te lo vuelve a pedir. Para cambiarlo o borrarlo: **Cuenta de Life360**,
en el pie del panel.

## Pruébalo sin cuenta

El modo demo abre el visor con personas inventadas:

- Windows: **`Probar con datos inventados.bat`** (o `demo.bat`, si bajaste el código).
- Linux: `./iniciar.sh --demo`

## Mapas y colores

El botón de capas, arriba a la derecha, cambia el mapa y la paleta. El visor recuerda lo que elijas.

<img src="docs/img/paletas.jpg" alt="Las seis paletas: Ciruela, Océano, Selva, Atardecer, Neón y Clara" width="900">

## Mensajes

Lo que escribes en **Chat** le llega a **todo el círculo**, y antes de enviar el visor te dice a quiénes.
Life360 no tiene mensajes privados. Al tocar **Mandarle un mensaje** en la ficha de alguien, se abre el
círculo donde están solo ustedes dos; si no existe, hay que crearlo en la app.

## Privacidad

- El visor corre en tu computadora y solo escucha en `127.0.0.1`: nadie más en tu red puede abrirlo.
- El token se guarda solo en tu equipo. Lo pegas una vez y la página no lo puede volver a leer. En Linux,
  solo tu usuario puede abrir el archivo.
- No hay analíticas ni servidores propios. El visor se conecta a **Life360**, y tu navegador a
  **OpenFreeMap** o **Esri** (el mapa), **jsDelivr** (las librerías del mapa) y **OSRM** (tiempo en carro).
- OSRM recibe tu ubicación y la de la persona cuando abres su ficha, sin nombres.

Qué se guarda, qué recibe cada servicio y qué no puede evitar el visor:
[docs/seguridad-y-privacidad.md](docs/seguridad-y-privacidad.md).

## Comandos

En Windows, desde el código, usa `py visor.py`; en Linux, `python3 visor.py` o `./iniciar.sh`.

| Comando | Qué hace |
|---|---|
| `visor.py` | Abre el mapa en <http://127.0.0.1:8360> |
| `visor.py --demo` | Abre el modo demo en el puerto 8361 |
| `visor.py token` | Guarda el token desde la terminal |
| `visor.py circulos` | Vuelve a pedir la lista de círculos |
| `visor.py olvidar` | Borra el token y lo guardado en esta compu |
| `visor.py parar` | Cierra el visor |
| `--puerto 8370` | Usa otro puerto |
| `--no-abrir` | No abre el navegador |

## Si algo falla

| Lo que ves | Qué hacer |
|---|---|
| *El token venció o no es válido* | [Saca el token otra vez](docs/sacar-el-token.md) y pégalo en el mapa. |
| *Eso no parece un token* | Copia solo el **valor** de la cookie, no otra cosa. |
| *Life360 respondió 429* | Life360 pide calma. El visor espera y reintenta solo. |
| *El puerto … lo está usando otro programa* | Ábrelo con otro: `visor.py --puerto 8370`. |

Hay más respuestas en las [preguntas frecuentes](docs/preguntas-frecuentes.md).

## Para desarrollar

Python sin dependencias y una página sin frameworks. Las pruebas usan una Life360 falsa, así que no
necesitan cuenta ni internet:

```bash
python3 -m unittest discover -s tests -t .
```

- [CONTRIBUIR.md](CONTRIBUIR.md): estilo, pruebas y cómo armar los paquetes.
- [docs/como-funciona.md](docs/como-funciona.md): las partes del visor y qué le pide a Life360.
- [docs/brand/README.md](docs/brand/README.md): logo, colores e íconos.
- [CHANGELOG.md](CHANGELOG.md): qué cambió en cada versión.

## Licencia y créditos

[MIT](LICENSE). Las rutas de la API se basan en el trabajo de
[ha-life360](https://github.com/pnbruckner/ha-life360). Mapas de
[OpenFreeMap](https://openfreemap.org) (datos de
[OpenStreetMap](https://www.openstreetmap.org/copyright)) y [Esri](https://www.esri.com), con
[Leaflet](https://leafletjs.com/) y [MapLibre](https://maplibre.org/). Íconos de [Lucide](https://lucide.dev). Las licencias están en
[TERCEROS.md](TERCEROS.md).

Life360 es una marca de Life360, Inc. Este proyecto no está afiliado ni respaldado por ellos.
