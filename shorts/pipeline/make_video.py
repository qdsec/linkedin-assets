#!/usr/bin/env python3
"""
Genera un Short/TikTok vertical (1080x1920) a partir de un guion JSON.

Uso:
  python3 make_video.py guion.json salida.mp4 [--voices DIR] [--keep]

Formato del guion (JSON):
{
  "id": "2026-11-28-tarifa-p1",
  "series": "La regla del jefe",          # nombre de la serie (aparece en la insignia)
  "part": 1, "parts": 2,                   # parte actual y total (parts=1 si es historia única)
  "theme": "noche",                        # noche | oficina | drama | misterio (paleta de colores)
  "card": {                                # tarjeta del post que se ve al inicio
    "community": "r/MaliciousCompliance",
    "title": "Mi jefe exigió 'la tarifa más baja posible'. Se la di.",
    "meta": "4,1 mil votos · historia real"
  },
  "lines": [                               # narración, una frase por elemento
    "La primera frase es el gancho y se lee con la tarjeta en pantalla.",
    "...",
    {"text": "Frase con voz propia", "audio": "luis_opinion.wav"}  # opcional: audio grabado por ti
  ],
  "cta": "¿Qué habrías hecho tú? La parte 2, mañana.",
  "endcard": "PARTE 2 MAÑANA",             # texto grande del cierre (opcional)
  "voice": "es_MX-claude-high",            # carpeta vits-piper-<voice> dentro de --voices
  "speed": 1.08,                           # 1.0 normal; 1.05-1.12 suena más dinámico
  "music": true                            # fondo musical generado (sin derechos de autor)
}
"""
import argparse, json, math, os, re, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
SR = 44100
FONT_DIR = "/usr/share/fonts/opentype/inter"
SUB_FONT = "Montserrat Black"

THEMES = {
    "noche":    {"c": ["0x1b1f4d", "0x4a2a8c", "0x0e5a7a", "0x2c1a5e"], "accent": (255, 214, 10), "accent_ass": "&H000AD6FF"},
    "oficina":  {"c": ["0x0b2239", "0x104a5c", "0x1f2a44", "0x0c3a4f"], "accent": (0, 230, 160), "accent_ass": "&H00A0E600"},
    "drama":    {"c": ["0x2a0a18", "0x5c1630", "0x2b0f3d", "0x40101f"], "accent": (255, 120, 90), "accent_ass": "&H005A78FF"},
    "misterio": {"c": ["0x05141a", "0x0d3b3b", "0x1b1035", "0x08252b"], "accent": (120, 220, 255), "accent_ass": "&H00FFDC78"},
}


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"Falló: {' '.join(cmd[:4])}...")
    return r.stdout


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


# ---------------------------------------------------------------- TTS
def normalize_text(t):
    t = t.replace("“", '"').replace("”", '"').replace("’", "'")
    t = re.sub(r"\s+", " ", t).strip()
    return t


def tts_lines(lines, voice_dir, speed, tmp):
    import sherpa_onnx
    name = os.path.basename(voice_dir).replace("vits-piper-", "")
    cfg = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            vits=sherpa_onnx.OfflineTtsVitsModelConfig(
                model=os.path.join(voice_dir, f"{name}.onnx"),
                tokens=os.path.join(voice_dir, "tokens.txt"),
                data_dir=os.path.join(voice_dir, "espeak-ng-data"),
                noise_scale=0.6, noise_scale_w=0.75, length_scale=1.0,
            ),
            num_threads=max(1, os.cpu_count() or 1),
        ),
        max_num_sentences=1,
    )
    tts = sherpa_onnx.OfflineTts(cfg)
    clips = []
    for i, item in enumerate(lines):
        text = normalize_text(item["text"])
        if item.get("audio"):
            # audio grabado por el usuario: se convierte a mono 44.1k
            out = os.path.join(tmp, f"l{i}.wav")
            run(["ffmpeg", "-y", "-i", item["audio"], "-ac", "1", "-ar", str(SR), out])
            with wave.open(out) as w:
                a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        else:
            g = tts.generate(text, sid=0, speed=speed)
            a = np.array(g.samples, dtype=np.float32)
            if g.sample_rate != SR:
                n = int(len(a) * SR / g.sample_rate)
                a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
        a = trim_silence(a)
        clips.append((text, a))
    return clips


def trim_silence(a, thr=0.01):
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx) == 0:
        return a
    s = max(0, idx[0] - int(0.02 * SR)); e = min(len(a), idx[-1] + int(0.05 * SR))
    return a[s:e]


def pause_after(text):
    if text.endswith(("?", "!", "...", "…")):
        return 0.38
    if text.endswith("."):
        return 0.28
    return 0.14


