<div align="center">

<img src="docs/brand/banner/banner-readme.svg" alt="Visor Life360" width="900">

**Mira tu círculo de Life360 en la computadora, sin tener el teléfono conectado.**

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776ab?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Linux y Windows](https://img.shields.io/badge/Linux%20%7C%20Windows-listo-4f3852)](#-instalación)
[![Sin dependencias](https://img.shields.io/badge/dependencias-ninguna-82a87d)](#-qué-necesitas)
[![153 pruebas](https://img.shields.io/badge/pruebas-153-d4ae63)](#-pruebas)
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
- ✉️ **Mensaje a alguien**: abre el chat del círculo donde están solo ustedes dos (Life360 no tiene privados).
- 🚘 **Tiempo de viaje:** cuánto tardas en carro desde tu celular hasta esa persona, en su ficha.
- 🔔 **Avisos del navegador** cuando alguien llega o sale de un lugar guardado, se queda sin batería
  o escribe en el chat (los activas con la campana).
- 🌐 **Español e inglés:** elige el idioma en el pie del panel (sale el de tu navegador).
- 🔑 **Conectas tu cuenta desde el mapa**, paso a paso, sin abrir ninguna terminal.
- 🔄 Se **actualiza solo** cada 30 segundos y se **cierra solo** cuando no lo usas.

## 🧰 Qué necesitas

- Una **cuenta de Life360** y un navegador (Chrome, Edge, Firefox…).
- **Windows 10/11** (no hace falta instalar Python: viene en el paquete) o **Linux** (con `python3`,
  que ya traen casi todas las distribuciones). macOS: próximamente.

## 📦 Instalación

### Windows

1. Baja `Visor-Life360-<versión>-Windows.zip` de la página de *Releases*.
2. Descomprímelo donde quieras (por ejemplo, en Documentos). No lo abras desde dentro del .zip.
3. Doble clic en **`Abrir Visor Life360.bat`**. Si Windows dice *"Windows protegió tu PC"*:
   **Más información → Ejecutar de todas formas**.
4. *(Opcional)* **`Crear acceso directo.bat`** pone **Visor Life360** en el Escritorio y en el menú Inicio.

### Linux

1. Baja `Visor-Life360-<versión>-Linux.tar.gz` de *Releases* y descomprímelo.
2. `./instalar/acceso-directo-linux.sh` lo agrega al menú de aplicaciones como **Visor Life360**.
   También puedes abrirlo con `./iniciar.sh`.

Si no tienes `python3`: `sudo apt install python3` (Debian/Ubuntu), `sudo dnf install python3`
(Fedora) o `sudo pacman -S python` (Arch).

### Desde el código

```bash
git clone https://github.com/uxvcharlie/visor-life360.git
cd visor-life360
python3 visor.py
```

## 🔑 Conectar tu cuenta (solo una vez)

La primera vez que lo abres, el mapa te muestra **"Conecta tu cuenta de Life360"** con los pasos:

1. Abrir [life360.com/login](https://life360.com/login) e iniciar sesión.
2. Presionar **F12** e ir a las cookies de `https://life360.com` (el visor te dice dónde según tu navegador).
3. Copiar el valor de `LIFE360_AUTH_TOKEN` y **pegarlo en el mapa**.

El visor lo prueba con Life360 antes de guardarlo: si lo copiaste mal, te lo dice y no se guarda.
Cuando venza (puede durar semanas), el mapa te lo vuelve a pedir. Para cambiar de cuenta o borrarlo
de la compu: **Cuenta de Life360**, en el pie del panel.

Más detalle en [docs/sacar-el-token.md](docs/sacar-el-token.md).

> [!WARNING]
> El token funciona como tu contraseña. No lo mandes a nadie ni lo pongas en capturas.

## 🗺️ Abrirlo

Desde el acceso directo (Windows), el menú de aplicaciones (Linux) o `python3 visor.py`. Se abre
solo en tu navegador, en <http://127.0.0.1:8360>. Si no lo usas por 15 minutos, se cierra solo.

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
- **Waze** y **Google Maps** abren la ruta hasta esa persona, saliendo desde donde está tu celular.
- **Llamar** y **WhatsApp** usan el número que tiene en Life360.
- **✉ Mensaje** te deja escribirle solo a esa persona.

## 💬 Mensajes y Quick Notes

<img src="docs/img/chat.jpg" alt="Pestaña Chat con burbujas y la confirmación antes de enviar una Quick Note" width="760">

- Abre la pestaña **Chat** (tiene un puntito cuando llegó algo nuevo).
- Los botones (❤️ ¡Te quiero!, 👋 ¡Hola!…) y lo que escribas van al **chat del círculo elegido**:
  les llega a **todos** los de ese círculo. Antes de enviar te dice a quién le va a llegar.
- **Life360 no tiene mensajes privados.** Para escribirle solo a alguien, toca **✉ Mensaje** en su
  tarjeta: el visor abre el chat del círculo donde están solo ustedes dos. Si no tienen uno, créenlo
  en la app.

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

## 📦 Armar los paquetes

```bash
python3 empaquetar/construir.py   # deja en dist/ el .zip de Windows y el .tar.gz de Linux
```

El de Windows lleva el Python *embeddable* oficial de python.org (3.12.10). El script lo baja y
comprueba su hash SHA-256, que se verificó contra la firma GPG de python.org.

## ✅ Pruebas

Las pruebas usan una Life360 falsa con datos inventados: no hace falta cuenta ni internet.

```bash
python3 -m unittest discover -s tests -t .
```

## 🎨 Identidad visual

El isotipo **Constelación**, los logos, la paleta oficial (tinta, vino, ciruela y marfil), el banner
y los PNG del ícono viven en [docs/brand/README.md](docs/brand/README.md).

## 🤝 Contribuir

¿Encontraste un error o tienes una idea? Mira [CONTRIBUIR.md](CONTRIBUIR.md).

## 📄 Licencia

[MIT](LICENSE). Las rutas de la API se basan en el trabajo de
[ha-life360](https://github.com/pnbruckner/ha-life360). Mapa: [Leaflet](https://leafletjs.com/) y
[© OpenStreetMap](https://www.openstreetmap.org/copyright). Íconos: [Lucide](https://lucide.dev)
(licencias en [TERCEROS.md](TERCEROS.md)).
Life360 es una marca de Life360, Inc.; este proyecto no está afiliado ni respaldado por ellos.
