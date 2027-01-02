#!/usr/bin/env python3
"""¿Por qué El Niño golpea tanto a Manabí? Estilo mapa y maqueta de papel recortado.
Uso: python3 explainer_nino.py salida.mp4 [--voice voz/el-nino.mp3] [--stills t1,t2 | --stills auto]"""
import math, os, subprocess, sys, tempfile, json
import numpy as np, cv2, cairocffi as cairo
sys.path.insert(0, os.path.dirname(__file__))
import make_video as mv
import music as mus
from explainer_semaforo import recorded_voice, ease, lerp, rrect
W, H, FPS, SR = 1080, 1920, 30, 44100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ND = ROOT + "/nino/"; META = json.load(open(ND + "meta.json"))
BRAND = "Lo que NADIE te explicó"
TEXTS = [p.strip() for p in open(ROOT + "/guiones/el-nino.txt").read().split("\n\n") if p.strip()]
SC = ["hook", "normal", "cold", "nino", "temp", "evap", "dique", "drought", "until", "advice", "cta"]
hexc = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
CREAM, NAVY, YEL, RED, WHITE = map(hexc, ("#FFF6E0", "#17223B", "#FFD60A", "#C9302C", "#FFFFFF"))
WARM = [hexc(c) for c in ("#F4B942", "#F28C38", "#E8552F", "#C9302C")]
COLDS = [hexc(c) for c in ("#2AA0B4", "#1A869E", "#136F88", "#0E5C73")]
SKY, SKY2 = hexc("#DDEBE3"), hexc("#A9BFC4")
GREENS = [hexc(c) for c in ("#A9C27A", "#7FA05A", "#5E8148")]
PI2 = 2 * math.pi
MUSIC_SEED = 23; MOOD = "intriga"
ENERGY = dict(hook=2, normal=1, cold=0, nino=2, temp=3, evap=2, dique=3, drought=1, until=1, advice=0, cta=1)
HITS = [("temp", "seis"), ("dique", "efecto")]    # (escena, palabra): golpe musical
NOTES = []      # (escena, palabra, desfase, nota MIDI, duración, instrumento GM, fuerza): notas de ejemplo
POST = None; OVER = None; BRAND_ON = True


def font(ctx, size, face="Montserrat Black"):
    ctx.select_font_face(face, 0, 0); ctx.set_font_size(size)


def shadowed(ctx, path, col, a=1.0, d=9):
    """Recorte de papel: sombra suave + relleno."""
    for k in (1.5, 1.0, 0.5):
        ctx.save(); ctx.translate(0, d * k); path(); ctx.set_source_rgba(0.02, 0.13, 0.17, 0.13 * a); ctx.fill(); ctx.restore()
    path(); ctx.set_source_rgba(*col, a); ctx.fill()


def label(ctx, x, y, t, size=44, bg=NAVY, fg=WHITE, a=1.0, anchor="c"):
    if a <= 0.01: return
    lines = t.split("|"); font(ctx, size)
    ws = [ctx.text_extents(l)[4] for l in lines]; w = max(ws) + size * 1.1; h = size * (1.2 * len(lines) + 0.65)
    s = 0.7 + 0.3 * min(1, a) if a < 1 else 1
    if anchor == "l": x += w / 2
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    shadowed(ctx, lambda: rrect(ctx, -w / 2, -h / 2, w, h, 16), bg, a)
    for i, l in enumerate(lines):
        ctx.set_source_rgba(*(fg if i == 0 or len(lines) == 1 else YEL), a); font(ctx, size)
        ctx.move_to(-ws[i] / 2, -h / 2 + size * (1.2 * i + 1.17)); ctx.show_text(l)
    ctx.restore()


def big(ctx, x, y, t, size, col=WHITE, a=1.0, out=NAVY):
    if a <= 0.01: return
    font(ctx, size); e = ctx.text_extents(t); ctx.move_to(x - e[4] / 2, y); ctx.text_path(t)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_source_rgba(*out, a); ctx.set_line_width(size * 0.2); ctx.stroke_preserve(); ctx.set_source_rgba(*col, a); ctx.fill()


def arrow(ctx, x, y, L, ang=0.0, col=CREAM, a=1.0, th=30):
    if a <= 0.01 or L < 8: return
    def p():
        hd = min(66, L * 0.6)
        ctx.new_path(); ctx.move_to(0, -th / 2); ctx.line_to(L - hd, -th / 2); ctx.line_to(L - hd, -th * 1.35); ctx.line_to(L, 0)
        ctx.line_to(L - hd, th * 1.35); ctx.line_to(L - hd, th / 2); ctx.line_to(0, th / 2); ctx.close_path()
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang); shadowed(ctx, p, col, a, 7); ctx.restore()


def cloud(ctx, x, y, s, col=WHITE, a=1.0):
    if a <= 0.01 or s <= 0.02: return
    def p():
        ctx.new_path()
        for (cx, cy, r) in ((-78, -4, 46), (-28, -44, 58), (40, -34, 52), (84, 2, 42)):
            ctx.new_sub_path(); ctx.arc(cx, cy, r, 0, PI2)
        rrect(ctx, -122, -14, 246, 52, 26)
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); shadowed(ctx, p, col, a, 10); ctx.restore()


