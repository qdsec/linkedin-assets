#!/usr/bin/env python3
"""¿Por qué tu voz grabada te suena rara? Letreros de neón sobre una pared de ladrillo."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, cairocffi as cairo
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/voz-grabada.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "solo", "aire", "hueso", "graves", "micro", "study", "truco", "nota", "prueba", "dentro", "cta"]
N.MUSIC_SEED = 178; N.MOOD = "neon"; N.HITS = [("truco", "lista"), ("nota", "mejor")]
N.ENERGY = dict(hook=2, solo=2, aire=1, hueso=2, graves=3, micro=1, study=2, truco=2, nota=3, prueba=0, dentro=3, cta=2)
ROSA, CIAN, AMA, VERDE, LILA, BLAN, ROJO, NARA = map(hexc, ("#FF2E8A", "#1FD8FF", "#FFC928", "#3DFF8F", "#A65BFF", "#FFF3E6", "#FF3B3B", "#FF8A2B"))
FACE = "TeX Gyre Adventor"


def mix(a, b, f): return tuple(lerp(x, y, max(0, min(1, f))) for x, y in zip(a, b))


def prende(u, k=0):
    """Encendido con parpadeo: u = segundos desde que se enciende."""
    if u <= 0: return 0.0
    if u > .5: return 1.0
    return (0.9, .15, .1, .8, .25, 1, .7, 1)[min(7, int(u / .0625) + k % 2)] if u < .5 else 1.0


def suave(pts, n=10, cierra=False):
    P = [np.array(p, float) for p in pts]; P = ([P[-1]] + P + P[:2]) if cierra else ([2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]); out = []; ts = np.linspace(0, 1, n, endpoint=False)[:, None]
    for i in range(1, len(P) - 2): a, b, c, d = P[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * ts + (2 * a - 5 * b + 4 * c - d) * ts ** 2 + (3 * b - a - 3 * c + d) * ts ** 3))
    return np.concatenate(out + ([] if cierra else [P[-2][None]]))


def tubo(ctx, P, col, a=1.0, w=13, cierra=False, dash=None, off=0, apag=.13):
    """Tubo de neón: vidrio apagado, gas de color y centro casi blanco."""
    if len(P) < 2: return
    ctx.set_line_cap(1); ctx.set_line_join(1)
    def r():
        ctx.new_path()
        for x, y in P: ctx.line_to(x, y)
        if cierra: ctx.close_path()
    if apag and a < .99: r(); ctx.set_source_rgb(*mix((.10, .10, .13), col, apag)); ctx.set_line_width(w * .9); ctx.stroke()
    if a <= .01: return
    if dash: ctx.set_dash(dash, off)
    r(); ctx.set_source_rgba(*col, a); ctx.set_line_width(w); ctx.stroke(); r(); ctx.set_source_rgba(*mix(col, (1, 1, 1), .66), a); ctx.set_line_width(w * .42); ctx.stroke(); ctx.set_dash([])


def circ(x, y, rx, ry=None, a0=0, a1=PI2, n=48): an = np.linspace(a0, a1, n); return np.stack([x + rx * np.cos(an), y + (rx if ry is None else ry) * np.sin(an)], 1)
def rect(x, y, w, h, r): return np.concatenate([circ(x + w - r, y + r, r, None, -math.pi / 2, 0, 8), circ(x + w - r, y + h - r, r, None, 0, math.pi / 2, 8), circ(x + r, y + h - r, r, None, math.pi / 2, math.pi, 8), circ(x + r, y + r, r, None, math.pi, 1.5 * math.pi, 8)])


def texto(ctx, x, y, t, size, col=BLAN, a=1.0, mx=940):
    if a <= .01: return
    ctx.select_font_face(FACE, 0, 1); ctx.set_font_size(size); w = ctx.text_extents(t)[4]
    if w > mx: size *= mx / w; ctx.set_font_size(size); w = ctx.text_extents(t)[4]
    LETRAS.append((x - w / 2, y, t, size, col, a)); ctx.new_path(); ctx.move_to(x - w / 2, y); ctx.text_path(t); ctx.set_source_rgba(*(col if col != BLAN else LILA), .30 * a); ctx.fill()      # solo la luz; la letra nítida va en letras()


LETRAS = []; GUARDA = {}
def letras(ctx, sc, lt, w, T):
    """Letras nítidas por encima del resplandor; siguen a la hoja durante la transición."""
    def pinta(L):
        ctx.set_line_join(1); ctx.select_font_face(FACE, 0, 1)
        for x, y, t, size, col, a in L:
            ctx.set_font_size(size); ctx.new_path(); ctx.move_to(x, y); ctx.text_path(t); ctx.set_source_rgba(.05, .02, .06, .85 * a); ctx.set_line_width(size * .30); ctx.stroke_preserve(); ctx.set_source_rgba(*col, a); ctx.set_line_width(size * .12); ctx.stroke_preserve(); ctx.set_source_rgba(*mix(col, (1, 1, 1), .86), a); ctx.fill()
    i = N.SC.index(sc); y = int(H * (1 - ease(lt / .38))) if i and lt < .38 else 0
    if y: ctx.save(); ctx.rectangle(0, 0, W, y); ctx.clip(); pinta(GUARDA.get(N.SC[i - 1], [])); ctx.restore()
    ctx.save(); ctx.translate(0, y); pinta(GUARDA.get(sc, [])); ctx.restore()
N.OVER = letras


def titulo(ctx, l1, l2=None, a=1.0, c1=BLAN, c2=ROSA, y=530, s1=82, s2=104):
    texto(ctx, 540, y, l1, s1, c1, a); l2 and texto(ctx, 540, y + s2 * 1.12, l2, s2, c2, a)


def nota(ctx, x, y, t, a=1.0, col=CIAN, size=50):
    for i, l in enumerate(t.split("|")): texto(ctx, x, y + i * size * 1.22, l, size, col, a)


def onda(x0, x1, y, amp, k, ph, n=90, env=True, k2=0.0):
    u = np.linspace(0, 1, n); e = np.sin(u * math.pi) ** .6 if env else 1; return np.stack([lerp(x0, x1, u), y + amp * e * (np.sin(u * k * PI2 - ph) + k2 * np.sin(u * k * 2.7 * PI2 - ph * 1.7))], 1)


def camino(pts, f0=0.0, f1=1.0, amp=0.0, k=10, ph=0.0):
    """Curva recortada entre f0 y f1, con ondulación perpendicular."""
    P = suave(pts, 24); m = len(P); i0, i1 = int(f0 * (m - 1)), int(f1 * (m - 1)) + 1; d = np.gradient(P, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-6; u = np.linspace(0, 1, m); P = P + n * (amp * np.sin(u * k * PI2 - ph) * np.minimum(1, np.minimum(u, 1 - u) * 9))[:, None]; return P[i0:i1]


# ---------- cabeza de perfil (mira a la derecha), centro en (0, 0)
ATRAS = suave([(-168, 400), (-160, 300), (-176, 220), (-228, 130), (-262, 10), (-250, -130), (-180, -250), (-50, -312), (80, -296), (168, -222), (198, -130)], 10)
CARA = np.concatenate([suave([(198, -130), (196, -84), (214, -40), (252, 24), (262, 48), (240, 66), (206, 70)], 8), suave([(206, 70), (212, 92), (232, 108), (214, 124)], 6)])
CARAB = np.concatenate([suave([(212, 158), (230, 172), (210, 190), (206, 212), (212, 238), (186, 272), (120, 280), (48, 262)], 8), suave([(48, 262), (30, 320), (40, 400)], 8)])
OREJA = suave([(-52, 52), (-88, 20), (-96, -34), (-64, -74), (-18, -60), (-14, -16), (-44, 6), (-36, 42), (-62, 62)], 8)
CARACOL = np.stack([46 + (46 * (1 - u) ** .8 + 4) * np.cos(u * 15 + 2.9) for u in np.linspace(0, 1, 70)]), np.stack([-6 + (46 * (1 - u) ** .8 + 4) * np.sin(u * 15 + 2.9) for u in np.linspace(0, 1, 70)])
CARACOL = np.stack(CARACOL, 1)
def perfil(ctx, x, y, s=1.0, col=AMA, a=1.0, habla=0.0, T=0, ojo=True, pelo=LILA, oreja=1.0, cerrado=False, dentro=True):
    M = lambda P: np.asarray(P) * s + np.array([x, y]); b = habla * (8 + 12 * abs(math.sin(T * 9))); w = max(7, 14 * s)
    tubo(ctx, M(ATRAS), col, a, w); tubo(ctx, M(CARA), col, a, w); tubo(ctx, M(CARAB * [1, 1] + [0, b - 14]), col, a, w)
    tubo(ctx, M(suave([(214, 124), (178, 134 + b * .2), (150, 138 + b * .3)], 6)), col, a, w * .8); tubo(ctx, M(suave([(150, 142 + b * .3), (180, 150 + b * .7), (212, 144 + b)], 6)), col, a, w * .8)
    if ojo: tubo(ctx, M(suave([(118, -66), (142, -52), (168, -60)], 6) if cerrado or T % 3.1 < .14 else circ(148, -62, 11, 15)), col, a, w * .75); tubo(ctx, M(suave([(108, -112), (140, -126), (176, -112)], 6)), col, a, w * .75)
    tubo(ctx, M(OREJA), ROSA if oreja > 1 else col, a, w * .85)
    for P in ([(-214, 120), (-286, 0), (-272, -160), (-170, -292), (-20, -346), (110, -326), (180, -262)], [(-120, 40), (-150, -60), (-100, -160), (20, -210), (130, -222)])[:2 if dentro else 1]: tubo(ctx, M(suave(P, 8)), pelo, a, w * .8)


def cara(ctx, x, y, s, col=AMA, a=1.0, modo="mueca", T=0, pelo=LILA):
    """Cara de frente. modo: mueca, feliz, duda, mmm."""
    M = lambda P: np.asarray(P) * s + np.array([x, y]); w = max(5, 13 * s)
    tubo(ctx, M(suave([(-150, -60), (-148, 60), (-90, 165), (0, 200), (90, 165), (148, 60), (150, -60)], 9)), col, a, w)
    for d in (-1, 1): tubo(ctx, M(suave([(d * 150, -40), (d * 186, -46), (d * 190, 10), (d * 150, 34)], 7)), col, a, w * .8)
    tubo(ctx, M(suave([(-152, -40), (-178, -140), (-96, -218), (10, -232), (120, -206), (176, -130), (152, -40)], 9)), pelo, a, w); tubo(ctx, M(suave([(-150, -60), (-100, -120), (-20, -96), (40, -140), (110, -104), (152, -60)], 8)), pelo, a, w * .8)
    if modo == "mueca":
        for d in (-1, 1): tubo(ctx, M([(d * 96, -34), (d * 44, -6), (d * 96, 16)]), col, a, w * .8)
        z = [(-72 + i * 18, 92 + (12 if i % 2 else -12) + 3 * math.sin(T * 20 + i)) for i in range(9)]; tubo(ctx, M(z), BLAN, a, w * .8); tubo(ctx, M(rect(-84, 66, 168, 52, 22)), col, a, w * .7, True)
    elif modo == "feliz":
        for d in (-1, 1): tubo(ctx, M(suave([(d * 92, 2), (d * 68, -26), (d * 42, 2)], 7)), col, a, w * .8)
        tubo(ctx, M(suave([(-72, 74), (0, 130), (72, 74)], 9)), col, a, w * .9)
    elif modo == "duda":
        for d in (-1, 1): tubo(ctx, M(circ(d * 66, -6, 15, 20)), col, a, w * .75); tubo(ctx, M(suave([(d * 100, -52 - 12 * (d > 0)), (d * 66, -66 - 14 * (d > 0)), (d * 36, -54 - 6 * (d > 0))], 6)), col, a, w * .75)
        tubo(ctx, M(suave([(-44, 100), (0, 86), (44, 104)], 7)), col, a, w * .8)
    else:
        for d in (-1, 1): tubo(ctx, M(suave([(d * 92, -14), (d * 66, 6), (d * 40, -14)], 7)), col, a, w * .8)
        tubo(ctx, M([(-46 + 3 * math.sin(T * 40), 94), (46 + 3 * math.sin(T * 40), 94)]), col, a, w)


def audio(ctx, x, y, w, col=CIAN, a=1.0, T=0, play=1.0, n=17, h=150, pausa=True, k=0, v=1.0):
    """Nota de voz: globo, botón y barras."""
    tubo(ctx, rect(x - w / 2, y - h / 2, w, h, h * .42), col, a, h * .08, True); X = x - w / 2 + h * .52; r = h * .2
    if pausa and play > .5:
        for d in (-1, 1): tubo(ctx, [(X + d * r * .5, y - r * .8), (X + d * r * .5, y + r * .8)], BLAN, a, h * .09)
    else: tubo(ctx, [(X - r * .6, y - r), (X + r, y), (X - r * .6, y + r)], BLAN, a, h * .07, True)
    x0 = X + h * .42; x1 = x + w / 2 - h * .34; pr = (T * .32 * v + k * .3) % 1.15
    for i in range(n): u = i / (n - 1); H_ = h * (.07 + .22 * abs(math.sin(i * 1.7 + k) * math.cos(i * .6 + k * 2))) * (1 + .45 * play * math.sin(T * 11 + i * 1.3)); X_ = lerp(x0, x1, u); tubo(ctx, [(X_, y - H_), (X_, y + H_)], col, a * (1 if u < pr or play < .5 else .5), h * .062, apag=0)


def parlante(ctx, x, y, r, col=ROSA, a=1.0, T=0, k=1.0):
    b = 1 + .07 * k * math.sin(T * 10); tubo(ctx, rect(x - r * 1.25, y - r * 1.25, r * 2.5, r * 2.5, r * .3), LILA, a, r * .1, True)
    for f in (1.0, .78 * b, .30 * b): tubo(ctx, circ(x, y, r * f), col, a, r * .09, True)
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)): tubo(ctx, circ(x + dx * r * 1.02, y + dy * r * 1.02, r * .06), LILA, a, r * .05, True)


def micro(ctx, x, y, s, col=CIAN, a=1.0):
    M = lambda P: np.asarray(P) * s + np.array([x, y]); tubo(ctx, M(rect(-70, -190, 140, 250, 69)), col, a, 14 * s, True)
    for yy in (-120, -76, -32): tubo(ctx, M([(-36, yy), (36, yy)]), col, a * .8, 9 * s)
    tubo(ctx, M(suave([(-118, -40), (-112, 60), (0, 128), (112, 60), (118, -40)], 9)), col, a, 14 * s); tubo(ctx, M([(0, 128), (0, 214)]), col, a, 14 * s); tubo(ctx, M([(-76, 214), (76, 214)]), col, a, 14 * s)


def eq(ctx, x, y, w, h, vals, T, a=1.0):
    n = len(vals); g = w / n
    for i, v in enumerate(vals):
        H_ = h * max(.06, v * (1 + .07 * math.sin(T * 8 + i * 1.9))); X = x - w / 2 + g * (i + .5); c = mix(ROSA, CIAN, i / (n - 1))
        for k in range(int(h / 34)): on = k * 34 < H_; tubo(ctx, [(X - g * .32, y - 14 - k * 34), (X + g * .32, y - 14 - k * 34)], c, a * (1 if on else 0), 15)


def persona(ctx, x, y, s, col, a): tubo(ctx, circ(x, y - 22 * s, 13 * s, n=16), col, a, max(4, 6 * s), True); tubo(ctx, circ(x, y + 24 * s, 24 * s, 27 * s, math.pi, PI2, 14), col, a, max(4, 6 * s))


def corazon(x, y, r): t = np.linspace(0, PI2, 60); return np.stack([x + r * np.sin(t) ** 3, y - r * (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)) / 16], 1)
def flecha(ctx, x0, y0, x1, y1, col, a, w=12): an = math.atan2(y1 - y0, x1 - x0); tubo(ctx, [(x0, y0), (x1, y1)], col, a, w, apag=0); tubo(ctx, [(x1 - 40 * math.cos(an - .6), y1 - 40 * math.sin(an - .6)), (x1, y1), (x1 - 40 * math.cos(an + .6), y1 - 40 * math.sin(an + .6))], col, a, w, apag=0)


HX, HY = 430, 1160      # cabeza grande
AIRE = [(700, 1310), (890, 1220), (915, 950), (730, 750), (430, 715), (160, 790), (85, 990), (170, 1140), (322, 1136)]
HUESO = [(448, 1500), (440, 1420), (470, 1340), (560, 1302), (590, 1240), (560, 1180), (490, 1152)]


def scene(ctx, sc, p, t, w, T):
    q = lambda word, d=.45, off=-.1: ease((t - w(word) - off) / d)
    on = lambda word, off=-.12, k=0: prende(t - w(word) - off, k)
    o0 = lambda s, k=0: prende(t - s, k)
    ctx.set_source_rgb(0, 0, 0); ctx.paint(); LETRAS.clear(); dibuja(ctx, sc, p, t, w, T, q, on, o0); GUARDA[sc] = list(LETRAS)


def dibuja(ctx, sc, p, t, w, T, q, on, o0):
    if sc == "hook":
        audio(ctx, 540, 860, 820, CIAN, 1, T, 1, 21, 190)
        for i in range(3): r = (T * .9 + i / 3) % 1; tubo(ctx, circ(540, 985, 150 + 200 * r, 60 + 110 * r, .6, math.pi - .6, 24), CIAN, (1 - r) * .7, 9, apag=0)
        s = 1.28 + .02 * math.sin(T * 14); cara(ctx, 540 + 5 * math.sin(T * 23), 1420, s, AMA, 1, "mueca", T); titulo(ctx, "ESA VOZ RARA", "ES LA TUYA", 1, y=530, s1=92, s2=118)
    elif sc == "solo":
        perfil(ctx, 350, 1130, 1.02, AMA, 1, 1, T, dentro=False); m = on("cuando", -.3); tubo(ctx, onda(150, 470, 930, 50, 2.5, T * 9), ROSA, 1, 15, apag=0)
        for i, (x, y) in enumerate(((890, 850), (930, 1130), (890, 1410))):
            tubo(ctx, onda(635, 755, lerp(1270, y, .6), 26, 2, T * 9 + i), CIAN, .9, 11, apag=0); cara(ctx, x, y, .52, VERDE if i % 2 == 0 else NARA, 1, "duda", T + i, CIAN)
        titulo(ctx, "LA DE TU CABEZA", "SOLO LA OYES TÚ", on("nadie", -.25), BLAN, ROSA, 500, 74, 88); nota(ctx, 330, 1680, "la que oyes tú", on("oyes"), ROSA, 52); nota(ctx, 800, 1680, "la de todos", on("nadie", .5), CIAN, 52)
    elif sc == "aire":
        perfil(ctx, HX, HY, 1.05, AMA, 1, 1, T); f = ease((t - w("aire") - .1) / max(1, w("oídos") - w("aire") + .1)); tubo(ctx, camino(AIRE, 0, 1, 0), CIAN, 0, 12)
        if f > .02: P = camino(AIRE, 0, f, 20, 15, T * 12); tubo(ctx, P, CIAN, 1, 15, apag=0); tubo(ctx, circ(*P[-1], 15), BLAN, 1, 10, True)
        for i in range(3): r = (T * 1.4 + i / 3) % 1; tubo(ctx, circ(690, 1306, 40 + 110 * r, None, -.55, .55, 12), CIAN, 1 - r, 10, apag=0)
        titulo(ctx, "TU VOZ LLEGA", "POR DOS CAMINOS", on("dos") * (1 if t < w("aire") - .15 else 0), s1=78, s2=88, y=500, c2=AMA); titulo(ctx, "CAMINO 1", "EL AIRE", on("aire", -.1) if t >= w("aire") - .15 else 0, BLAN, CIAN, 500, 66, 104); nota(ctx, 860, 1480, "sale por|la boca", on("boca"), CIAN, 52); nota(ctx, 200, 1680, "entra por|el oído", on("oídos", -.2), CIAN, 52)
    elif sc == "hueso":
        perfil(ctx, HX, HY, 1.05, AMA, 1, 1, T, dentro=False); v = on("cuerdas", -.15); f = ease((t - w("viaja") + .15) / 1.3); cx, cy, R = 840, 1560, 126
        tubo(ctx, circ(cx, cy, R), LILA, v, 13, True); g = 20 + 26 * abs(math.sin(T * 26)); [tubo(ctx, suave([(cx, cy - 90), (cx + d * g, cy), (cx + d * (g + 10), cy + 82)], 8), ROSA, v, 17, apag=0) for d in (-1, 1)]; tubo(ctx, [(478, 1490), (cx - R - 10, cy - 20)], LILA, v, 7, dash=[2, 22], apag=0); tubo(ctx, circ(448, 1490, 26 + 3 * math.sin(T * 30)), ROSA, v, 11, True)
        tubo(ctx, camino(HUESO), ROSA, 0, 13)
        if f > .03: P = camino(HUESO, 0, f, 13, 9, T * 14); tubo(ctx, P, ROSA, 1, 17, apag=0)
        M = CARACOL * 1.05 + [HX, HY]; tubo(ctx, M, VERDE, prende(t - w("viaja") - 1.05), 11)
        k = on("huesos", -.1)
        for i in range(3): tubo(ctx, ATRAS[6:] * (1.05 - .07 * i - .03) + [HX, HY], ROSA, k * (.4 + .6 * max(0, math.sin(T * 9 - i * 1.2))), 8, apag=0)
        titulo(ctx, "CAMINO 2", "POR DENTRO", on("dentro"), BLAN, ROSA, 500, 66, 104); nota(ctx, 866, 1330, "+100 veces|por segundo", on("cien"), ROSA, 50); nota(ctx, 800, 1750, "cuerdas vocales", v, LILA, 46); nota(ctx, 200, 1680, "al oído|interno", prende(t - w("viaja") - 1.05), VERDE, 50)
    elif sc == "graves":
        perfil(ctx, 540, 990, .95, AMA, 1, 1, T, dentro=False); sp = on("parlante", -.2); g = q("refuerza", .8); k = [.50 + .46 * g, .46 + .44 * g, .44 + .26 * g, .42 + .06 * g, .38, .34, .30, .26]; eq(ctx, 540, 1660, 860, 240, k, T)
        if sp > .01: ctx.new_path(); ctx.arc(470, 950, 158, 0, PI2); ctx.set_source_rgb(0, 0, 0); ctx.fill(); parlante(ctx, 470, 940, 105, ROSA, sp, T)
        else: tubo(ctx, onda(340, 620, 830, 40 + 30 * g, 2, T * 8), ROSA, 1, 17, apag=0)
        titulo(ctx, "EL HUESO SUBE", "LOS GRAVES", on("refuerza"), BLAN, ROSA, 500, 72, 100); nota(ctx, 240, 1730, "graves", on("graves", -.2), ROSA, 52); nota(ctx, 850, 1730, "agudos", on("graves", .1), CIAN, 52)
    elif sc == "micro":
        th = q("refuerzo,", .8, -.3); micro(ctx, 300, 980, 1.15, CIAN, 1); m = on("aire", -.15)
        for i in range(3): r = (T * 1.1 + i / 3) % 1; tubo(ctx, circ(300, 920, 320 - 150 * r, None, -.5, .5, 14), CIAN, m * r, 10, apag=0)
        tubo(ctx, onda(560, 1000, 830, 50, 3.2, T * 9), CIAN, max(m, .15), 15, apag=0); nota(ctx, 780, 740, "aire: sí", m, CIAN, 52); z = 1 - th; tubo(ctx, onda(560, 1000, 1080, 50, 1.6, T * 7), ROSA, z if z > .5 or int(t * 16) % 2 else .05, 19); x_ = on("refuerzo,", -.1); nota(ctx, 780, 1210, "hueso: no", x_, ROSA, 52)
        tubo(ctx, [(700, 1000), (860, 1160)], ROJO, x_, 17, apag=0); tubo(ctx, [(860, 1000), (700, 1160)], ROJO, x_, 17, apag=0); a_ = lerp(74, 34, th); tubo(ctx, onda(90, 990, 1490, a_, lerp(3, 9, th), T * 10), mix(ROSA, CIAN, th), 1, lerp(26, 9, th), apag=0)
        titulo(ctx, "EL MICRÓFONO", "SOLO OYE EL AIRE", on("micrófono", -.2) * (1 if t < w("suena") - .1 else 0), BLAN, CIAN, 500, 74, 84); titulo(ctx, "TU VOZ SUENA", "MÁS DELGADA", on("suena", -.1) if t >= w("suena") - .1 else 0, BLAN, CIAN, 500, 74, 100); nota(ctx, 540, 1690, "más aguda", on("aguda"), CIAN, 60)
    elif sc == "study":
        f = ease((t - w("ochenta") + .2) / 1.5); n = int(80 * f); st = on("estudio", -.3)
        for i in range(80): r, c = divmod(i, 10); persona(ctx, 117 + c * 94, 860 + r * 88, 1.02, (CIAN, ROSA, AMA, VERDE, LILA)[(i * 3 + r) % 5], (1 if i < n else 0) * (.82 + .18 * math.sin(T * 5 + i)))
        titulo(ctx, "¿TU VOZ", "ES FEA?", 1 if t < w("ochenta") - .25 else 0, s1=84, s2=126, y=540); titulo(ctx, "80 PERSONAS", "PUSIERON NOTA", on("ochenta", -.2) if t >= w("ochenta") - .25 else 0, AMA, BLAN, 530, 110, 82); nota(ctx, 540, 1660, "calificaron voces grabadas", on("calificaron"), CIAN, 52)
    elif sc == "truco":
        s_ = on("suya", -.15); d = on("reconoció", -.9)
        for i in range(4): ours = i == 2; audio(ctx, 540 + (10 * math.sin(T * 9) if ours and s_ else 0), 800 + i * 165, 820, mix(CIAN, ROSA, s_) if ours else CIAN, 1 if ours else 1 - .55 * s_, T, 1 if ours else 0, 19, 128, k=i)
        cara(ctx, 540, 1560, .74, AMA, d, "duda", T); nota(ctx, 250, 1560, "¿y esa|voz?", d, AMA, 54); nota(ctx, 850, 1600, "?", d, AMA, 150); titulo(ctx, "LA TRAMPA:", "¡ESTABA LA SUYA!", s_, BLAN, ROSA, 510, 78, 92)
    elif sc == "nota":
        g1 = q("propia", .8, -.2); g2 = q("demás", .7, -.5); y0 = 1500
        for x, c, g, h in ((330, ROSA, q("mejor", 1.0, -.5), 620), (750, CIAN, g2, 400)):
            k = int(h / 48)
            for i in range(13): i < k and tubo(ctx, [(x - 120, y0 - 20 - i * 48), (x + 120, y0 - 20 - i * 48)], c, 1 if i < g * k else 0, 20)
        tubo(ctx, [(120, y0 + 20), (960, y0 + 20)], AMA, 1, 13); tubo(ctx, corazon(330, 800 + 8 * math.sin(T * 6), 62), ROSA, on("mejor", .35), 13, True); nota(ctx, 330, 1590, "la nota que|se dieron", g1, ROSA, 50); nota(ctx, 750, 1590, "la que les dio|el resto", g2, CIAN, 50); nota(ctx, 540, 1735, "Hughes y Harrison, 2013 (barras sin escala)", g2, BLAN, 34); titulo(ctx, "SU PROPIA VOZ", "¡LES GUSTÓ MÁS!", on("mejor", -.2), BLAN, ROSA, 510, 82, 94)
    elif sc == "prueba":
        k = q("dedos", .6, -.5); m = on("mmm", -.1); z = 3 * math.sin(T * 40) * (m > .5); cara(ctx, 540 + z, 1120, 1.42, AMA, 1, "mmm" if k > .4 else "feliz", T)
        for d in (-1, 1):       # manos con el dedo en el oído
            M = lambda P: np.array([[540 + d * (x + 150 * (1 - k)), 1110 + y] for x, y in P]); tubo(ctx, M(suave([(470, 250), (440, 120), (420, 56), (380, 30), (290, 6), (262, -10), (286, -34), (370, -24), (420, -40), (480, -20)], 7)), NARA, 1, 15)
            for j in range(3): tubo(ctx, M(suave([(418, 30 + j * 40), (360, 36 + j * 40), (350, 62 + j * 38), (420, 74 + j * 40)], 6)), NARA, 1, 12)
        if m > .1:
            for i in range(3): r = (T * 1.5 + i / 3) % 1; tubo(ctx, circ(540, 1130, 150 + 330 * r, 150 + 330 * r, math.pi * .25, math.pi * .75, 20), ROSA, m * (1 - r), 12, apag=0)
        titulo(ctx, "TÁPATE", "LOS OÍDOS", on("tápate", -.15) * (1 if t < w("mmm") - .15 else 0), BLAN, AMA, 530, 84, 104); titulo(ctx, "Y DI", "MMMMM", m if t >= w("mmm") - .15 and t < w("ese") - .15 else 0, BLAN, ROSA, 530, 76, 124 + 5 * math.sin(T * 30)); titulo(ctx, "ESE ES EL CAMINO", "DEL HUESO", on("ese") if t >= w("ese") - .15 else 0, BLAN, ROSA, 520, 74, 108); nota(ctx, 540, 1660, "¿sientes cómo retumba?", on("sientes"), ROSA, 56)
    elif sc == "dentro":
        perfil(ctx, 430, 1120, 1.05, AMA, 1, 1, T, dentro=False); i_, f_ = on("dentro,", -.2), on("fuera.", -.2); tubo(ctx, onda(235, 560, 910, 50, 2.5, T * 8), ROSA, max(.25, i_), 17, apag=0); tubo(ctx, onda(715, 1020, 1270, 50, 2.5, T * 8), CIAN, max(.25, f_), 17, apag=0); b = 1 + .06 * math.sin(T * 7)
        tubo(ctx, corazon(860, 920, 96 * b), ROSA, on("fea."), 17, True); titulo(ctx, "TU VOZ", "NO ES FEA", on("fea.", -.35), BLAN, AMA, 530, 84, 122); nota(ctx, 300, 1640, "la conoces|por dentro", i_, ROSA, 52); nota(ctx, 790, 1640, "pero no|por fuera", f_, CIAN, 52)
    elif sc == "cta":
        b = q("borras", .9, -.1); y = lerp(880, 1180, b); s = lerp(1, .52, b); tap = -.5 * math.sin(min(1, b) * math.pi)
        audio(ctx, 540, y, 760 * s, CIAN, 1, T, 1 - b, 17, 170 * s); x, yy = 540, 1400; tubo(ctx, [(x - 140, yy - 90), (x - 112, yy + 210), (x + 112, yy + 210), (x + 140, yy - 90)], VERDE, 1, 15)
        for dx in (-50, 0, 50): tubo(ctx, [(x + dx * 1.1, yy - 30), (x + dx, yy + 150)], VERDE, 1, 11)
        R = lambda P: np.array([[x - 160 + (a + 160) * math.cos(tap) - c * math.sin(tap), yy - 116 + (a + 160) * math.sin(tap) + c * math.cos(tap)] for a, c in P]); tubo(ctx, R([(-160, 0), (160, 0)]), VERDE, 1, 15); tubo(ctx, R([(-46, 0), (-40, -38), (40, -38), (46, 0)]), VERDE, 1, 12); titulo(ctx, "¿TÚ TAMBIÉN", "BORRAS TUS AUDIOS?", 1, BLAN, ROSA, 530, 84, 90); nota(ctx, 540, 1710, "Cuéntame abajo", on("leo", -.3), AMA, 62)


# ---------- pared de ladrillo que recibe la luz del neón
def pared():
    r = np.random.default_rng(12); a = np.zeros((H, W, 3), np.float32); a[:] = (70, 66, 74); BH, BW = 64, 168
    for j in range(H // BH + 2):
        for i in range(-1, W // BW + 2):
            x, y = i * BW + (BW // 2 if j % 2 else 0), j * BH; c = np.array([104, 100, 150]) * (1 + r.normal(0, .13)) + r.normal(0, 5, 3); j0, j1, i0, i1 = y + 4, min(H, y + BH - 4), max(0, x + 4), min(W, x + BW - 4)
            if j0 < H and i1 > i0: a[j0:j1, i0:i1] = c; a[j0:min(j0 + 5, j1), i0:i1] *= 1.22; a[max(j0, j1 - 6):j1, i0:i1] *= .68
    g = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.3) * 30 + cv2.resize(r.normal(0, 1, (H // 30, W // 30)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * 9; a = cv2.GaussianBlur(np.clip(a + g[..., None], 12, 255), (0, 0), .9); return cv2.merge([a[..., 0], a[..., 1], a[..., 2], np.zeros((H, W), np.float32)]).astype(np.uint8)
PARED = pared(); _y, _x = np.mgrid[0:H, 0:W]; AMB = np.clip(70 - 46 * (((_x / W - .5) * 1.5) ** 2 + ((_y / H - .5) * 1.5) ** 2), 14, 80); AMB = np.stack([AMB, AMB * .74, AMB * .84, AMB * 0], 2).astype(np.uint8)
def neon(fr, tt):
    fr = np.ascontiguousarray(fr); s1 = cv2.resize(fr, (W // 4, H // 4), interpolation=cv2.INTER_AREA); s2 = cv2.resize(s1, (W // 16, H // 16), interpolation=cv2.INTER_AREA); up = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)
    b1 = up(cv2.GaussianBlur(s1, (0, 0), 5)); b2 = up(cv2.GaussianBlur(cv2.convertScaleAbs(s2, alpha=3.2), (0, 0), 7)); luz = cv2.add(cv2.add(AMB, cv2.convertScaleAbs(b2, alpha=1.25)), b1); out = cv2.multiply(PARED, luz, scale=1 / 190); out = cv2.add(out, cv2.convertScaleAbs(b1, alpha=.42)); m = cv2.convertScaleAbs(up(cv2.GaussianBlur(s1, (0, 0), .8)), alpha=.2); return cv2.add(cv2.add(out, m), fr)
N.POST = neon
N.scene = scene
if __name__ == "__main__": N.main()
