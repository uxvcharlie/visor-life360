# 🤝 Contribuir

¡Gracias por querer ayudar! Unas reglas simples:

## Antes de empezar

- **Nunca uses datos reales** en issues, capturas, pruebas ni ejemplos: ni nombres, ni ubicaciones,
  ni teléfonos, ni tokens. Usa el modo demo (`python visor.py --demo`).
- Si encontraste un problema de seguridad, no pongas cómo explotarlo en un issue público.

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
- La página no usa frameworks: HTML, CSS y JavaScript simples, más Leaflet para el mapa.
- Todo texto que venga de Life360 se escapa antes de meterlo en el HTML (`texto()` en `app.js`).

## Ideas pendientes

- Probar y empaquetar para macOS.
- Avisos de escritorio cuando alguien llega o sale de un lugar.
- Historial del día (si la API lo permite).
- Página en inglés.