def rain(ctx, x, y, w, h, t, a=1.0, n=14, col=(0.75, 0.91, 0.96), lw=9, seed=0):
    if a <= 0.01: return
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_width(lw)
    for i in range(n):
        r = (i + .5 * math.sin(i * 7.3)) / n; ph = (t * 1.35 + abs(math.sin(i * 12.9898 + seed * 4.1)) * 43.7) % 1
        px = x - w / 2 + r * w - ph * h * 0.22; py = y + ph * h
        ctx.set_source_rgba(*col, a * min(1, ph * 6) * min(1, (1 - ph) * 5)); ctx.move_to(px, py); ctx.line_to(px - 9, py + 40); ctx.stroke()


def blob(ctx, cx, cy, rx, ry, t, a=1.0, cols=WARM):
    """Mancha de agua caliente en capas de papel."""
    for i, c in enumerate(cols):
        f = 1 - i * 0.2
        def p():
            ctx.new_path()
            for k in range(73):
                th = k / 72 * PI2; w = 1 + 0.05 * math.sin(3 * th + t * 0.9 + i) + 0.04 * math.sin(5 * th - t * 0.7 + 2 * i)
                sx, sy = math.cos(th), math.sin(th)
                (ctx.move_to if k == 0 else ctx.line_to)(cx + rx * f * w * math.copysign(abs(sx) ** 0.8, sx), cy + ry * f * w * math.copysign(abs(sy) ** 0.9, sy))
            ctx.close_path()
        shadowed(ctx, p, c, a, 6)


IMG = {}
def img(n):
    if n not in IMG: IMG[n] = cairo.ImageSurface.create_from_png(ND + n + ".png")
    return IMG[n]


def world(ctx, name, cam, between):
    cx, cy, z = cam; ctx.set_source_rgb(*COLDS[3]); ctx.paint()
    ctx.save(); ctx.translate(540, 960); ctx.scale(z, z); ctx.translate(-cx, -cy)
    for k in ("ocean", "land"):
        ctx.set_source_surface(img(f"{name}_{k}")); ctx.get_source().set_filter(cairo.FILTER_BILINEAR); ctx.paint()
        if k == "ocean" and between: between()
    ctx.restore()
    return lambda p: (540 + (p[0] - cx) * z, 960 + (p[1] - cy) * z)


def pin(ctx, x, y, t, a=1.0):
    if a <= 0.01: return
    r = (t * 0.8) % 1; ctx.new_path(); ctx.arc(x, y, 18 + 60 * r, 0, PI2); ctx.set_source_rgba(*RED, a * (1 - r)); ctx.set_line_width(8); ctx.stroke()
    ctx.arc(x, y, 20, 0, PI2); ctx.set_source_rgba(1, 1, 1, a); ctx.fill(); ctx.arc(x, y, 13, 0, PI2); ctx.set_source_rgba(*RED, a); ctx.fill()


def wavy(ctx, y, amp, t, k=1.0, x1=W, bottom=H + 10, x0=-10, sp=1.0):
    ctx.new_path(); ctx.move_to(x0, bottom)
    for x in range(int(x0), int(x1) + 12, 12): ctx.line_to(x, y + amp * math.sin(x * 0.012 * k + t * sp) + amp * 0.4 * math.sin(x * 0.027 * k - t * 1.3 * sp))
    ctx.line_to(x1, bottom); ctx.close_path()


def poly(ctx, pts):
    ctx.new_path()
    for i, p in enumerate(pts): (ctx.move_to if i == 0 else ctx.line_to)(*p)
    ctx.close_path()


def smooth(ctx, pts, bottom=H + 10):
    ctx.new_path(); ctx.move_to(pts[0][0], bottom); ctx.line_to(*pts[0])
    for a, b in zip(pts, pts[1:]):
        m = (a[0] + b[0]) / 2; ctx.curve_to(m, a[1], m, b[1], b[0], b[1])
    ctx.line_to(pts[-1][0], bottom); ctx.close_path()


def house(ctx, x, y, s=1.0, c=CREAM, roof=RED):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    shadowed(ctx, lambda: ctx.rectangle(-52, -84, 104, 90), c, 1, 6)
    shadowed(ctx, lambda: poly(ctx, [(-70, -78), (0, -140), (70, -78)]), roof, 1, 5)
    ctx.set_source_rgb(*NAVY); ctx.rectangle(-36, -60, 26, 28); ctx.rectangle(10, -60, 26, 64); ctx.fill(); ctx.restore()


def palm(ctx, x, y, s, t):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.set_source_rgb(0.55, 0.38, 0.22); ctx.set_line_width(16); ctx.set_line_cap(1); ctx.new_path(); ctx.move_to(0, 6); ctx.curve_to(4, -60, 20, -110, 34, -160); ctx.stroke()
    for k in range(6):
        an = -2.9 + k * 0.56 + 0.06 * math.sin(t * 1.5 + k)
        def p():
            ctx.new_path(); ex, ey = 34 + 92 * math.cos(an), -160 + 70 * math.sin(an) + 26
            ctx.move_to(34, -160); ctx.curve_to(34 + 46 * math.cos(an) - 8, -176 + 52 * math.sin(an), ex, ey - 26, ex, ey); ctx.curve_to(ex - 10, ey - 8, 34 + 40 * math.cos(an), -148 + 40 * math.sin(an), 34, -160)
        shadowed(ctx, p, GREENS[1 + k % 2], 1, 4)
    ctx.restore()