# ---------------------------------------------------------------- timings
def word_timings(text, start, dur):
    words = text.split()
    weights = []
    for w in words:
        core = re.sub(r"[^\wáéíóúüñÁÉÍÓÚÜÑ0-9]", "", w)
        wt = max(2, len(core)) + 1.0
        if re.search(r"[,;:]$", w):
            wt += 2.5
        if re.search(r"[.!?…]$", w):
            wt += 3.5
        if re.search(r"\d", core):
            wt += len(core) * 1.5  # los números se leen más largo
        weights.append(wt)
    tot = sum(weights)
    out, t = [], start
    for w, wt in zip(words, weights):
        d = dur * wt / tot
        out.append((w, t, t + d))
        t += d
    return out


def group_words(words, max_chars=16, max_words=3):
    groups, cur = [], []
    for w in words:
        txt = " ".join(x[0] for x in cur + [w])
        if cur and (len(txt) > max_chars or len(cur) >= max_words):
            groups.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.!?…,;:]$", w[0]):
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    return groups


def ass_time(t):
    t = max(0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def ass_escape(s):
    return s.replace("{", "(").replace("}", ")").replace("\\", "/")


def build_ass(groups, accent_ass, path):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{SUB_FONT},118,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,9,4,5,70,70,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for gi, g in enumerate(groups):
        g_start, g_end = g[0][1], g[-1][2]
        nxt = groups[gi + 1][0][1] if gi + 1 < len(groups) else g_end + 0.4
        for k, (w, ws, we) in enumerate(g):
            parts = []
            for j, (w2, _, _) in enumerate(g):
                t = ass_escape(w2.upper())
                if j == k:
                    parts.append(f"{{\\c{accent_ass}}}{t}{{\\c&H00FFFFFF&}}")
                else:
                    parts.append(t)
            pop = "{\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}" if k == 0 else ""
            end = we if k < len(g) - 1 else min(g_end + 0.25, nxt)
            ev.append(f"Dialogue: 0,{ass_time(ws)},{ass_time(end)},Cap,,0,0,0,,{{\\pos({W//2},{int(H*0.62)})}}{pop}{' '.join(parts)}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "\n".join(ev) + "\n")


# ---------------------------------------------------------------- imágenes
def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def make_card(card, accent, path):
    cw = 940
    f_comm, f_meta = font("Inter-Bold.otf", 38), font("Inter-Medium.otf", 32)
    f_title = font("Inter-ExtraBold.otf", 58)
    tmp = Image.new("RGBA", (10, 10)); d = ImageDraw.Draw(tmp)
    tl = wrap(d, card["title"], f_title, cw - 96)
    ch = 48 + 72 + 28 + len(tl) * 72 + 32 + 48 + 40
    img = Image.new("RGBA", (cw + 60, ch + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([30, 40, 30 + cw, 40 + ch], 44, fill=(0, 0, 0, 150))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img)
    x0, y0 = 30, 30
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], 44, fill=(255, 255, 255, 255))
    # avatar genérico + comunidad
    ax, ay = x0 + 48, y0 + 48
    d.ellipse([ax, ay, ax + 72, ay + 72], fill=accent + (255,))
    d.text((ax + 36, ay + 36), "r/", font=font("Inter-Black.otf", 34), fill=(20, 20, 30), anchor="mm")
    d.text((ax + 96, ay + 4), card.get("community", ""), font=f_comm, fill=(20, 20, 30))
    d.text((ax + 96, ay + 46), card.get("meta", "historia real"), font=f_meta, fill=(110, 110, 125))
    y = ay + 72 + 28
    for line in tl:
        d.text((x0 + 48, y), line, font=f_title, fill=(15, 15, 25)); y += 72
    y += 32
    d.text((x0 + 48, y), "▲  Leer historia completa", font=f_meta, fill=(110, 110, 125))
    img.save(path)
    return img.size


def make_overlay(series, part, parts, accent, path):
    """Capa fija: insignia de serie/parte arriba."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if parts > 1:
        txt = f"PARTE {part}/{parts}"
        f = font("Inter-Black.otf", 46)
        tw = d.textlength(txt, font=f)
        x, y = (W - tw) / 2 - 34, 150
        d.rounded_rectangle([x, y, x + tw + 68, y + 84], 42, fill=accent + (255,))
        d.text((W / 2, y + 42), txt, font=f, fill=(15, 15, 25), anchor="mm")
        if series:
            d.text((W / 2, y + 128), series.upper(), font=font("Inter-Bold.otf", 36), fill=(255, 255, 255, 220), anchor="mm")
    img.save(path)


def make_endcard(text, accent, path):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font("Inter-Black.otf", 92)
    lines = wrap(d, text.upper(), f, W - 160)
    y = int(H * 0.30)
    for ln in lines:
        d.text((W / 2, y), ln, font=f, fill=accent + (255,), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, 255)); y += 110
    d.text((W / 2, y + 40), "Sígueme para no perdértela", font=font("Inter-Bold.otf", 50), fill=(255, 255, 255, 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 255))
    img.save(path)


def make_emoji(ch, path, size=360):
    f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox()).resize((size, size), Image.LANCZOS)
    glow = Image.new("RGBA", (size + 120, size + 120), (0, 0, 0, 0))
    sh = Image.new("RGBA", glow.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 120), (60, 70), im)
    glow = Image.alpha_composite(glow, sh.filter(ImageFilter.GaussianBlur(22)))
    glow.alpha_composite(im, (60, 60))
    glow.save(path)
    return glow.size


# ---------------------------------------------------------------- música
def make_music(dur, path, seed=0):
    """Pad ambiental sencillo generado aquí (libre de derechos)."""
    rng = np.random.default_rng(seed)
    roots = [[57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65], [52, 55, 59, 64]]  # Am7 Fmaj7 G Em
    rng.shuffle(roots)
    n = int(dur * SR); t = np.arange(n) / SR
    out = np.zeros(n, dtype=np.float32)
    seg = 4.0
    for i in range(int(math.ceil(dur / seg))):
        chord = roots[i % len(roots)]
        s, e = int(i * seg * SR), min(n, int((i + 1) * seg * SR + 0.5 * SR))
        tt = t[s:e] - i * seg
        env = np.minimum(1, tt / 0.8) * np.minimum(1, np.maximum(0, (seg + 0.5 - tt)) / 0.8)
        for m in chord:
            f = 440 * 2 ** ((m - 69) / 12)
            v = np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2.003 * tt) + 0.15 * np.sin(2 * np.pi * f * 0.5 * tt)
            out[s:e] += (v * env * 0.06).astype(np.float32)
    # pulso suave tipo "lofi"
    beat = 60 / 84
    for k in range(int(dur / beat)):
        s = int(k * beat * SR); L = int(0.12 * SR)
        if s + L < n:
            tt = np.arange(L) / SR
            out[s:s + L] += (np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 30) * (0.18 if k % 2 == 0 else 0.08)).astype(np.float32)
    out /= max(1e-6, np.abs(out).max())
    write_wav(path, out * 0.8)


def write_wav(path, a):
    a = np.clip(a, -1, 1)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("out")
    ap.add_argument("--voices", default=os.environ.get("VOICES_DIR", "/home/claude/voices"))
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()

    S = json.load(open(a.script, encoding="utf-8"))
    th = THEMES.get(S.get("theme", "noche"), THEMES["noche"])
    accent = th["accent"]
    lines = [x if isinstance(x, dict) else {"text": x} for x in S["lines"]]
    if S.get("cta"):
        lines.append({"text": S["cta"], "cta": True})
    voice_dir = os.path.join(a.voices, "vits-piper-" + S.get("voice", "es_MX-claude-high"))
    tmp = tempfile.mkdtemp(prefix="short_")

    # 1) voz
    clips = tts_lines(lines, voice_dir, float(S.get("speed", 1.08)), tmp)
    lead = 0.25
    parts, words, t = [np.zeros(int(lead * SR), np.float32)], [], lead
    line_spans = []
    for (text, au), meta in zip(clips, lines):
        d = len(au) / SR
        line_spans.append((t, t + d, meta))
        words += word_timings(text, t, d)
        gap = pause_after(text)
        parts += [au, np.zeros(int(gap * SR), np.float32)]
        t += d + gap
    voice = np.concatenate(parts)
    tail = 1.6 if S.get("endcard") else 0.6
    voice = np.concatenate([voice, np.zeros(int(tail * SR), np.float32)])
    dur = len(voice) / SR
    write_wav(os.path.join(tmp, "voice.wav"), voice / max(1e-6, np.abs(voice).max()) * 0.95)

    hook_end = line_spans[0][1] + 0.35
    cta_start = line_spans[-1][0] if lines[-1].get("cta") else dur

    # 2) subtítulos (la primera frase se lee con la tarjeta; no lleva subtítulo)
    first_n = len(clips[0][0].split())
    build_ass(group_words(words[first_n:]), th["accent_ass"], os.path.join(tmp, "subs.ass"))

    # 3) imágenes
    cw, chh = make_card(S["card"], accent, os.path.join(tmp, "card.png"))
    make_overlay(S.get("series", ""), int(S.get("part", 1)), int(S.get("parts", 1)), accent, os.path.join(tmp, "overlay.png"))
    make_endcard(S.get("endcard") or "", accent, os.path.join(tmp, "end.png"))
    if S.get("music", True):
        make_music(dur, os.path.join(tmp, "music.wav"), seed=hash(S.get("id", "x")) % 1000)

    # 4) render
    c = th["c"]
    bg = (f"gradients=s={W}x{H}:r={FPS}:d={dur:.2f}:c0={c[0]}:c1={c[1]}:c2={c[2]}:c3={c[3]}"
          f":nb_colors=4:speed=0.012:type=radial")
    cx, cy = (W - cw) // 2, int(H * 0.40 - chh / 2)
    fc = [
        f"[0:v]format=yuv420p,vignette=PI/6[bg]",
        f"[bg][1:v]overlay=0:0[b1]",
        # tarjeta: entra con zoom suave, sale con fundido al terminar el gancho
        f"[2:v]format=rgba,fade=t=out:st={hook_end-0.25:.2f}:d=0.3:alpha=1[card]",
        f"[b1][card]overlay=x={cx}:y='{cy}+max(0,40-t*160)':enable='lte(t,{hook_end+0.1:.2f})'[b2]",
        f"[b2]ass={os.path.join(tmp, 'subs.ass')}:fontsdir=/usr/share/fonts[b3]",
        # barra de progreso arriba
        f"[b3]drawbox=x=0:y=0:w=iw:h=14:color=white@0.18:t=fill,drawbox=x=0:y=0:w='iw*t/{dur:.2f}':h=14:color=0x{accent[0]:02x}{accent[1]:02x}{accent[2]:02x}@1:t=fill[b4]",
    ]
    last = "b4"
    inputs = ["-f", "lavfi", "-i", bg, "-loop", "1", "-i", os.path.join(tmp, "overlay.png"),
              "-loop", "1", "-i", os.path.join(tmp, "card.png")]
    idx = 3
    if S.get("endcard"):
        inputs += ["-loop", "1", "-i", os.path.join(tmp, "end.png")]
        fc.append(f"[{idx}:v]format=rgba,fade=t=in:st={cta_start:.2f}:d=0.4:alpha=1[end]")
        fc.append(f"[{last}][end]overlay=0:0:enable='gte(t,{cta_start:.2f})'[b5]")
        last = "b5"; idx += 1
    # emojis por escena: cada línea puede traer "e"; se mantiene hasta que cambie
    scenes, cur = [], None
    for (ls, le, meta) in line_spans:
        e = meta.get("e")
        if e and (cur is None or cur[0] != e):
            if cur: scenes.append(cur)
            cur = [e, ls, le]
        elif cur and (e is None or e == cur[0]) and not meta.get("cta"):
            cur[2] = le
        elif meta.get("cta") and cur:
            scenes.append(cur); cur = None
    if cur: scenes.append(cur)
    for k, (e, s0, s1) in enumerate(scenes):
        s0 = max(s0, hook_end)
        if s1 - s0 < 0.6: continue
        ew, eh = make_emoji(e, os.path.join(tmp, f"e{k}.png"))
        inputs += ["-loop", "1", "-i", os.path.join(tmp, f"e{k}.png")]
        fc.append(f"[{idx}:v]format=rgba,fade=t=in:st={s0:.2f}:d=0.18:alpha=1,fade=t=out:st={s1-0.15:.2f}:d=0.15:alpha=1[em{k}]")
        fc.append(f"[{last}][em{k}]overlay=x={(W-ew)//2}:y='{int(H*0.40-eh/2)}+8*sin(2*PI*(t-{s0:.2f})/2.2)':enable='between(t,{s0:.2f},{s1:.2f})'[x{k}]")
        last = f"x{k}"; idx += 1
    inputs += ["-i", os.path.join(tmp, "voice.wav")]
    vi = idx; idx += 1
    fc.append(f"[{vi}:a]highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,"
              f"equalizer=f=3500:t=q:w=1.2:g=2.5,aresample={SR}[vo]")
    if S.get("music", True):
        inputs += ["-i", os.path.join(tmp, "music.wav")]
        fc.append(f"[{idx}:a]lowpass=f=4000,volume=0.11,afade=t=out:st={max(0,dur-1.5):.2f}:d=1.5[mu]")
        fc.append(f"[vo][mu]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    else:
        fc.append(f"[vo]loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "[aout]",
           "-t", f"{dur:.2f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", "4M", "-bufsize", "8M",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", str(SR), "-movflags", "+faststart", a.out]
    run(cmd)
    info = {"out": a.out, "duration": round(dur, 2), "hook_end": round(hook_end, 2), "tmp": tmp}
    print(json.dumps(info, ensure_ascii=False))
    if not a.keep:
        subprocess.run(["rm", "-rf", tmp])


if __name__ == "__main__":
    main()
