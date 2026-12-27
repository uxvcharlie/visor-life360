# 🤝 Contribuir

¡Gracias por querer ayudar! Unas reglas simples:

## Antes de empezar

- **Nunca uses datos reales** en issues, capturas, pruebas ni ejemplos: ni nombres, ni ubicaciones,
  ni teléfonos, ni tokens. Usa el modo demo (`python visor.py --demo`).
- Si encontraste un problema de seguridad, repórtalo en privado: mira [SECURITY.md](SECURITY.md).

## Preparar

Solo hace falta Python 3.9 o más nuevo. No hay dependencias.

```bash
git clone https://github.com/uxvcharlie/visor-life360.git
cd visor-life360
python3 visor.py --demo
```

## Pruebas

```bash
python3 -m unittest discover -s tests -t .
```

Todas usan `visor_life360/demo.py` (una Life360 falsa), así que no necesitan cuenta ni internet.
Si agregas algo nuevo, agrega su prueba.

## Estilo

- Código, comentarios y mensajes en **español claro**, como le hablarías a alguien que empieza.
- Solo biblioteca estándar de Python: nada de `pip install`.
- Que funcione en **Windows y Linux** (rutas con `pathlib`, nada de comandos de un solo sistema).
- La página no usa frameworks: HTML, CSS y JavaScript simples, más Leaflet y MapLibre para el mapa.
- Todo texto que venga de Life360 se escapa antes de meterlo en el HTML (`texto()` en `app.js`).

- Una paleta nueva va en `estilos.css` y en la lista de `apariencia.js`, con su nombre en `i18n.js`.
- Los colores de los mapas de día y de noche están en `COLORES_MAPA`, en `mapas.js`.
  `tests/test_paletas.py` revisa que los textos tengan contraste de 4.5:1 o más.

## Armar los paquetes

```bash
python3 empaquetar/construir.py   # deja en dist/ el .zip de Windows y el .tar.gz de Linux
```

El de Windows lleva el Python *embeddable* oficial (3.12.10). El script lo baja y comprueba su SHA-256,
que se verificó contra la firma GPG de python.org. No pisa paquetes que ya existen: sube la versión en
`visor_life360/__init__.py` antes de armarlos.

## Ideas pendientes

- Probar y empaquetar para macOS.
- Historial del día (si la API lo permite).