COAST = [(560, 1290), (640, 1200), (760, 1165), (900, 1130), (1090, 1090)]
def coast_scene(ctx, t, warm, gray):
    """Corte de papel: mar a la izquierda, Costa a la derecha. warm 0..1, gray 0..1 (cielo)."""
    s = [lerp(a, b, gray) for a, b in zip(SKY, SKY2)]; ctx.set_source_rgb(*s); ctx.paint()
    sun = 1 - gray
    if sun > 0.02:
        ctx.arc(210, 640, 84, 0, PI2); ctx.set_source_rgba(*YEL, sun); ctx.fill()
    shadowed(ctx, lambda: smooth(ctx, [(560, 1180), (720, 960), (860, 1010), (980, 900), (1100, 960)]), GREENS[0])
    shadowed(ctx, lambda: smooth(ctx, [(540, 1240), (680, 1100), (860, 1060), (1100, 1010)]), GREENS[1])
    def sea(i, y, amp, k, sp):
        col = [lerp(a, b, warm * (1, 1, 0, 0)[i]) for a, b in zip(COLDS[i], (WARM[2], WARM[1], WARM[0], COLDS[3])[i])]
        shadowed(ctx, lambda: wavy(ctx, y, amp, t + i, k, sp=sp), col)
    sea(0, 1210, 12, 1.0, 1.4); sea(1, 1310, 14, .8, 1.1); sea(2, 1430, 16, .7, .9)
    sea(3, 1580, 16, .6, .7)
    shadowed(ctx, lambda: smooth(ctx, [(400, 1930), (520, 1500)] + COAST), hexc("#D9B77A"))
    def grass():
        ctx.new_path(); ctx.move_to(600, 1262); ctx.curve_to(650, 1190, 700, 1170, 760, 1160); ctx.curve_to(840, 1135, 960, 1120, 1100, 1080)
        ctx.line_to(1100, 1190); ctx.curve_to(960, 1225, 860, 1235, 780, 1250); ctx.curve_to(720, 1262, 660, 1275, 600, 1262); ctx.close_path()
    shadowed(ctx, lambda: smooth(ctx, [(500, 1930), (640, 1600), (800, 1480), (1100, 1400)]), hexc("#B98B4E"))
    shadowed(ctx, grass, GREENS[2])
    palm(ctx, 715, 1192, .95, t); house(ctx, 855, 1160, .95); house(ctx, 985, 1130, .85, CREAM, WARM[1])


def vapor(ctx, t, a, n=6):
    if a <= .01: return
    ctx.set_line_cap(1); ctx.set_line_width(13)
    for i in range(n):
        ph = (t * .32 + i * .37) % 1; x = 90 + i * 460 / n; y = 1180 - ph * 420
        ctx.set_source_rgba(1, 1, 1, a * .9 * min(1, ph * 5) * (1 - ph)); ctx.new_path()
        for k in range(16):
            yy = y - k * 8; xx = x + ph * 170 + 16 * math.sin(k * .55 + t * 2.4 + i); (ctx.move_to if k == 0 else ctx.line_to)(xx, yy)
        ctx.stroke()


def ground(x):
    """Perfil del lecho del río (sube hacia la derecha)."""
    return float(np.interp(x, [0, 260, 420, 700, 900, 1090], [1640, 1600, 1500, 1420, 1270, 1010]))


def dique_scene(ctx, t, full, tide, back):
    ctx.set_source_rgb(*[lerp(a, b, .9) for a, b in zip(SKY, SKY2)]); ctx.paint()
    shadowed(ctx, lambda: smooth(ctx, [(-10, 1300), (300, 1220), (560, 1090), (800, 860), (960, 780), (1100, 640)]), GREENS[0])
    # orilla de atrás con casas
    bank = [(300, 1520), (430, 1385), (700, 1350), (830, 1230), (960, 1060), (1100, 880)]
    shadowed(ctx, lambda: smooth(ctx, bank), GREENS[1])
    house(ctx, 520, 1392, 1.0); house(ctx, 672, 1378, .95, CREAM, WARM[1]); palm(ctx, 420, 1410, .85, t)
    S = lerp(1480, 1392, tide); L = lerp(1500, 1340, back)
    def river():
        ctx.new_path(); ctx.move_to(180, H)
        for x in range(180, 1101, 10):
            g = ground(x); d = lerp(26, 62, full); y = min(g - d, L if x > 330 else lerp(S, L, max(0, (x - 180) / 150)))
            y += 4 * math.sin(x * .03 - t * 5)
            ctx.line_to(x, y)
        ctx.line_to(1100, H); ctx.close_path()
    shadowed(ctx, river, hexc("#B98B4E"))
    # corriente
    ctx.set_line_cap(1); ctx.set_line_width(7)
    for i in range(9):
        ph = (t * lerp(.25, .5, full) + i / 9) % 1; x = lerp(1080, 430, ph); d = lerp(26, 62, full); y = min(ground(x) - d, L) + 20 + (i % 3) * 9
        x2 = x - 46; y2 = min(ground(x2) - d, L) + 20 + (i % 3) * 9
        ctx.set_source_rgba(1, .95, .82, .75 * math.sin(ph * math.pi)); ctx.move_to(x, y); ctx.line_to(x2, y2); ctx.stroke()
    def bed():
        ctx.new_path(); ctx.move_to(-10, H + 5)
        for x in range(-10, 1101, 10): ctx.line_to(x, ground(max(0, x)) + 6)
        ctx.line_to(1100, H + 5); ctx.close_path()
    # mar
    for i, (dy, c) in enumerate(((0, COLDS[0]), (54, COLDS[1]), (120, COLDS[2]))):
        x1 = lerp(330, 400, tide) - i * 34
        def sea():
            ctx.new_path(); ctx.move_to(-10, H)
            for x in range(-10, int(x1), 10): ctx.line_to(x, S + dy + 11 * math.sin(x * .022 + t * 2 + i))
            ctx.curve_to(x1 + 20, S + dy, x1 + 46, S + dy + 60, x1 + 30, S + dy + 260); ctx.line_to(x1 + 30, H); ctx.close_path()
        shadowed(ctx, sea, c)
    shadowed(ctx, bed, hexc("#C49A5C"))
    shadowed(ctx, lambda: (ctx.new_path(), [ctx.line_to(x, ground(max(0, x)) + 70) for x in range(-10, 1101, 10)], ctx.line_to(1100, H + 5), ctx.line_to(-10, H + 5), ctx.close_path()), hexc("#9A7340"))


