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

