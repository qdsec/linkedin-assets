#!/usr/bin/env bash
# Instala lo necesario para generar videos (idempotente).
set -euo pipefail
VOICES_DIR="${VOICES_DIR:-/home/claude/voices}"
VOICE="${1:-es_MX-claude-high}"
python3 -c "import sherpa_onnx, sys; sys.exit(0 if sherpa_onnx.__version__.startswith('1.12') else 1)" 2>/dev/null \
  || pip install --break-system-packages -q "sherpa-onnx<1.13"   # 2.x rompe el frontend espeak de Piper
python3 -c "import numpy, PIL" 2>/dev/null || pip install --break-system-packages -q numpy pillow
mkdir -p "$VOICES_DIR"
if [ ! -f "$VOICES_DIR/vits-piper-$VOICE/$VOICE.onnx" ]; then
  curl -sSL --retry 3 -m 600 -o "/tmp/$VOICE.tar.bz2" \
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-$VOICE.tar.bz2"
  tar xjf "/tmp/$VOICE.tar.bz2" -C "$VOICES_DIR"
fi
command -v ffmpeg >/dev/null || { echo "Falta ffmpeg"; exit 1; }
echo "OK: voz $VOICE en $VOICES_DIR"
