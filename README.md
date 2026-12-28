# linkedin-assets

Imágenes de los posts de LinkedIn de Luis Molina.

- `templates/render.js`: genera una imagen 1080x1350 a partir de un JSON (`node templates/render.js spec.json images/AAAA-MM-DD-HHMM.png`). Variantes: `edu`, `tip`, `ia`, `story`, `trend`, `debate`. Estilo: fondo navy con cuadrícula y luces, badge tipo píldora, palabra resaltada con degradado y viñetas en tarjetas (cada variante tiene su color).
- `images/`: imágenes publicadas, nombradas por fecha y hora de publicación.

## Plantilla ilustrada (la principal desde el 29-12-2026)

- `templates/ilustrado.js`: imágenes tipo cómic (`node templates/ilustrado.js spec.json salida.png`). El encabezado documenta los layouts (`escena`, `comic`, `vs`) y todas las piezas.
- `templates/ilustra/lib.js`: personajes y objetos. `templates/ilustra/ejemplos/`: ejemplos con su imagen. `templates/ilustra/fuentes/`: fuentes libres (OFL).
- `banco/AAAA-MM-DD.json`: posts ya listos para una fecha (texto, imagen y fuentes). La tarea diaria los usa tal cual.
- `templates/render.js` queda como respaldo.