def thermo(ctx, x, y, f, a=1.0):
    if a <= .01: return
    ctx.save(); ctx.translate(x, y)
    def body(): rrect(ctx, -44, -330, 88, 420, 44); ctx.new_sub_path(); ctx.arc(0, 110, 78, 0, PI2)
    shadowed(ctx, body, CREAM, a, 12)
    ctx.set_source_rgba(.85, .8, .7, a); rrect(ctx, -20, -300, 40, 400, 20); ctx.fill()
    col = [lerp(p, q, f) for p, q in zip(COLDS[0], RED)]; ctx.set_source_rgba(*col, a); ctx.arc(0, 110, 56, 0, PI2); ctx.fill()
    h = lerp(90, 370, f); rrect(ctx, -20, 100 - h, 40, h, 20); ctx.fill()
    ctx.set_source_rgba(*NAVY, a); ctx.set_line_width(6)
    for k in range(7): ctx.move_to(28, -270 + k * 46); ctx.line_to(44, -270 + k * 46)
    ctx.stroke(); ctx.restore()


PX = META["pac"]["lon"]; PEQ = META["pac"]["eq"]
def pacific(ctx, t, f, cam):
    """f=0 agua caliente en Asia; f=1 agua caliente frente a Ecuador."""
    cx = lerp(300, 890, f); rx = lerp(290, 420, f)
    return world(ctx, "pac", cam, lambda: blob(ctx, cx, PEQ + 6, rx, lerp(135, 88, f), t))


def winds(ctx, S, t, strength):
    for i in range(3):
        for k in range(4):
            ph = (t * .16 * max(.15, strength) + k / 4 + i * .11) % 1; x = lerp(1190, 420, ph); a = min(1, ph * 6) * min(1, (1 - ph) * 5) * lerp(.25, 1, strength)
            p = S((x, PEQ - 95 + i * 95)); arrow(ctx, p[0], p[1], lerp(46, 118, strength), math.pi, CREAM, a, lerp(12, 24, strength))


def calendar(ctx, x, y, m, on, a, now=False):
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.scale(.8 + .2 * a, .8 + .2 * a)
    shadowed(ctx, lambda: rrect(ctx, -100, -120, 200, 240, 18), CREAM, a, 12)
    ctx.set_source_rgba(*(RED if on else COLDS[1]), a); rrect(ctx, -100, -120, 200, 66, 18); ctx.fill(); ctx.rectangle(-100, -80, 200, 26); ctx.fill()
    font(ctx, 62); e = ctx.text_extents(m); ctx.set_source_rgba(*NAVY, a); ctx.move_to(-e[4] / 2, 52); ctx.show_text(m); ctx.restore()


