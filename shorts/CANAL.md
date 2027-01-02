# Lo que NADIE te explicó: guía de producción

Videos verticales de 60 a 80 s (1080x1920, 30 fps) con curiosidades cotidianas y temas de actualidad, para YouTube y Facebook. LinkedIn nunca se usa para este canal.

## Reglas que no se negocian
1. **Nada inventado.** Todo dato del guion se valida antes con al menos 2 fuentes independientes, o 1 muy confiable (organismo oficial, universidad, institución científica). Si un dato no se puede validar, se quita. Si no hay consenso, el video lo dice.
2. **Un arte distinto por tema.** No se repite el estilo de ninguno de los últimos 4 videos.
3. **Una música distinta por tema**, según su ánimo, y siempre por debajo de la voz.
4. **Tono sobrio en tragedias**: sin alarmismo, sin cifras de víctimas como gancho, cifras con fecha y una recomendación útil.
5. Sin logos, personajes ni obras de terceros, sin rostros de personas reales. Sin política partidista ni consejos médicos.
6. La descripción siempre dice "Animación y voz hechas con ayuda de IA".

## Guion (guiones/<nombre>.txt)
- 1.000 a 1.150 caracteres (cuenta con `wc -m`), de 9 a 12 párrafos separados por una línea en blanco. Cada párrafo es una escena.
- Párrafo 1: gancho que contradice lo que la gente cree o plantea una pregunta. Último párrafo: pregunta fácil de responder.
- Retención (Luis lo pidió el 29 dic 2026; el primer video en TikTok se veía 15,7 s de 68,6):
  - **Gancho:** la primera frase tiene 12 palabras como máximo y se entiende sola: algo que el espectador vive o cree, y que resulta raro o falso. Nada de contexto, fechas, definiciones ni "¿sabías que...?".
  - Se escriben 5 ganchos distintos y se elige el más concreto, sorprendente y verdadero. En el resumen a Luis van el elegido y los 2 siguientes.
  - **Primera recompensa antes del segundo 10:** el párrafo 2 ya revela algo sorprendente, no prepara el terreno. El contexto va después y solo si hace falta.
  - **Giro a mitad del video** (entre los segundos 25 y 35): un dato que cambia lo que se creía hasta ahí.
  - Cada párrafo deja una duda que responde el siguiente. Lo que no aporte se corta.
  - Nunca prometer algo que el video no cumple ni exagerar un dato: el gancho también se valida.
- Frases cortas, español latinoamericano neutro, tuteo. Números escritos en palabras.

## Voz (voz-luis/<nombre>.mp3 y .json)
La genera la tarea "Voz del canal" con el texto exacto y la sube a la rama `voz-<primer nombre>`. El .json trae el tiempo de cada letra; el texto del guion debe ser idéntico.

Presupuesto de ElevenLabs: 38.000 créditos por mes calendario (se cuenta 1 por carácter). Alcanza para unos 33 videos: uno diario y uno extra los días 1 y 15. Cada narración se anota en `voz-luis/consumo.csv`.

## Animación (pipeline/explainer_<nombre>.py)
`explainer_nino.py` es el motor: voz, subtítulos palabra por palabra, transiciones, mezcla y utilidades de dibujo (label, big, arrow, cloud, shadowed, poly, smooth...). Para un video nuevo se crea un archivo que lo importa y define:

- `N.TEXTS` (párrafos), `N.SC` (un nombre por párrafo) y `N.scene = scene`.
- `scene(ctx, sc, p, t, w, T)`: dibuja un cuadro. `p` va de 0 a 1 en la escena, `t` son segundos en la escena, `T` el tiempo global y `w("palabra")` el segundo en que la voz dice esa palabra. Los elementos aparecen cuando se nombran.
- `N.POST = f(cuadro, T)`: textura final (papel, grano, mosaico). `N.OVER`: textos nítidos por encima de la textura.
- `N.MOOD`, `N.ENERGY = {escena: 0..3}`, `N.HITS = [(escena, palabra)]` y `N.MUSIC_SEED`: la música.

Ejemplos: `explainer_nochebuena.py` (siluetas y luz) y `explainer_navidad25.py` (mosaico, con textos por encima).

Zonas: subtítulos en y=330 (no poner nada entre 250 y 420); contenido entre 450 y 1650; marca en y=1810. Texto a más de 40 px de los bordes.

