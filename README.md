<div align="center">

<img src="visor_life360/web/icono.svg" width="96" alt="">

# Visor Life360

**Mira tu círculo de Life360 en la computadora, sin tener el teléfono conectado.**

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776ab?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Linux y Windows](https://img.shields.io/badge/Linux%20%7C%20Windows-listo-4f3852)](#-instalación)
[![Sin dependencias](https://img.shields.io/badge/dependencias-ninguna-7fa37a)](#-qué-necesitas)
[![118 pruebas](https://img.shields.io/badge/pruebas-118-c9a45c)](#-pruebas)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-8e3b50)](LICENSE)

<img src="docs/img/demo.jpg" alt="El visor con datos inventados: panel flotante con la lista de personas y el mapa con un marcador por persona" width="900">

<sub>Captura del <a href="#-modo-demo">modo demo</a>. Todos los nombres, lugares y números son inventados.</sub>

</div>

> [!IMPORTANT]
> Proyecto **no oficial**, sin relación con Life360. Usa la API interna de Life360, que no está
> documentada y puede cambiar o dejar de funcionar sin aviso. Úsalo solo con **tu propia cuenta**.

## ✨ Qué hace

- 🗺️ **Mapa** oscuro con todas las personas de tu círculo, su foto y qué tan precisa es su ubicación.
- 🚗 **Movimiento:** si van manejando (con km/h), caminando, en bici o desde cuándo están en un lugar.
- 🔋 **Su teléfono:** batería, si está cargando, WiFi y avisos (ubicación apagada, batería baja…).
- 📇 **Ficha** al tocar su foto en el mapa (como en la app): batería, precisión, teléfono, correo
  y botones para **Waze**, **Google Maps**, llamar y WhatsApp.
- 📏 **Distancias:** cuánto está cada quien de ti (en la lista), de cada uno de los demás (en la ficha)
  y líneas en el mapa con los km.
- 🏠 **Lugares guardados** del círculo (Casa, Escuela…) dibujados en el mapa.
- 💬 **Chat y Quick Notes** (❤️ ¡Te quiero!, 👋 ¡Hola!, 🚗 Voy en camino…) en su propia pestaña, para mandar desde la compu.
- 🔒 **Privados** a una sola persona, con una comprobación para que nunca le lleguen a todo el círculo.
- 🔄 Se **actualiza solo** cada 30 segundos y se **cierra solo** cuando no lo usas.

## 🧰 Qué necesitas

- **Python 3.9 o más nuevo.** No hay que instalar nada más: solo usa lo que trae Python.
- Una **cuenta de Life360** y un navegador (Chrome, Edge, Firefox…).
- **Windows 10/11** o **Linux**. (macOS: próximamente.)

## 📦 Instalación

### Windows

1. Instala Python desde [python.org/downloads](https://www.python.org/downloads/).
   En la primera pantalla del instalador marca **"Add python.exe to PATH"**.
2. Descarga este proyecto: botón verde **Code → Download ZIP** y descomprímelo donde quieras
   (por ejemplo, en Documentos).
3. *(Opcional)* Doble clic en `instalar\acceso-directo-windows.bat` para tener el ícono
   **Visor Life360** en el Escritorio.

### Linux

```bash
git clone https://github.com/uxvcharlie/visor-life360.git
cd visor-life360
./instalar/acceso-directo-linux.sh   # opcional: lo agrega al menú de aplicaciones
```

Python 3 ya viene en casi todas las distros. Si no lo tienes:
`sudo apt install python3` (Debian/Ubuntu), `sudo dnf install python3` (Fedora) o
`sudo pacman -S python` (Arch).

## 🔑 Paso 1: tu token (solo una vez)

El visor entra a Life360 con el *token* de tu sesión web: es como una llave temporal.

1. Abre [life360.com/login](https://life360.com/login) e inicia sesión (te puede pedir un código por SMS o correo).
2. Presiona **F12** y entra a:
   - Chrome / Edge: pestaña **Application** → **Cookies** → `https://life360.com`
   - Firefox: pestaña **Almacenamiento** (*Storage*) → **Cookies** → `https://life360.com`
3. Busca `LIFE360_AUTH_TOKEN` y copia su **valor** (doble clic sobre el valor → Ctrl+C).
4. Guárdalo en el visor:

   | Sistema | Qué hacer | Cómo pegar |
   |---|---|---|
   | Windows | Doble clic en `poner-token.bat` | **Clic derecho** en la ventana, después Enter |
   | Linux | `./iniciar.sh token` | **Ctrl+Shift+V**, después Enter |

   Mientras pegas **no se ve nada**: es normal, es para que nadie lo lea en tu pantalla.

¿Te perdiste? La guía con más detalle está en [docs/sacar-el-token.md](docs/sacar-el-token.md).

## 🗺️ Paso 2: abrirlo

| Sistema | Cómo |
|---|---|
| Windows | Doble clic en `iniciar.bat` (o en el ícono del Escritorio) |
| Linux | `./iniciar.sh` (o **Visor Life360** en el menú de aplicaciones) |

Se abre solo en tu navegador, en <http://127.0.0.1:8360>.

- Deja abierta la ventana negra (la terminal): **es el visor**. Si la cierras, el mapa deja de actualizarse.
- Si no lo usas por 15 minutos, se cierra solo.

## 🧪 Modo demo

¿Quieres verlo antes de poner tu token? Ábrelo con datos inventados, sin cuenta:

- Windows: doble clic en `demo.bat`
- Linux: `./iniciar.sh --demo`

## 📇 La ficha de cada persona

Toca la foto de cualquiera en el mapa (como en la app), o su tarjeta en la lista:

<img src="docs/img/ficha.jpg" alt="Ficha de una persona con distancia, batería, teléfono y botones de Waze y Google Maps" width="760">

- Arriba: distancia a ti, batería, hace cuánto se actualizó y qué tan precisa es la ubicación.
- **Distancia a los demás:** cuánto está de cada persona del círculo. En el mapa aparecen líneas
  punteadas desde ella hasta cada uno, con los km.
- **Waze** y **Google Maps** abren la ruta hasta esa persona.
- **Llamar** y **WhatsApp** usan el número que tiene en Life360.
- **✉ Mensaje** te deja escribirle solo a esa persona.

## 💬 Mensajes y Quick Notes

<img src="docs/img/chat.jpg" alt="Pestaña Chat con burbujas y la confirmación antes de enviar una Quick Note" width="760">

- Abre la pestaña **Chat** (tiene un puntito cuando llegó algo nuevo).
- Los botones (❤️ ¡Te quiero!, 👋 ¡Hola!…) y lo que escribas van al **chat del círculo elegido**:
  les llega a **todos** los de ese círculo. Antes de enviar te dice a quién le va a llegar.
- Para un **privado**, elige *Para: 🔒 Solo …* (o toca **✉ Mensaje** en la tarjeta de alguien).
- **La primera vez**, los privados solo se pueden mandar en un círculo de **2 personas** (tú y alguien más).
  El visor revisa que Life360 haya respetado el destinatario y, si es así, los habilita en todos los círculos.
  ¿Por qué? Si Life360 ignorara a quién va, el privado le llegaría a todo el círculo. En un círculo de 2 da igual.

## ⌨️ Comandos

En Windows usa `py visor.py …`; en Linux, `./iniciar.sh …` o `python3 visor.py …`.

| Comando | Qué hace |
|---|---|
| `visor.py` | Abre el mapa |
| `visor.py token` | Guarda tu token |
| `visor.py --demo` | Abre el modo demo |
| `visor.py circulos` | Vuelve a pedir tus círculos (si entraste a uno nuevo) |
| `visor.py olvidar` | Borra tu token de esta compu |
| `visor.py parar` | Cierra el visor |
| `--puerto 8370` | Usa otro puerto (si el 8360 está ocupado) |
| `--no-abrir` | No abre el navegador |

## 🩺 Problemas comunes

| Lo que ves | Qué hacer |
|---|---|
| *Todavía no hay token* | Haz el [Paso 1](#-paso-1-tu-token-solo-una-vez). |
| *El token venció o no es válido* | Saca el token otra vez y guárdalo (Paso 1). Life360 lo vence cada cierto tiempo. |
| *Eso no parece un token* | Copiaste otra cosa (o el nombre en vez del valor). Copia solo el **valor**. |
| *Life360 respondió 429* | Life360 pide calma. El visor espera solo y reintenta. |
| *Sin conexión con Life360* | Revisa tu internet. Reintenta solo en unos segundos. |
| *No se pudo usar el puerto* | Ábrelo con otro puerto: `visor.py --puerto 8370`. |
| `python` no se reconoce (Windows) | Reinstala Python marcando **"Add python.exe to PATH"**. |

Más respuestas en [docs/preguntas-frecuentes.md](docs/preguntas-frecuentes.md).

## 🔐 Seguridad y privacidad

- Tu token se guarda **solo en tu compu** (`%APPDATA%\visor-life360` en Windows, `~/.config/visor-life360` en Linux).
  En Linux, con permisos para que solo tú lo leas.
- El visor solo escucha en `127.0.0.1`: **nadie más en tu red** lo puede abrir.
- El token **nunca llega al navegador**. Solo el visor habla con Life360.
- Otras páginas web **no pueden** mandar mensajes a tu nombre ni leer las ubicaciones (está probado).
- No se muestran datos que Life360 guarda pero que no hacen falta (PIN, datos médicos).
- Las únicas conexiones a internet son a **Life360** y a los mapas de **OpenStreetMap**.

Detalles en [docs/seguridad-y-privacidad.md](docs/seguridad-y-privacidad.md).

## 🛠️ Cómo funciona

```mermaid
flowchart LR
    N["Tu navegador<br>(el mapa)"] -- "cada 5 s" --> V["visor.py<br>127.0.0.1:8360"]
    V -- "cada 30 s, con tu token" --> L["Life360<br>(API no oficial)"]
    N -- "teselas del mapa" --> O["OpenStreetMap"]
```

Más detalle (rutas de la API, qué se pide y cada cuánto) en [docs/como-funciona.md](docs/como-funciona.md).

## ✅ Pruebas

Las pruebas usan una Life360 falsa con datos inventados: no hace falta cuenta ni internet.

```bash
python3 -m unittest discover -s tests -t .
```

## 🤝 Contribuir

¿Encontraste un error o tienes una idea? Mira [CONTRIBUIR.md](CONTRIBUIR.md).

## 📄 Licencia

[MIT](LICENSE). Las rutas de la API se basan en el trabajo de
[ha-life360](https://github.com/pnbruckner/ha-life360). Mapa: [Leaflet](https://leafletjs.com/) y
[© OpenStreetMap](https://www.openstreetmap.org/copyright). Íconos: [Lucide](https://lucide.dev)
(licencias en [TERCEROS.md](TERCEROS.md)).
Life360 es una marca de Life360, Inc.; este proyecto no está afiliado ni respaldado por ellos.