def scene(ctx, sc, p, t, w, T):
    """p: avance 0..1, t: segundos en la escena, w(palabra): segundo en que se dice, T: tiempo global."""
    q = lambda word, d=.45, off=-.1: ease((t - w(word) - off) / d)
    q0 = lambda s, d=.45: ease((t - s) / d)
    if sc in ("hook", "temp", "cta"):
        mx, my = META["ecu"]["manabi"]
        z = {"hook": lerp(1.0, 1.22, ease(p)), "temp": 1.05, "cta": lerp(1.15, 1.0, ease(p))}[sc]
        cam = (mx - (190 if sc != "temp" else 250) / z, my + 40, z)
        g = q0(0, 1.6) if sc == "hook" else 1
        S = world(ctx, "ecu", cam, lambda: blob(ctx, lerp(-380, 560, g), my + 10, 660, 330, T))
        x, y = S((mx, my))
        if sc == "hook":
            c = q("cielo", .8, -.5)
            for i, (dx, dy, s) in enumerate(((-250, -330, 1.25), (120, -260, 1.45), (-60, 330, 1.1), (190, 400, 1.0))):
                X = x + dx + (1 - c) * (-700 if i % 2 == 0 else 700); cloud(ctx, X, y + dy, s, a=c); rain(ctx, X, y + dy + 45 * s, 190 * s, 170, T, c, 9, seed=i)
            ti = 1 - q0(w("caliente") - .5, .3); big(ctx, 540, 1480, "¿POR QUÉ LLUEVE", 92, WHITE, ti); big(ctx, 540, 1590, "TANTO?", 120, YEL, ti)
            pin(ctx, x, y, t, q("manabí", .3)); label(ctx, x + 20, y + 96, "MANABÍ", 46, a=q("manabí", .3))
            label(ctx, 270, y + 150, "MAR MÁS|CALIENTE", 46, RED, a=q("caliente"))
        elif sc == "temp":
            pin(ctx, x, y, t); f = q("seis", .9, -.7); thermo(ctx, 270, 900, f, q0(.1))
            a = q("seis", .3); big(ctx, 640, 1330, "+6 °C", 210, YEL, a); label(ctx, 640, 1420, "SOBRE LO NORMAL", 44, RED, a=a)
            label(ctx, 640, 1520, "Inicios de diciembre de 2026", 30, NAVY, a=q("seis", .5, .3))
        else:
            for i, (dx, dy, s) in enumerate(((-230, -330, 1.2), (130, -280, 1.35))):
                X = x + dx + 18 * math.sin(T + i); cloud(ctx, X, y + dy, s); rain(ctx, X, y + dy + 50, 190 * s, 170, T, 1, 9, seed=i)
            pin(ctx, x, y, t); big(ctx, 540, 1390, "¿CÓMO ESTÁ", 96, WHITE, q0(.15)); big(ctx, 540, 1500, "TU CIUDAD?", 96, YEL, q0(.35))
    elif sc == "normal":
        k = ease((t - .6) / max(1.5, w("asia") - .6)); cam = (lerp(900, 690, k), PEQ + 40, lerp(1.0, .8, k))
        S = pacific(ctx, T, lerp(.55, 0, ease((t - .8) / max(1.5, w("asia") - .3))), cam); winds(ctx, S, T, 1)
        label(ctx, 540, 560, "AÑO NORMAL", 50, COLDS[1], a=q0(.05))
        a = S((250, PEQ)); label(ctx, a[0] + 20, a[1] - 250, "ASIA", 44, a=q("asia", .3)); e = S(META["pac"]["quito"]); label(ctx, min(e[0], 960) - 20, e[1] - 150, "ECUADOR", 36, a=q0(.3))
        # corte: nivel del mar
        h = q("tanto", .5)
        if h > .01:
            ctx.save(); ctx.translate(0, (1 - h) * 260); y0 = 1530
            shadowed(ctx, lambda: rrect(ctx, 70, y0 - 190, 940, 330, 24), CREAM, h, 12)
            ctx.save(); rrect(ctx, 70, y0 - 190, 940, 330, 24); ctx.clip(); r = q("medio", .9, -.8)
            for i, c in enumerate((WARM[2], COLDS[1], COLDS[3])):
                ctx.new_path(); ctx.move_to(70, y0 + 200)
                for x in range(70, 1021, 10): ctx.line_to(x, y0 + 12 + i * 44 - r * 92 * max(0, (1010 - x) / 940) ** 1.4 * (1 - i * .3) + 5 * math.sin(x * .02 + T * 2 + i))
                ctx.line_to(1010, y0 + 200); ctx.close_path(); ctx.set_source_rgb(*c); ctx.fill()
            ctx.restore(); font(ctx, 32); ctx.set_source_rgb(*WHITE); ctx.move_to(100, y0 + 112); ctx.show_text("ASIA"); ctx.move_to(812, y0 + 112); ctx.show_text("ECUADOR")
            ctx.restore(); label(ctx, 400, y0 - 128, "+ ½ METRO", 50, RED, a=q("medio", .3))
    elif sc in ("cold", "evap"):
        ev = sc == "evap"; gray = q("nubes", 1.2, -.6) if ev else .0; coast_scene(ctx, T, 1 if ev else 0, gray)
        if not ev:
            up = q("sube", .5)
            for i in range(3):
                ph = (t * .45 + i / 3) % 1; arrow(ctx, 110 + i * 125, 1650 - ph * 260, 150, -math.pi / 2, hexc("#BFE9F5"), up * min(1, ph * 5) * min(1, (1 - ph) * 4), 30)
            label(ctx, 250, 1700, "AGUA FRÍA", 50, hexc("#0A3F50"), a=up)
            for i in range(3):
                ph = (t * .3 + i / 3) % 1; arrow(ctx, 760 - ph * 560, 1010 + i * 30 - 120, 110, math.pi, CREAM, .9 * min(1, ph * 5) * min(1, (1 - ph) * 4) * (1 - q("evapora", .5)), 22)
            vapor(ctx, T, .45 * q("evapora"), 3); cloud(ctx, 800, 640, .75 * q("evapora", .6))
            label(ctx, 540, 830, "MENOS LLUVIA", 54, NAVY, a=q("llueve", .35))
        else:
            vapor(ctx, T, 1, 9); label(ctx, 270, 1500, "MAR CALIENTE", 46, RED, a=q0(.1)); label(ctx, 280, 1110, "MÁS VAPOR", 44, NAVY, a=q("evapora", .35) * (1 - q("nubes", .4)))
            for i, (x, y, s, d) in enumerate(((560, 690, 1.35, 0), (880, 620, 1.6, .25), (730, 540, 1.3, .5), (960, 740, 1.25, .7))):
                g = ease((t - w("sube,") - d) / 1.4); X = lerp(x - 260, x, g) + 10 * math.sin(T + i); v_ = lerp(1, .8, gray * (.5 + .16 * i)); cc = (v_, min(1, v_ + .03), min(1, v_ + .05)); cloud(ctx, X, y, s * g, cc, min(1, g * 2))
            rn = q("cae", .5); rain(ctx, 830, 760, 520, 430, T, rn, 30, (.2, .5, .66), 9)
            label(ctx, 740, 1650, "LLUVIA EN LA COSTA", 46, NAVY, a=q("costa", .35))
    elif sc == "nino":
        s = 1 - .92 * q("debilitan", 1.0, -.7); f = ease((t - w("agua") + .1) / 2.4); cam = (lerp(690, 800, f), PEQ + 40, lerp(.8, .92, f)); S = pacific(ctx, T, f, cam); winds(ctx, S, T, s)
        label(ctx, 540, 560, "CON EL NIÑO", 54, RED, a=q0(.05))
        label(ctx, 540, 1380, "VIENTOS DÉBILES", 46, a=q("debilitan", .35) * (1 - q("agua", .4)))
        for i in range(3):
            pp = S((520 + i * 190, PEQ + 6)); arrow(ctx, pp[0], pp[1], 130, 0, CREAM, ease((t - w("agua") - i * .3) / .4), 30)
        e = S(META["pac"]["quito"]); label(ctx, min(e[0], 940) - 40, e[1] - 170, "ECUADOR", 38, a=q0(.2)); label(ctx, 540, 1380, "EL CALOR REGRESA", 50, RED, a=q("regresa", .35))
    elif sc == "dique":
        full = q("ríos", 1.0, -.2); tide = q("marea", 1.4, -.6); back = ease((t - w("represa") + .6) / 2.4)
        dique_scene(ctx, T, full, tide, back)
        for i, (x, y, s) in enumerate(((300, 640, 1.2), (690, 600, 1.45), (930, 690, 1.1))): cloud(ctx, x + 14 * math.sin(T * .7 + i), y, s, (.82, .85, .88)); rain(ctx, x, y + 60, 230 * s, 420, T, .9, 11, (.25, .5, .64), 8, i)
        label(ctx, 800, 1660, "RÍO LLENO", 44, hexc("#7A5426"), a=q("llenos", .35)); label(ctx, 215, 1700, "MAREA ALTA", 44, COLDS[3], a=q("marea", .35))
        arrow(ctx, 70, lerp(1600, 1560, tide), 210, 0, CREAM, q("cuesta", .4) * (1 - .0 * back), 30)
        label(ctx, 540, 830, "EFECTO DIQUE", 72, RED, a=q("efecto", .35))
    elif sc == "drought":
        k = ease((t - .8) / 1.6); S = pacific(ctx, T, 1, (lerp(900, 690, k), PEQ + 40, lerp(1.0, .8, k)))
        e = S(META["pac"]["quito"]); cloud(ctx, min(e[0], 900) - 20, e[1] - 150, 1.1); rain(ctx, min(e[0], 900) - 20, e[1] - 100, 200, 190, T, 1, 10)
        label(ctx, min(e[0], 860), e[1] + 170, "SOBRA AGUA", 40, COLDS[3], a=q("sobra", .35))
        d = q("falta", .5); au = S(META["pac"]["aus"]); io = S(META["pac"]["indo"])
        for (x, y, r) in ((au[0] + 20, au[1] - 5, 62), (io[0] + 40, io[1] - 90, 48)):
            if d > .01:
                for j in range(12):
                    an = j * PI2 / 12 + T * .3; ctx.set_source_rgba(*WARM[1], d); ctx.set_line_width(11); ctx.move_to(x + r * 1.25 * math.cos(an), y + r * 1.25 * math.sin(an)); ctx.line_to(x + r * 1.65 * math.cos(an), y + r * 1.65 * math.sin(an)); ctx.stroke()
                shadowed(ctx, lambda: (ctx.new_path(), ctx.arc(x, y, r * d, 0, PI2)), YEL, d, 6)
        label(ctx, max(190, au[0]), au[1] + 190, "SEQUÍA", 50, WARM[2], a=q("sequía", .35)); label(ctx, 20, io[1] - 230, "INDONESIA", 36, a=q("indonesia", .3), anchor="l"); label(ctx, max(190, au[0]), au[1] + 275, "AUSTRALIA", 36, a=q("australia", .3))
    elif sc == "until":
        pacific(ctx, T, 1, (820, PEQ + 40, 1.0)); ctx.set_source_rgba(*COLDS[3], .55); ctx.paint(); big(ctx, 540, 700, "¿CUÁNDO TERMINA?", 84, WHITE, q0(.05))
        for i, m in enumerate(("DIC", "ENE", "FEB", "MAR")): calendar(ctx, 168 + i * 248, 960, m, True, ease((t - w("pronósticos") - i * .35) / .4))
        label(ctx, 540, 1230, "SEGUIRÍA FUERTE", 60, RED, a=q("fuerte", .35)); label(ctx, 540, 1340, "Pronóstico NOAA, 10 dic 2026", 32, a=q("fuerte", .5, .2))
    elif sc == "advice":
        ctx.set_source_rgb(*SKY2); ctx.paint()
        for i, (x, y, s) in enumerate(((220, 560, 1.3), (640, 520, 1.5), (960, 600, 1.2))): cloud(ctx, x + 14 * math.sin(T * .7 + i), y, s, (.88, .9, .92)); rain(ctx, x, y + 70, 260 * s, 760, T, .8, 16, (.25, .5, .64), 8, i)
        shadowed(ctx, lambda: smooth(ctx, [(-10, 1360), (250, 1250), (560, 1330), (820, 1230), (1100, 1300)]), GREENS[1]); m = q("revisa", .6, -.3)
        for i, (x, s, r) in enumerate(((150, 1.0, RED), (330, 1.15, WARM[1]), (520, 1.0, COLDS[1]), (720, 1.15, RED), (910, 1.0, WARM[1]))): house(ctx, x, 1450 + (i % 2) * 20, s * 1.25, CREAM, r)
        shadowed(ctx, lambda: smooth(ctx, [(-10, 1500), (300, 1470), (700, 1490), (1100, 1460)]), GREENS[2])
        if m > .01:
            ctx.save(); ctx.translate(540, 1080 + (1 - m) * 900); shadowed(ctx, lambda: rrect(ctx, -230, -400, 460, 860, 54), NAVY, 1, 16); ctx.set_source_rgb(*CREAM); rrect(ctx, -206, -372, 412, 804, 36); ctx.fill()
            ctx.set_source_rgb(*YEL); ctx.set_line_join(1); poly(ctx, [(0, -290), (115, -95), (-115, -95)]); ctx.fill_preserve(); ctx.set_line_width(26); ctx.stroke(); font(ctx, 150); ctx.set_source_rgb(*NAVY); e = ctx.text_extents("!"); ctx.move_to(-e[4] / 2, -105); ctx.show_text("!")
            for l, yy, s, c in (("AVISOS DEL", 20, 46, NAVY), ("INAMHI", 100, 82, RED)): font(ctx, s); e = ctx.text_extents(l); ctx.set_source_rgb(*c); ctx.move_to(-e[4] / 2, yy); ctx.show_text(l)
            ctx.set_source_rgba(*NAVY, .2)
            for k in range(3): rrect(ctx, -150, 160 + k * 56, 300 - k * 60, 26, 13); ctx.fill()
            ctx.restore()
        label(ctx, 540, 1620, "REVÍSALOS ANTES DE SALIR", 44, NAVY, a=q("antes", .35))


