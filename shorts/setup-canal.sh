#!/usr/bin/env bash
# Prepara el entorno para los videos de "Lo que NADIE te explicó" (idempotente).
set -u
if ! command -v fluidsynth >/dev/null || [ ! -f /usr/share/sounds/sf2/FluidR3_GM.sf2 ]; then
  apt-get install -y -qq fluidsynth fluid-soundfont-gm >/dev/null 2>&1 || { apt-get update -qq >/dev/null 2>&1; apt-get install -y -qq fluidsynth fluid-soundfont-gm >/dev/null 2>&1; }
fi
python3 -c "import cairocffi, cv2, mido, numpy, PIL, shapely" 2>/dev/null || pip install --break-system-packages -q cairocffi opencv-python-headless mido numpy pillow shapely
ok=1
command -v ffmpeg >/dev/null || { echo "Falta ffmpeg"; ok=0; }
[ -f /usr/share/sounds/sf2/FluidR3_GM.sf2 ] || { echo "Falta FluidR3_GM.sf2 (música)"; ok=0; }
fc-list | grep -qi montserrat || { echo "Falta la fuente Montserrat"; ok=0; }
python3 -c "import cairocffi, cv2, mido" || ok=0
[ $ok = 1 ] && echo "OK: entorno listo" || exit 1