```
bash shorts/setup-canal.sh
python3 shorts/pipeline/explainer_X.py CARPETA --voice shorts/voz-luis/X.mp3 --stills auto   # 2 cuadros por escena
python3 shorts/pipeline/explainer_X.py shorts/videos/X.mp4 --voice shorts/voz-luis/X.mp3     # video final
python3 shorts/pipeline/explainer_X.py NUEVO.mp4 --voice ... --audio VIDEO.mp4              # cambia solo el sonido
```

## Estilos
Usados: calle de noche (semáforo), mapa de papel (El Niño), ventanas de noche (Nochebuena), mosaico romano (25 de diciembre), isométrico pop (tarjeta), afiche retro (pollo), despiece 3D (teléfono; motor de perspectiva en `explainer_telefono.py`), tiza en pizarra (perihelio), luz y espacio (telescopio; rayos, resplandor y cielo calculado en `explainer_telescopio.py`), maqueta en corte (inodoro; geometría con shapely, agua por etapas y letras en relieve en `explainer_inodoro.py`), lámina científica (fruta; tinta, acuarela y rótulos con línea guía en `explainer_fruta.py`), neón (voz grabada; tubos que iluminan una pared de ladrillo y letras nítidas por encima en `explainer_voz-grabada.py`), gráfico abstracto (guitarra; colores planos, círculos y una guitarra dibujada con medidas reales en `explainer_guitarra.py`). Se pueden crear otros: sellos postales, vitral, plano técnico, recortes de revista, bordado.

## Música (pipeline/music.py)
Se compone aquí y se toca con el banco FluidR3 (licencia MIT), así que no hay reclamos de derechos.

| Ánimo | Para qué temas |
| --- | --- |
| intriga | misterios, clima, riesgos, "lo que no ves" |
| jugueton | cocina, casa, animales, mitos |
| tecno | teléfonos, autos, ciudad, máquinas |
| epico | espacio, aviones, grandes obras, naturaleza extrema |
| calido | plantas, cuerpo humano, familia, agua |
| romano | historia, religión, origen de costumbres |
| urbano | dinero, compras, ciudad, vida diaria moderna |
| vals | astronomía, relojes, cosas que giran |
| gotas | agua, baño, cañerías, curiosidades de la casa |
| neon | sonido, noche, tecnología cercana |
| cuerdas | guitarra, música, cultura popular |
| villancico | Navidad |

`N.NOTES` toca notas de ejemplo (por ejemplo, una cuerda y su octava) y la música calla un momento.

Se pueden agregar ánimos a `MOODS`; no se usa la misma combinación de ánimo y tempo dos videos seguidos. Energía 0 para momentos íntimos o serios, 3 para la revelación. Nada de colchones lentos y melancólicos de fondo.

La música acompaña, no compite: la voz siempre es la protagonista. El nivel está en `mix(under=-16.5)` y no se sube; en las pausas la música debe quedar unos 18 a 21 dB por debajo de la voz.

## Revisión antes de entregar
Primeros 3 segundos: mirar los cuadros 0, 0,5, 1,5 y 3 s. Desde el cuadro 0 debe verse el dibujo principal ya completo (no trazándose ni entrando) y un título grande de 6 palabras como máximo que se entienda sin sonido. Algo importante se mueve antes del segundo 1 y la imagen cambia de forma clara al menos cada 3 s hasta el segundo 10. Si el cuadro 0 se ve vacío, se rehace.

Mirar 2 cuadros por escena: textos completos, sin encimarse, dibujo correcto. Volumen total cerca de -14 LUFS. Duración entre 60 y 85 s. Comparar cada cifra del guion con su fuente.

## TikTok (lo sube Luis a mano desde TikTok Studio)
Luis lo pidió el 29 dic 2026. TikTok no está en Buffer: no hay que programarlo ahí. Para cada video nuevo se escribe `guiones/<nombre>.tiktok.txt` y su contenido se incluye en el resumen a Luis, en un bloque de código para copiar, justo después de los textos de YouTube y Facebook:
- **Texto:** gancho en la primera línea (máximo 80 caracteres), 1 frase que dé curiosidad sin contar la respuesta, una pregunta fácil, "Animación y voz hechas con ayuda de IA." y 4 o 5 hashtags (TikTok permite 5 como máximo).
- **Portada:** el segundo exacto del cuadro con el título más claro y completo, comprobado en los cuadros revisados.
- **Hora sugerida:** la misma del video en los otros canales.
- **Recordatorio:** activar "Contenido generado con IA". Una publicación programada no se puede editar: hay que borrarla y subirla otra vez.

Si el video queda en borrador, el texto se entrega igual, pero se le dice a Luis que no lo suba hasta aprobarlo.