def main():
    out = sys.argv[1]; stills = sys.argv[sys.argv.index("--stills") + 1] if "--stills" in sys.argv else None
    tmp = tempfile.mkdtemp(prefix="nino_"); assert len(TEXTS) == len(SC), len(TEXTS)
    if "--voice" in sys.argv: voice, words, spans = recorded_voice(sys.argv[sys.argv.index("--voice") + 1], SC, TEXTS, tmp)
    else:
        clips = mv.tts_lines([{"text": t} for t in TEXTS], "/home/claude/voices/vits-piper-es_MX-claude-high", 1.06, tmp)
        t = .3; parts = [np.zeros(int(t * SR), np.float32)]; words = []; spans = []
        for (txt, au), sc in zip(clips, SC):
            d = len(au) / SR; spans.append([sc, t, t + d]); words += mv.word_timings(txt, t, d); g = mv.pause_after(txt); parts += [au, np.zeros(int(g * SR), np.float32)]; t += d + g
        parts.append(np.zeros(int(.9 * SR), np.float32)); voice = np.concatenate(parts)
    dur = len(voice) / SR; tl = []
    for sc, s, e in spans:
        if tl: tl[-1][2] = s - .12
        tl.append([sc, max(0, s - .12), e])
    tl[0][1] = 0; tl[-1][2] = dur
    clean = lambda x: x.lower().strip("¿?¡!.:;…")
    def finder(sc):
        s0, s1 = next((x[1], x[2]) for x in tl if x[0] == sc); ws = [(clean(a), b - s0) for a, b, _ in words if s0 <= b < s1]
        def w(k):
            for a, b in ws:
                if a.strip(",.") == k.strip(",."): return b
            raise KeyError((sc, k, ws))
        return w
    F = {sc: finder(sc) for sc in SC}
    v = voice / np.abs(voice).max() * .95; mv.write_wav(f"{tmp}/voice.wav", v); mus.score(MOOD, [tuple(x) for x in tl], dur, f"{tmp}/music.wav", ENERGY, [next(x[1] for x in tl if x[0] == a) + F[a](b) for a, b in HITS], MUSIC_SEED, notes=[(next(x[1] for x in tl if x[0] == a) + (F[a](b) if b else 0) + o, *r) for a, b, o, *r in NOTES])
    # lluvia suave en las escenas de lluvia
    rng = np.random.default_rng(5); n = len(voice); r = rng.normal(0, 1, n).astype(np.float32); env = np.zeros(n, np.float32)
    for sc, s, e in (tl if "evap" in SC else []):
        lv = {"hook": .5, "evap": 1, "dique": 1, "advice": .8, "cta": .5}.get(sc, 0); s += {"evap": F["evap"]("nubes"), "hook": F["hook"]("cielo") - .4}.get(sc, 0); env[int(s * SR):int(e * SR)] = lv
    k = int(.35 * SR); env = np.convolve(env, np.ones(k) / k, "same")[:n] if n < 3e5 else cv2.blur(env.reshape(1, -1), (k, 1)).ravel(); mv.write_wav(f"{tmp}/rain.wav", np.clip(r * env * .22, -1, 1))
    mus.mix(f"{tmp}/voice.wav", f"{tmp}/music.wav", f"{tmp}/mix.wav", dur, f"{tmp}/rain.wav" if env.max() > 0 else None)
    if "--audio" in sys.argv:       # cambia solo el sonido de un video ya dibujado
        src = sys.argv[sys.argv.index("--audio") + 1]; mv.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-i", f"{tmp}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
        for f in ("music.wav", "voice.wav"): os.replace(f"{tmp}/{f}", os.path.splitext(out)[0] + "." + f)
        print(out, dur); return
    mv.build_ass(mv.group_words(words), "&H000AD6FF", f"{tmp}/subs.ass")
    s_ = open(f"{tmp}/subs.ass").read().replace(f"\\pos({W//2},{int(H*0.62)})", f"\\pos({W//2},330)").replace(",118,", ",108,").replace(",9,4,5,", ",8,3,5,"); open(f"{tmp}/subs.ass", "w").write(s_)
    g = np.random.default_rng(2).normal(0, 1, (H // 2, W // 2)).astype(np.float32); g = cv2.resize(cv2.GaussianBlur(g, (0, 0), .8), (W, H)); g2 = cv2.resize(np.random.default_rng(3).normal(0, 1, (H // 24, W // 24)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    tex = np.clip(8 + g * 9 + g2 * 2.2, 0, 26).astype(np.uint8); tex = cv2.merge([tex, tex, tex, np.zeros_like(tex)])     # grano de papel (se resta)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); surf2 = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); ff = None
    def draw(sf, k, tt):
        sc, s0, s1 = tl[k]; c = cairo.Context(sf); lt = tt - s0; scene(c, sc, min(1, max(0, lt / (s1 - s0))), lt, F[sc], tt)
    if stills: frames = [int((x[1] + f * (x[2] - x[1])) * FPS) for x in tl for f in (.45, .93)] if stills == "auto" else [int(float(x) * FPS) for x in stills.split(",")]
    else:
        frames = range(int(dur * FPS))
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{tmp}/mix.wav", "-vf", f"ass={tmp}/subs.ass", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", "-t", f"{dur:.2f}", out], stdin=subprocess.PIPE)
    TR = .38
    for i in frames:
        tt = i / FPS; k = next(j for j, x in enumerate(tl) if x[1] <= tt < x[2] or j == len(tl) - 1); draw(surf, k, tt); surf.flush()
        fr = np.ndarray((H, W, 4), np.uint8, surf.get_data()); lt = tt - tl[k][1]
        if k and lt < TR:   # transición: la hoja nueva sube sobre la anterior
            draw(surf2, k - 1, tt); surf2.flush(); old = np.ndarray((H, W, 4), np.uint8, surf2.get_data()); y = int(H * (1 - ease(lt / TR)))
            comb = old.copy(); comb[y:] = fr[:H - y]
            if y > 30: comb[y - 30:y] = (comb[y - 30:y] * np.linspace(1, .55, 30)[:, None, None]).astype(np.uint8)
            fr = comb
        fr = POST(fr, tt) if POST else cv2.subtract(fr, tex)
        s_t = cairo.ImageSurface.create_for_data(memoryview(fr.copy()).cast("B") if False else bytearray(fr.tobytes()), cairo.FORMAT_RGB24, W, H, W * 4); c = cairo.Context(s_t)
        if OVER: OVER(c, tl[k][0], tt - tl[k][1], F[tl[k][0]], tt)
        font(c, 30, "Montserrat SemiBold"); e = c.text_extents(BRAND); c.move_to(540 - e[4] / 2, 1810); c.text_path(BRAND); c.set_source_rgba(*NAVY, .75); c.set_line_width(7); c.set_line_join(1); c.stroke_preserve(); c.set_source_rgba(1, 1, 1, .95); c.fill(); s_t.flush()
        if ff: ff.stdin.write(s_t.get_data())
        else: cv2.imwrite(os.path.join(out, f"s_{tt:05.1f}.png"), np.ndarray((H, W, 4), np.uint8, s_t.get_data())[:, :, :3])
    if ff: ff.stdin.close(); ff.wait()
    print(json.dumps({"dur": round(dur, 2), "scenes": [(a, round(b, 1)) for a, b, _ in tl]}, ensure_ascii=False))


if __name__ == "__main__": main()
