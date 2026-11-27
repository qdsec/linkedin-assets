# Shorts: historias del trabajo narradas

Pipeline para videos verticales (1080x1920, 62-90 s) para TikTok y YouTube Shorts.

## Uso

```bash
bash shorts/setup.sh                       # sherpa-onnx 1.12.x + voz Piper es_MX-claude-high
python3 shorts/pipeline/make_video.py shorts/scripts/<id>.json shorts/videos/<id>.mp4
```

El formato del guion está documentado al inicio de `pipeline/make_video.py`.
Cada línea de `lines` puede llevar un emoji de escena: `{"text": "...", "e": "✈️"}`.
Para usar tu voz real en una línea: `{"text": "...", "audio": "shorts/voz-luis/archivo.m4a"}`.

## Carpetas

- `queue/` — ideas que Luis deja (un .md por historia: enlace o texto pegado). La tarea las usa primero.
- `scripts/` — guiones JSON publicados.
- `videos/` — MP4 servidos vía raw.githubusercontent.com para Buffer.
- `state.json` — series en curso (parte siguiente) y temas ya usados.
- `voz-luis/` — grabaciones propias opcionales.

## Formato del canal

1. Gancho (0-3 s): la tarjeta del post + una frase que plantea el conflicto.
2. Historia contada con palabras propias, en español neutro, con escenas (emoji) que cambian cada 4-8 s.
3. Cierre de cada parte con suspenso + "Parte N mañana".
4. Última parte: **"Mi lectura"** — 3 a 5 frases de análisis propio (qué hizo mal el jefe, qué dice la buena gestión, qué harías tú) + pregunta para comentar.
