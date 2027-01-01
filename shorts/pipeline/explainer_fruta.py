#!/usr/bin/env python3
"""¿Cómo una flor se convierte en fruta? Lámina botánica antigua: tinta, acuarela y papel envejecido."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, cairocffi as cairo
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/fruta.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "turn", "bee", "tube", "meet", "swell", "truth", "fresa", "chueca", "ripe", "bribe", "cta"]
N.MUSIC_SEED = 163; N.MOOD = "calido"; N.HITS = [("turn", "restos"), ("truth", "raro")]
N.ENERGY = dict(hook=2, turn=2, bee=2, tube=1, meet=1, swell=2, truth=3, fresa=3, chueca=1, ripe=2, bribe=2, cta=3)
PAPEL, TINTA, ROJO, ROJO2, VINO, VERDE, VERDE2, VERDE3, LIMA = map(hexc, ("#F1E6C9", "#26332B", "#D2402F", "#9E2420", "#7A1F22", "#7FA553", "#4F7A3B", "#33562C", "#B9CF7A"))
ROSA, ROSA2, BLANCO, PULPA, PULPA2, OCRE, OCRE2, PARDO, PARDO2, ORO = map(hexc, ("#F3A9B4", "#DB6C82", "#FFF7F0", "#FBF1CF", "#EAD596", "#E0A63A", "#A86C1E", "#8A5A34", "#5A3820", "#F0B62E"))
AZUL, AZUL2 = map(hexc, ("#5E93B5", "#2F5D80"))
BOIL = [0]


def mix(a, b, f): return tuple(lerp(x, y, max(0, min(1, f))) for x, y in zip(a, b))


# ---------- pluma y acuarela
def cer(pts, n=9):
    """Curva cerrada suave (Catmull-Rom)."""
    P = [np.array(p, float) for p in pts]; m = len(P); out = []; ts = np.linspace(0, 1, n, endpoint=False)[:, None]
    for i in range(m):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % m], P[(i + 2) % m]; out.append(.5 * (2 * b + (c - a) * ts + (2 * a - 5 * b + 4 * c - d) * ts ** 2 + (3 * b - a - 3 * c + d) * ts ** 3))
    return np.concatenate(out)


def abi(pts, n=12):
    P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []; ts = np.linspace(0, 1, n, endpoint=False)[:, None]
    for i in range(1, len(P) - 2): a, b, c, d = P[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * ts + (2 * a - 5 * b + 4 * c - d) * ts ** 2 + (3 * b - a - 3 * c + d) * ts ** 3))
    return np.concatenate(out + [P[-2][None]])


def temb(P, k, amp=1.6):
    i = np.arange(len(P)); q = k * 1.9 + BOIL[0] * 2.1; return P + amp * np.stack([np.sin(i * .37 + q) + .5 * np.sin(i * .91 + q * 2), np.cos(i * .31 + q * 1.3) + .5 * np.sin(i * 1.07 + q)], 1)


def ruta(ctx, P, cierra=True):
    ctx.new_path()
    for x, y in P: ctx.line_to(x, y)
    if cierra: ctx.close_path()


def tinta(ctx, P, lw=5, c=TINTA, a=1.0, cierra=False, k=1):
    """Trazo de pluma: dos pasadas con pulso distinto."""
    if a <= .01 or len(P) < 2: return
    ctx.set_line_cap(1); ctx.set_line_join(1); ctx.set_source_rgba(*c, a); ruta(ctx, temb(P, k), cierra); ctx.set_line_width(lw); ctx.stroke()
    ruta(ctx, temb(P, k + 5, 2.2), cierra); ctx.set_line_width(lw * .38); ctx.stroke()


def acu(ctx, P, c1, c2, k=1, lw=5, a=1.0, raya=.2, dirx=1, out=TINTA):
    """Mancha de acuarela: degradado, charcos, borde cargado de pigmento, rayado en la sombra y contorno de tinta."""
    if a <= .01: return
    x0, y0 = P.min(0); x1, y1 = P.max(0); w, h = x1 - x0, y1 - y0
    if w < 2 or h < 2: return
    if a < .995: ctx.push_group()
    ctx.save(); ruta(ctx, P); ctx.clip()
    g = cairo.LinearGradient(x0 if dirx > 0 else x1, y0, x1 if dirx > 0 else x0, y1); g.add_color_stop_rgb(0, *mix(c1, BLANCO, .25)); g.add_color_stop_rgb(.35, *c1); g.add_color_stop_rgb(1, *c2); ctx.set_source(g); ctx.paint()
    r = np.random.default_rng(int(k * 7) + 3).random((9, 4)); R = max(w, h)
    for i, (u, v, s, t) in enumerate(r):
        X, Y, q = x0 + u * w, y0 + v * h, R * (.12 + .25 * s); g = cairo.RadialGradient(X, Y, 0, X, Y, q); c = mix(c2, TINTA, .15) if i % 2 else BLANCO; g.add_color_stop_rgba(0, *c, .05); g.add_color_stop_rgba(.8, *c, .13); g.add_color_stop_rgba(1, *c, 0); ctx.set_source(g); ctx.rectangle(X - q, Y - q, 2 * q, 2 * q); ctx.fill()
    for ww, al in ((R * .11, .13), (R * .05, .17)): ruta(ctx, P); ctx.set_source_rgba(*mix(c2, TINTA, .25), al); ctx.set_line_width(ww); ctx.stroke()
    if raya > 0:
        ctx.set_source_rgba(*TINTA, raya); ctx.set_line_width(2.2); sp = max(9, min(17, R * .05)); n = int((w + h) / sp) + 2
        for i in range(int(n * .6), n):      # solo del lado de la sombra
            o = i * sp; L = .55 + .3 * math.sin(i * 2.3)
            if dirx > 0: ctx.move_to(x0 + o, y0); ctx.line_to(x0 + o - h * (1.0 + 0 * L), y0 + h)
            else: ctx.move_to(x1 - o, y0); ctx.line_to(x1 - o + h, y0 + h)
        ctx.stroke()
    ctx.restore()
    if lw: tinta(ctx, P, lw, out, 1, True, k)
    if a < .995: ctx.pop_group_to_source(); ctx.paint_with_alpha(a)


def rot(P, an, x=0, y=0, s=1.0, sy=None):
    P = np.asarray(P, float) * np.array([s, s if sy is None else sy]); c, q = math.cos(an), math.sin(an); return np.stack([P[:, 0] * c - P[:, 1] * q + x, P[:, 0] * q + P[:, 1] * c + y], 1)


# ---------- letras de lámina
def ajusta(ctx, t, size, mx, it=0, face="Lora"):
    ctx.select_font_face(face, it, 1); ctx.set_font_size(size); w = ctx.text_extents(t)[4]
    if w > mx: size *= mx / w; ctx.set_font_size(size); w = ctx.text_extents(t)[4]
    return size, w


def letra(ctx, x, y, t, size, c=TINTA, a=1.0, it=0, mx=870, halo=.2):
    if a <= .01: return
    size, w = ajusta(ctx, t, size, mx, it); ctx.push_group(); ctx.set_line_join(1); ctx.new_path(); ctx.move_to(x - w / 2, y); ctx.text_path(t); ctx.set_source_rgba(*PAPEL, 1); ctx.set_line_width(size * halo * 1.6); ctx.stroke_preserve(); ctx.set_source_rgb(*c); ctx.fill(); ctx.pop_group_to_source(); ctx.paint_with_alpha(min(1, a))


def titulo(ctx, l1, l2=None, a=1.0, y=520, s1=86, s2=104, c2=ROJO2):
    """Título de la lámina: línea en tinta y línea en rojo, con filete."""
    if a <= .01: return
    d = (1 - min(1, a)) * 26; letra(ctx, 540, y + d, l1, s1, TINTA, a); yy = y
    if l2: yy = y + s2 * 1.06; letra(ctx, 540, yy + d, l2, s2, c2, a)
    ctx.set_source_rgba(*ROJO, a); ctx.set_line_width(5); L = 170 * ease(a); ctx.move_to(540 - L, yy + 32); ctx.line_to(540 + L, yy + 32); ctx.stroke()


def nota(ctx, x, y, t, a=1.0, a_=None, size=50, c=TINTA):
    """Rótulo en cursiva con línea guía y punto rojo."""
    if a <= .01: return
    ls = t.split("|"); ctx.select_font_face("Lora", 1, 1); ctx.set_font_size(size); ws = [ctx.text_extents(l)[4] for l in ls]; m = max(ws); x = max(84 + m / 2, min(W - 84 - m / 2, x)); H_ = size * 1.12 * len(ls)
    if a_:
        X, Y = a_; top, bot = y - size * .95, y + H_ - size * .8; sx = x + max(-m / 2, min(m / 2, (X - x) * .6)); sy = bot + 6 if Y > bot else top - 4 if Y < top else (top + bot) / 2
        if top <= Y <= bot: sx = x + (m / 2 + 12) * (1 if X > x else -1)
        e = ease(a); ex, ey = lerp(sx, X, e), lerp(sy, Y, e)
        for lw, cc in ((11, PAPEL), (4, TINTA)): ctx.set_source_rgba(*cc, .9 if lw > 5 else 1); ctx.set_line_width(lw); ctx.set_line_cap(1); ctx.move_to(sx, sy); ctx.line_to(ex, ey); ctx.stroke()
        for r, cc in ((15, PAPEL), (10, ROJO)): ctx.new_path(); ctx.arc(ex, ey, r, 0, PI2); ctx.set_source_rgb(*cc); ctx.fill()
    for i, l in enumerate(ls): letra(ctx, x, y + i * size * 1.12, l, size, c, a, 1, 900, .26)


def hoja_papel(ctx, lam="Malus domestica"):
    ctx.set_source_rgb(*PAPEL); ctx.paint(); ctx.set_source_rgba(*TINTA, .9)
    for m, lw in ((36, 6), (52, 2.5)): ctx.rectangle(m, m, W - 2 * m, H - 2 * m); ctx.set_line_width(lw); ctx.stroke()
    for sx, x in ((1, 52), (-1, W - 52)):
        for sy, y in ((1, 52), (-1, H - 52)):
            ctx.save(); ctx.translate(x, y); ctx.scale(sx, sy); ctx.set_line_width(3); ctx.new_path(); ctx.move_to(0, 74); ctx.curve_to(40, 70, 70, 40, 74, 0); ctx.stroke(); ctx.new_path(); ctx.move_to(12, 12); ctx.curve_to(50, 14, 58, 30, 52, 52); ctx.curve_to(30, 58, 14, 50, 12, 12); ctx.set_source_rgba(*VERDE2, .7); ctx.fill_preserve(); ctx.set_source_rgba(*TINTA, .9); ctx.stroke(); ctx.restore()
    letra(ctx, 540, 158, lam, 40, mix(TINTA, PAPEL, .25), 1, 1, halo=0.01)


# ---------- piezas
MZ = [(0, -.80), (.16, -.88), (.40, -.955), (.72, -.86), (.95, -.50), (1.0, -.06), (.92, .40), (.70, .78), (.42, .95), (.18, .91), (0, .88)]
def cuerpo(L=1.0, R=1.0): return cer([(x * R, y) for x, y in MZ] + [(-x * L, y) for x, y in MZ[-2:0:-1]], 8)


def hojita(ctx, x, y, an, L, k=1, a=1.0, c1=VERDE, c2=VERDE2):
    if L < 4: return
    P = cer([(0, 0), (.25, -.17), (.55, -.22), (.85, -.10), (1, 0), (.85, .12), (.55, .22), (.25, .16)], 7); acu(ctx, rot(P, an, x, y, L), c1, c2, k, 4.5, a, .16)
    tinta(ctx, rot(abi([(0, 0), (.5, -.02), (.96, 0)]), an, x, y, L), 3, TINTA, .8 * a, k=k)
    for f in (.25, .42, .59, .76):
        for s in (-1, 1): tinta(ctx, rot(abi([(f, 0), (f + .1, s * .1 * (1.1 - abs(f - .5)))], 4), an, x, y, L), 2, TINTA, .55 * a, k=k)


def sepalos(ctx, cx, cy, r, a=1.0, seco=1.0, abre=1.0, n=5, detras=False):
    """Puntas (sépalos) alrededor del ojo de la manzana, en perspectiva."""
    c1, c2 = mix(VERDE, hexc("#B98A50"), seco), mix(VERDE2, PARDO2, seco); orden = sorted(range(n), key=lambda i: math.sin(-math.pi / 2 + i * PI2 / n))
    for i in orden:
        an = -math.pi / 2 + i * PI2 / n + .1; dx, dy = math.cos(an), math.sin(an) * .42; up = .55
        bx, by = cx + dx * r * .28, cy + dy * r * .28; tx, ty = cx + dx * r * abre, cy + dy * r * abre - r * up; nx, ny = -math.sin(an) * r * .24, math.cos(an) * r * .11
        cur = .22 * math.sin(i * 2.1) * seco * r
        P = np.concatenate([abi([(bx + nx, by + ny), ((bx + tx) / 2 + nx * 1.1 + dx * r * .12, (by + ty) / 2 + ny + r * .12), (tx + cur, ty)], 6), abi([(tx + cur, ty), ((bx + tx) / 2 - nx * 1.1 + dx * r * .12, (by + ty) / 2 - ny + r * .12), (bx - nx, by - ny)], 6)]); acu(ctx, P, c1, c2, 20 + i, max(3, r * .035), a, .2 if seco > .5 else .1)


def pelitos(ctx, cx, cy, r, a=1.0, seco=1.0, n=9):
    for i in range(n):
        an = -math.pi / 2 + (i - (n - 1) / 2) * .26; L = r * (.72 + .16 * math.sin(i * 2.7)); ex, ey = cx + math.cos(an) * L * .8, cy + math.sin(an) * L
        tinta(ctx, abi([(cx + math.cos(an) * r * .12, cy), ((cx + ex) / 2 + 4 * math.sin(i), (cy + ey) / 2), (ex, ey)], 5), max(2.5, r * .025), mix(VERDE3, PARDO2, seco), a, k=i); ctx.new_path(); ctx.arc(ex, ey, r * .05, 0, PI2); ctx.set_source_rgba(*mix(ORO, PARDO2, seco), a); ctx.fill()


def manzana(ctx, x, y, R, an=0.0, c1=ROJO, c2=ROJO2, tallo=1.0, ojo=1.0, L=1.0, Rr=1.0, a=1.0, sy=1.0, seco=1.0, k=2, hoja=True):
    """Manzana entera. an=0 tallo arriba; an=pi, ojo (restos de la flor) arriba."""
    if R < 4: return
    ctx.save(); ctx.translate(x, y); up = math.cos(an); P = rot(cuerpo(L, Rr), an, 0, 0, R, R * sy); acu(ctx, P, c1, c2, k, 6.5, a, .17)
    ctx.save(); ruta(ctx, P); ctx.clip()      # vetas y brillo
    for i in range(15):
        u = -0.92 + i * .131; V = rot(abi([(u * .3, -.78), (u * .95, -.3), (u * .98, .2), (u * .4, .86)], 7), an, 0, 0, R, R * sy); ruta(ctx, V, False); ctx.set_source_rgba(*(mix(c1, ORO, .55) if i % 2 else mix(c2, TINTA, .2)), .30 * a); ctx.set_line_width(R * (.018 + .012 * (i % 3))); ctx.stroke()
    ctx.new_path(); ctx.save(); ctx.translate(-R * .5, -R * .34 * sy); ctx.rotate(.5); ctx.scale(.13 * R, .3 * R * sy); ctx.arc(0, 0, 1, 0, PI2); ctx.restore(); ctx.set_source_rgba(1, 1, 1, .5 * a); ctx.fill(); ctx.restore()
    for s, pos, on in ((1, -.79, tallo), (-1, .87, ojo)):       # cuencos
        v = max(0, s * up)
        if on <= .01 or v < .04: continue
        bx, by = -pos * R * sy * math.sin(an), pos * R * sy * math.cos(an); rx, ry = R * .30, R * .115 * v * sy; by += R * .03 * v
        E = np.stack([bx + rx * np.cos(np.linspace(0, PI2, 40)), by + ry * np.sin(np.linspace(0, PI2, 40))], 1); acu(ctx, E, mix(c2, TINTA, .25), mix(c1, OCRE2, .3), 9, 4, a * min(1, v * 2), .25)
        if s > 0:
            T_ = abi([(bx, by + ry * .2), (bx + R * .02, by - R * .2 * v), (bx + R * .10, by - R * .40 * v)], 8); ctx.set_line_cap(1); tinta(ctx, T_, R * .075, TINTA, a); tinta(ctx, T_, R * .045, PARDO, a)
            if hoja: hojita(ctx, bx + R * .04, by - R * .24 * v, -.35, R * .62 * v, 5, a)
        else: pelitos(ctx, bx, by, R * .20 * (.4 + .6 * v), a * on, seco); sepalos(ctx, bx, by + ry * .15, R * .25 * (.4 + .6 * v), a * on, seco)
    ctx.restore()


PET = cer([(0, 0), (.13, -.16), (.34, -.50), (.36, -.80), (.20, -.99), (.03, -.95), (-.14, -1.0), (-.34, -.82), (-.34, -.50), (-.12, -.16)], 7)
def petalo(ctx, x, y, an, L, k=1, a=1.0, sx=1.0):
    P = rot(PET * np.array([sx, 1]), an, x, y, L); acu(ctx, P, mix(BLANCO, ROSA, .22), mix(ROSA, ROSA2, .25), k, 4.5, a, .07, 1 if math.sin(an) >= 0 else -1)
    for u in (-.16, 0, .16): tinta(ctx, rot(abi([(u * .2, -.14), (u * .9, -.45), (u * 1.3, -.8)], 6) * np.array([sx, 1]), an, x, y, L), 2.2, ROSA2, .7 * a, k=k)


def flor_abierta(ctx, x, y, r, t=0, abre=1.0, a=1.0, pol=0.0):
    """Flor de manzano casi de frente."""
    ctx.save(); ctx.translate(x, y); ctx.scale(1, .86)
    for i in range(5): an = i * PI2 / 5 + .31 + .02 * math.sin(t * 2 + i); hojita(ctx, 0, 0, an - math.pi / 2 + .63, r * .8, 30 + i, a)
    for i in range(5): an = i * PI2 / 5 + .31 + .02 * math.sin(t * 2 + i); petalo(ctx, 0, 0, an, r * abre, 11 + i, a, 1.16)
    for i in range(18):
        an = i * PI2 / 18 + .1; L = r * (.34 + .08 * math.sin(i * 2.3)); ex, ey = L * math.cos(an), L * math.sin(an); tinta(ctx, np.array([(ex * .2, ey * .2), (ex * .6, ey * .55), (ex, ey)]), 3.5, mix(VERDE, OCRE2, .3), a, k=i); ctx.new_path(); ctx.arc(ex, ey, r * .042, 0, PI2); ctx.set_source_rgba(*ORO, a); ctx.fill_preserve(); ctx.set_source_rgba(*TINTA, a); ctx.set_line_width(2.5); ctx.stroke()
    for i in range(5): an = i * PI2 / 5; ctx.new_path(); ctx.arc(r * .07 * math.cos(an), r * .07 * math.sin(an), r * .05, 0, PI2); ctx.set_source_rgba(*LIMA, a); ctx.fill_preserve(); ctx.set_source_rgba(*TINTA, a); ctx.set_line_width(2.5); ctx.stroke()
    ctx.restore()


def abeja(ctx, x, y, s, T, a=1.0, giro=0.0):
    """Abeja de perfil, mira a la derecha."""
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(giro); ctx.scale(s, s); f = .5 + .5 * math.sin(T * 48)
    for dx, an in ((-8, -2.1), (14, -1.55)):
        L = 118; P = rot(cer([(0, 0), (.3, -.2), (.75, -.24), (1, -.02), (.75, .18), (.3, .1)], 7), an + .5 * f, dx, -38, L); acu(ctx, P, hexc("#FFFFFF"), hexc("#CFE0E4"), 3, 3.5, .82, .05)
    for i, xx in enumerate((-20, 6, 30)): tinta(ctx, abi([(xx, 34), (xx - 8, 62), (xx - 22 + 4 * math.sin(T * 9 + i), 84)], 4), 5, TINTA)
    ctx.new_path(); ctx.arc(-26, 74, 13, 0, PI2); ctx.set_source_rgb(*hexc("#F08A24")); ctx.fill_preserve(); ctx.set_source_rgb(*TINTA); ctx.set_line_width(3); ctx.stroke()
    B = cer([(-112, 14), (-84, -30), (-30, -44), (20, -36), (34, 0), (18, 34), (-34, 42), (-88, 36)], 7); acu(ctx, B, ORO, OCRE2, 4, 0, 1, 0); ctx.save(); ruta(ctx, B); ctx.clip()
    for xx in (-96, -66, -36): P = np.array([(xx - 9, -60), (xx + 9, -60), (xx + 15, 0), (xx + 9, 60), (xx - 9, 60), (xx - 3, 0)]); ruta(ctx, P); ctx.set_source_rgb(*TINTA); ctx.fill()
    ctx.restore(); tinta(ctx, B, 5, cierra=True); acu(ctx, cer([(-8, -40), (30, -46), (56, -20), (52, 22), (20, 38), (-10, 26)], 6), hexc("#D9A55A"), PARDO, 6, 5, 1, .3)
    acu(ctx, cer([(50, -26), (80, -30), (98, -4), (86, 24), (56, 22)], 6), hexc("#54483A"), TINTA, 7, 4.5, 1, 0); ctx.new_path(); ctx.arc(82, -6, 9, 0, PI2); ctx.set_source_rgb(*BLANCO); ctx.fill(); ctx.arc(85, -6, 5, 0, PI2); ctx.set_source_rgb(*TINTA); ctx.fill()
    for d in (0, 12): tinta(ctx, abi([(78 + d, -28), (92 + d, -52), (112 + d, -56)], 5), 4)
    ctx.restore()


def grano(ctx, x, y, r, a=1.0):
    if a <= .01 or r < 2: return
    P = np.stack([x + (r + r * .12 * np.sin(np.linspace(0, PI2, 50) * 11)) * np.cos(np.linspace(0, PI2, 50)), y + (r + r * .12 * np.sin(np.linspace(0, PI2, 50) * 11)) * np.sin(np.linspace(0, PI2, 50))], 1); acu(ctx, P, ORO, OCRE2, 8, max(2.5, r * .13), a, .1 if r > 20 else 0)


# corte de la flor (coordenadas propias: estigma en y=-420, ovario en y=60)
URNA = cer([(-64, -66), (-96, -20), (-112, 50), (-92, 120), (-40, 166), (0, 174), (40, 166), (92, 120), (112, 50), (96, -20), (64, -66), (30, -56), (0, -48), (-30, -56)], 6)
TUBO = abi([(0, -430), (4, -330), (-5, -230), (4, -130), (-2, -50), (-6, 0), (-26, 26), (-44, 40)], 16)
OVU = [(-46, 52), (46, 52), (-40, 108), (40, 108)]
def corte_flor(ctx, x, y, s, T, prog=0.0, gr=1.0, pet=1.0, sem=0.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    st = np.concatenate([abi([(-15, 160), (-18, 300), (-26, 520)], 8), abi([(6, 520), (18, 300), (17, 160)], 8)]); acu(ctx, st, VERDE, VERDE2, 2, 5, 1, .2)
    hojita(ctx, -20, 380, 2.7, 270, 3); hojita(ctx, 12, 330, .35, 230, 4)
    for i, (an, L) in enumerate(((-1.42, 400), (1.42, 400), (-.92, 420), (.92, 420))): petalo(ctx, math.copysign(66, an), -48, an + .012 * math.sin(T * 1.7 + i), .88 * L * pet, 11 + i, 1, 1.05)
    for d in (-1, 1): acu(ctx, cer([(d * 70, -62), (d * 120, -50), (d * 186, 20), (d * 196, 74), (d * 140, 44), (d * 92, 0)], 6), VERDE, VERDE2, 5, 4.5, 1, .15, d)
    for i, (dx, h) in enumerate(((-150, 300), (-104, 350), (-60, 310), (60, 320), (104, 350), (150, 296))):
        q = 4 * math.sin(T * 1.6 + i); tinta(ctx, abi([(dx * .42, -58), (dx * .7, -58 - h * .5), (dx + q, -58 - h)], 7), 6, mix(VERDE2, OCRE2, .4), k=i); acu(ctx, rot(cer([(-17, 0), (-11, -28), (11, -28), (17, 0), (11, 28), (-11, 28)], 5), .25 * math.copysign(1, dx), dx + q, -72 - h), ORO, OCRE2, 6, 4, 1, 0)
    acu(ctx, URNA, VERDE, VERDE2, 9, 6, 1, .25); acu(ctx, cer([(-62, 0), (-76, 60), (-60, 120), (0, 146), (60, 120), (76, 60), (62, 0), (0, -18)], 6), mix(LIMA, BLANCO, .5), LIMA, 10, 4, 1, .06)
    for d in (-1, 1): acu(ctx, np.concatenate([abi([(d * 15, -52), (d * 26, -200), (d * 46, -378)], 8), abi([(d * 58, -376), (d * 38, -200), (d * 29, -52)], 8)]), LIMA, VERDE, 11, 4, 1, 0); acu(ctx, cer([(d * 36, -378), (d * 40, -400), (d * 60, -402), (d * 68, -380), (d * 52, -368)], 5), LIMA, VERDE, 4, 4, 1, 0)
    acu(ctx, np.concatenate([abi([(-19, 2), (-17, -200), (-19, -408)], 8), abi([(19, -408), (17, -200), (19, 2)], 8)]), mix(LIMA, BLANCO, .45), LIMA, 12, 4.5, 1, 0); acu(ctx, cer([(-40, -414), (-30, -440), (0, -432), (30, -440), (40, -414), (22, -398), (-22, -398)], 6), LIMA, VERDE, 13, 4.5, 1, .1)
    tinta(ctx, np.array([(0, 0), (0, 60), (0, 128)]), 4, VERDE2)
    for i, (ox, oy) in enumerate(OVU):
        tinta(ctx, np.array([(0, oy - 8), (ox * .5, oy - 6), (ox * .7, oy)]), 4, VERDE2); q = sem if i == 0 else 0; acu(ctx, rot(cer([(-22, 0), (-14, -20), (12, -22), (24, 0), (12, 21), (-14, 20)], 6), 0, ox, oy), mix(BLANCO, PARDO, q), mix(hexc("#F4D9A8"), PARDO2, q), 14 + i, 4, 1, .05); ctx.new_path(); ctx.arc(ox, oy, 7, 0, PI2); ctx.set_source_rgba(*ROJO, .85 * (1 - q)); ctx.fill()
    if prog > .01:
        m = max(2, int(len(TUBO) * min(1, prog))); P = TUBO[:m]; tinta(ctx, P, 17, TINTA); tinta(ctx, P, 11, ROJO); ctx.new_path(); ctx.arc(*P[-1], 11, 0, PI2); ctx.set_source_rgb(*ORO); ctx.fill_preserve(); ctx.set_source_rgb(*TINTA); ctx.set_line_width(3.5); ctx.stroke()
    ctx.restore(); return lambda X, Y: (x + X * s, y + Y * s)


SEM = cer([(0, -1), (.34, -.45), (.48, .2), (.34, .78), (0, 1), (-.34, .78), (-.48, .2), (-.34, -.45)], 6)
def semilla(ctx, x, y, r, an=0, q=1.0, a=1.0, k=3): acu(ctx, rot(SEM, an, x, y, r), mix(BLANCO, hexc("#A0632F"), q), mix(hexc("#EED9A8"), PARDO2, q), k, max(3, r * .09), a, .15 if r > 24 else 0)


def corazon(ctx, x, y, R, a=1.0, hi=0.0, T=0, L=1.0, Rr=1.0, sl=1, sr=1, q=1.0):
    """Ovario de la manzana en corte: contorno, celdas y semillas."""
    C = [(0, -.50), (.20, -.52), (.42, -.28), (.45, .05), (.32, .34), (.10, .52), (0, .56)]; P = cer([(u * Rr, v) for u, v in C] + [(-u * L, v) for u, v in C[-2:0:-1]], 7) * R + np.array([x, y])
    if hi > .01: ruta(ctx, P); ctx.set_source_rgba(*ROJO, .25 * hi); ctx.fill(); tinta(ctx, P, 7 + 4 * hi + 2 * math.sin(T * 6) * hi, ROJO, a, True)
    else: tinta(ctx, P, 4, VERDE2, .8 * a, True)
    for d, f, n in ((-1, L, sl), (1, Rr, sr)):
        V = cer([(d * .04 * f, -.30), (d * .22 * f, -.20), (d * .30 * f, .04), (d * .20 * f, .28), (d * .04 * f, .36), (d * .09 * f, .04)], 6) * R + np.array([x, y]); acu(ctx, V, PULPA2, mix(PULPA2, OCRE2, .45), 5, 4, a, .25, d)
        if n: semilla(ctx, x + d * .165 * f * R, y + .03 * R, R * .155, -d * .12, q, a)
        else: semilla(ctx, x + d * .15 * f * R, y + .05 * R, R * .06, -d * .12, .2, a)


def corte_manzana(ctx, x, y, R, T=0, hi=0.0, pulpa=0.0, L=1.0, Rr=1.0, sl=1, sr=1, nucleo=1.0, c1=ROJO, c2=ROJO2, q=1.0):
    P = cuerpo(L, Rr) * R + np.array([x, y]); T_ = abi([(x, y - .74 * R), (x + .03 * R, y - .98 * R), (x + .12 * R, y - 1.2 * R)], 8); tinta(ctx, T_, R * .08, TINTA); tinta(ctx, T_, R * .05, PARDO); hojita(ctx, x + .05 * R, y - 1.04 * R, -.35, R * .58, 5)
    acu(ctx, P, c1, c2, 2, 6.5, 1, .1); I = (cuerpo(L, Rr) * np.array([.945, .945]) + np.array([0, .004])) * R + np.array([x, y]); acu(ctx, I, mix(PULPA, ORO, .25 * pulpa), mix(PULPA2, ORO, .3 * pulpa), 4, 2.5, 1, .05, 1)
    for d, f in ((-1, L), (1, Rr)):
        for u, v in ((.62, .0), (.52, .4), (.58, -.42), (.74, .22), (.72, -.2)): tinta(ctx, np.array([(x + d * u * f * R, y + v * R), (x + d * (u + .05) * f * R, y + (v + .035) * R)]), 3, OCRE2, .5)
    tinta(ctx, np.array([(x, y - .76 * R), (x, y - .6 * R), (x, y - .5 * R)]), 6, VERDE2, .8); ojo = cer([(x - .12 * R, y + .9 * R), (x - .07 * R, y + .72 * R), (x, y + .62 * R), (x + .07 * R, y + .72 * R), (x + .12 * R, y + .9 * R), (x, y + .88 * R)], 6); acu(ctx, ojo, hexc("#C9A15A"), PARDO, 6, 3.5, 1, .2)
    for d in (-1, 0, 1): acu(ctx, rot(cer([(-.035, 0), (0, .15), (.035, 0), (0, -.03)], 5), -d * .55, x + d * .07 * R, y + .88 * R, R), hexc("#B98A50"), PARDO2, 7 + d, 3, 1, .1)
    if nucleo > .01: corazon(ctx, x, y, R, nucleo, hi, T, L, Rr, sl, sr, q)
    return P


FR = [(0, -.86), (.34, -.92), (.70, -.76), (.84, -.40), (.74, .06), (.50, .52), (.24, .88), (0, 1.0)]
def pepitas():
    o = []
    for r in range(11):
        v = -.66 + r * .15; wd = float(np.interp(v, [p[1] for p in FR[3:]], [p[0] for p in FR[3:]])) if v > -.4 else .80; n = max(1, int(round(wd * 7)))
        for i in range(n): u = ((i + .5) / n * 2 - 1) * .93 if n > 1 else 0; u = math.sin(u * 1.35) / math.sin(1.35 * .93) * .93; o.append((u * wd + (.03 if r % 2 else -.03), v + .10 * (1 - u * u), max(.45, math.sqrt(max(0, 1 - u * u)))))
    return [(u, v, k) for u, v, k in o if v < .86]
PEP = pepitas()
def fresa(ctx, x, y, R, T=0, hi=0.0, a=1.0):
    P = cer(FR + [(-u, v) for u, v in FR[-2:0:-1]], 8) * R + np.array([x, y]); acu(ctx, P, hexc("#E4493A"), hexc("#A51F22"), 3, 6.5, a, .14)
    for i, (u, v, k) in enumerate(PEP):
        X, Y = x + u * R, y + v * R; r = R * .034; on = max(0, min(1, hi * 2.2 - (v + .7) * .7)); z = 1 + .55 * on + .12 * on * math.sin(T * 7 + i); ctx.save(); ctx.translate(X, Y); ctx.scale(k * z, z)
        ctx.new_path(); ctx.arc(0, r * .2, r * 1.5, 0, PI2); ctx.set_source_rgba(*VINO, .55 * a * (1 - .5 * on)); ctx.fill(); ctx.new_path(); ctx.move_to(0, -r * 1.25); ctx.curve_to(r * 1.1, -r * .2, r, r * 1.2, 0, r * 1.25); ctx.curve_to(-r, r * 1.2, -r * 1.1, -r * .2, 0, -r * 1.25); ctx.set_source_rgba(*mix(OCRE, hexc("#FFE45C"), on), a); ctx.fill_preserve(); ctx.set_source_rgba(*TINTA, a); ctx.set_line_width(2.6); ctx.stroke(); ctx.restore()
    ctx.new_path(); ctx.save(); ctx.translate(x - .42 * R, y - .42 * R); ctx.rotate(.35); ctx.scale(.09 * R, .24 * R); ctx.arc(0, 0, 1, 0, PI2); ctx.restore(); ctx.set_source_rgba(1, 1, 1, .35 * a); ctx.fill()
    T_ = abi([(x, y - .84 * R), (x + .04 * R, y - 1.1 * R), (x + .16 * R, y - 1.3 * R)], 8); tinta(ctx, T_, R * .07, TINTA, a); tinta(ctx, T_, R * .042, VERDE, a)
    for i, an in enumerate((2.95, .2, 2.45, .7, 1.95, 1.2)): hojita(ctx, x, y - .87 * R, an, R * (.60 if i < 2 else .5 if i < 4 else .42), 21 + i, a)


def lupa(ctx, x, y, r, dentro, a=1.0, mango=.8):
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.scale(a, a); ctx.set_line_cap(1); c, s = math.cos(mango), math.sin(mango)
    for lw, cc in ((46, TINTA), (36, PARDO), (10, hexc("#C98F55"))): ctx.set_source_rgb(*cc); ctx.set_line_width(lw); ctx.move_to(c * (r + 30), s * (r + 30)); ctx.line_to(c * (r + 150), s * (r + 150)); ctx.stroke()
    ctx.save(); ctx.new_path(); ctx.arc(0, 0, r, 0, PI2); ctx.clip(); ctx.set_source_rgb(*mix(PAPEL, BLANCO, .5)); ctx.paint(); dentro(); ctx.restore()
    for lw, cc in ((26, TINTA), (17, OCRE), (4, hexc("#FBE2A0"))): ctx.new_path(); ctx.arc(0, 0, r + 4, 0, PI2); ctx.set_source_rgb(*cc); ctx.set_line_width(lw); ctx.stroke()
    ctx.new_path(); ctx.arc(0, 0, r * .84, 3.5, 4.3); ctx.set_source_rgba(1, 1, 1, .7); ctx.set_line_width(11); ctx.stroke(); ctx.restore()


def rama(ctx, pts, w0=30, w1=12, k=3):
    P = abi(pts, 12); d = np.gradient(P, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]; w = np.linspace(w0, w1, len(P))[:, None] / 2; acu(ctx, np.concatenate([P + n * w, (P - n * w)[::-1]]), hexc("#A9794C"), PARDO2, k, 5, 1, .25); return P


def pajaro(ctx, x, y, s, T, vuela=1.0, baya=True, a=1.0):
    """Pájaro de perfil, mira a la derecha."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); f = math.sin(T * 13) * vuela
    acu(ctx, cer([(-120, 4), (-230, -34), (-262, -14), (-236, 6), (-262, 30), (-226, 40), (-116, 40)], 6), AZUL2, mix(AZUL2, TINTA, .4), 3, 5, a, .25)
    acu(ctx, rot(cer([(0, 0), (-.18, -.32), (-.46, -.84), (-.66, -1.0), (-.62, -.62), (-.56, -.28), (-.42, .06)], 7), .5 * f, 10, -18, 230, 230 * (.35 + .65 * (.5 + .5 * f))), AZUL2, mix(AZUL2, TINTA, .45), 4, 4.5, a, .2)
    acu(ctx, cer([(-140, 20), (-96, -38), (-20, -62), (50, -64), (96, -96), (146, -92), (168, -56), (150, -22), (108, 16), (50, 62), (-30, 74), (-100, 56)], 7), AZUL, AZUL2, 5, 6, a, .15)
    acu(ctx, cer([(150, -26), (110, 14), (50, 58), (-26, 68), (-40, 44), (30, 26), (84, -12), (120, -40)], 6), hexc("#F7D98A"), OCRE, 6, 0, a, .1)
    acu(ctx, cer([(160, -72), (212, -58), (222, -50), (210, -44), (162, -42)], 5), hexc("#6A5A48"), TINTA, 7, 4, a, 0)
    if baya: bayita(ctx, 236, -46, 26)
    ctx.new_path(); ctx.arc(130, -66, 12, 0, PI2); ctx.set_source_rgb(*BLANCO); ctx.fill(); ctx.arc(133, -66, 7.5, 0, PI2); ctx.set_source_rgb(*TINTA); ctx.fill()
    acu(ctx, rot(cer([(.05, .02), (-.16, -.36), (-.46, -.88), (-.70, -1.08), (-.72, -.72), (-.62, -.34), (-.40, .10), (-.14, .16)], 7), .55 * f - .1, 24, 2, 250, 250 * (.3 + .7 * (.5 + .5 * f))), mix(AZUL, BLANCO, .15), AZUL2, 8, 5.5, a, .25); ctx.restore()


def bayita(ctx, x, y, r, a=1.0): acu(ctx, np.stack([x + r * np.cos(np.linspace(0, PI2, 30)), y + r * np.sin(np.linspace(0, PI2, 30))], 1), ROJO, ROJO2, 4, max(3, r * .16), a, .1); ctx.new_path(); ctx.arc(x - r * .35, y - r * .35, r * .22, 0, PI2); ctx.set_source_rgba(1, 1, 1, .7 * a); ctx.fill()


def caepet(ctx, T, n=7, a=1.0, x0=90, x1=990, y0=480, y1=1650, L=92, v=.13):
    for i in range(n): ph = (T * v + i * .381) % 1; x = lerp(x0, x1, (i * .618 + .13) % 1) + 46 * math.sin(T * 1.3 + i * 2); petalo(ctx, x, lerp(y0, y1, ph), T * .8 + i * 1.7, L, 40 + i, a * min(1, ph * 8) * min(1, (1 - ph) * 8), .6 + .4 * abs(math.sin(T * 1.5 + i)))


# ---------- escenas
def scene(ctx, sc, p, t, w, T):
    q = lambda word, d=.45, off=-.1: ease((t - w(word) - off) / d)
    q0 = lambda s, d=.45: ease((t - s) / d)
    BOIL[0] = int(T * 5) % 3; hoja_papel(ctx, "Fragaria × ananassa" if sc == "fresa" else "De flor a fruta" if sc in ("bribe", "cta") else "Malus domestica"); ctx.rectangle(54, 54, W - 108, H - 108); ctx.clip()
    if sc == "hook":
        z = 1 + .05 * ease(t / 3); caepet(ctx, T + 3, 6, .95, y0=680, y1=1640); manzana(ctx, 470, 1190 + 6 * math.sin(T * 2), 335 * z, .05 * math.sin(T * 2.4), ojo=0)
        lx, ly = 715 + 16 * math.sin(T * 2.2), 1478 - 22 * math.sin(T * 1.7)
        def ojo():
            ctx.save(); ctx.rotate(-.12 + .05 * math.sin(T * 2)); manzana(ctx, 0, 330, 380, math.pi, tallo=0, k=2); ctx.restore()
        lupa(ctx, lx, ly, 190 + 14 * ease(t / 1.2), ojo, 1, .75); titulo(ctx, "TU MANZANA", "FUE UNA FLOR", 1, 528, 92, 112)
    elif sc == "turn":
        g = ease((t - .05) / .9); z = ease((t - .8) / 1.1); R = lerp(350, 415, z); y = lerp(1180, 1290, z); manzana(ctx, 540, y, R, math.pi * g)
        cx, cy = 540, y - .87 * R; fl = q("restos", .8, -.25)
        if fl > .01:
            for i, an in enumerate((-1.5, 1.5, -.95, .95, -.42, .42, 0)): petalo(ctx, cx + 20 * math.sin(an), cy + 6, an + .02 * math.sin(T * 2 + i), 275 * fl, 11 + i, .62 * fl, 1.0)
            pelitos(ctx, cx, cy, R * .20); sepalos(ctx, cx, cy + 8, R * .25)
        a = q("puntitas", .4); nota(ctx, 290, 640, "los sépalos,|ya secos", a * (1 - q("restos", .3, -.4)), (cx - 60, cy - 30), 58); titulo(ctx, "ESTO ES LO QUE", "QUEDÓ DE LA FLOR", q("restos", .4), 484, 64, 78)
    elif sc == "bee":
        rama(ctx, [(60, 1690), (260, 1600), (460, 1520), (600, 1400)], 46, 20); hojita(ctx, 250, 1606, -2.2, 240, 3); hojita(ctx, 400, 1548, .7, 230, 4); hojita(ctx, 180, 1640, .55, 200, 6)
        for dx, dy in ((330, 1420), (190, 1480)): tinta(ctx, abi([(300, 1580), ((300 + dx) / 2 + 10, (1580 + dy) / 2), (dx, dy)], 6), 9, VERDE2); acu(ctx, rot(cer([(-34, 26), (-44, -14), (-18, -52), (18, -54), (44, -14), (32, 28), (0, 40)], 6), -.1, dx, dy - 20), ROSA, ROSA2, 4, 5, 1, .15)
        flor_abierta(ctx, 640, 1210, 330, T); u = ease((t - .1) / 2.3); bx, by = lerp(-130, 470, u), lerp(700, 1010, u) + 26 * math.sin(T * 5) * (1 - .6 * u); 
        for i in range(7): uu = u - .05 - i * .055; (uu > 0) and grano(ctx, lerp(-130, 470, uu) - 40, lerp(700, 1010, uu) + 74 + 12 * math.sin(i * 2), 8 + i % 3 * 2, 1 - i * .11)
        abeja(ctx, bx, by, 1.75, T, 1, .22 * u); k = q("polen", .5)
        if k > .01:
            for i in range(8): an = i * .9; grano(ctx, 640 + 62 * math.cos(an) * k - 100 * (1 - k), 1200 + 46 * math.sin(an) * k - 120 * (1 - k), 12, k)
        titulo(ctx, "LLEGA EL POLEN", None, q("abeja", .4), 530, 92); nota(ctx, 330, 700, "viene de otro árbol", q("otro", .4), None, 56, ROJO2)
    elif sc == "tube":
        pr = ease((t - w("crece") + .2) / max(1.5, w("fondo") - w("crece") + .2)) if t > w("crece") - .2 else 0; fall = ease((t - .1) / max(.5, w("centro") - .1)); ctx.save(); ctx.rectangle(56, 56, W - 112, H - 112); ctx.clip(); z = lerp(1.1, 1.18, ease(p)); cam = lerp(0, -10, ease((t - w("baja")) / 2.2)); S = corte_flor(ctx, 540, 1250 + cam, z, T, pr)
        gx, gy = S(0, -452); grano(ctx, lerp(300, gx, fall), lerp(560, gy, fall ** 1.5), 27); ctx.restore()
        titulo(ctx, "AL POLEN", "LE CRECE UN TUBO", q("crece", .4) , 486, 62, 76); a = q("polen", .35, .1); nota(ctx, 230, 800, "polen", a, (gx - 22, gy), 56); X, Y = S(0, -190); nota(ctx, 850, 1510, "el tubo", q("tubo", .4), S(*TUBO[min(len(TUBO) - 1, int(len(TUBO) * min(.9, pr)))]), 56); X, Y = S(46, 52)
        nota(ctx, 220, 1540, "óvulos", q("fondo", .35, -.3), S(-46, 108), 56)
    elif sc == "meet":
        m = q("juntan", .7, -.2); s_ = q("semilla", .6, -.45); ctx.save(); ctx.rectangle(56, 56, W - 112, H - 112); ctx.clip(); acu(ctx, cer([(40, 850), (200, 730), (540, 690), (880, 730), (1060, 860), (1080, 1300), (900, 1600), (540, 1690), (180, 1600), (20, 1300)], 9), mix(LIMA, BLANCO, .6), LIMA, 7, 7, 1, .06); rr = 255 + 10 * math.sin(T * 3)
        tinta(ctx, abi([(1000, 1200), (900, 1190), (800, 1170)], 6), 40, TINTA); tinta(ctx, abi([(1000, 1200), (900, 1190), (800, 1170)], 6), 28, VERDE)
        E = rot(cer([(-1, .05), (-.72, -.66), (0, -.92), (.74, -.64), (1, .04), (.72, .68), (0, .92), (-.72, .7)], 8), 0, 580, 1160, rr); acu(ctx, E, mix(hexc("#FFF3DC"), hexc("#A0632F"), s_), mix(hexc("#F0CD96"), PARDO2, s_), 5, 8, 1, .1); I = rot(cer([(-1, 0), (-.7, -.7), (0, -1), (.7, -.7), (1, 0), (.7, .7), (0, 1), (-.7, .7)], 7), 0, 560, 1160, 120 + 12 * s_); acu(ctx, I, mix(ROSA, LIMA, s_), mix(ROJO, VERDE2, s_), 6, 6, 1, .15)
        if s_ > .3: hojita(ctx, 560, 1210, -1.95, 150 * s_, 8, s_); hojita(ctx, 560, 1210, -1.1, 150 * s_, 9, s_)
        u = ease((t + .2) / max(.6, w("juntan") + .25)); P = abi([(-40, 760), (110, 800), (200, 900), (250, 1020), (340, 1110), (446, 1150)], 16); k_ = max(2, int(len(P) * min(1, .45 + .55 * u))); tinta(ctx, P[:k_], 66, TINTA); tinta(ctx, P[:k_], 50, ROJO); tinta(ctx, P[:k_], 12, ROSA); ctx.new_path(); ctx.arc(*P[k_ - 1], 32, 0, PI2); ctx.set_source_rgb(*ORO); ctx.fill_preserve(); ctx.set_source_rgb(*TINTA); ctx.set_line_width(6); ctx.stroke()
        if 0 < m < 1:
            for i in range(14): an = i * PI2 / 14; ctx.set_source_rgba(*ORO, 1 - m); ctx.set_line_width(12); ctx.move_to(560 + math.cos(an) * (130 + 150 * m), 1160 + math.sin(an) * (130 + 150 * m)); ctx.line_to(560 + math.cos(an) * (180 + 210 * m), 1160 + math.sin(an) * (180 + 210 * m)); ctx.stroke()
        ctx.restore(); titulo(ctx, "AQUÍ EMPIEZA", "UNA SEMILLA", s_, 500, 70, 92); nota(ctx, 740, 1540, "el óvulo", q("óvulo", .35) * (1 - s_), (640, 1290), 58); nota(ctx, 250, 1420, "el tubo|del polen", q0(.1, .35) * (1 - s_), (232, 985), 52); nota(ctx, 700, 1560, "futura planta", s_, (590, 1160), 56)
    elif sc == "swell":
        h = ease((t - w("abajo") + .7) / 1.9); fa = w("suelta"); R = lerp(92, 330, h); y = lerp(1120, 1200, h); st = np.concatenate([abi([(526, y + R * .6), (522, 1500), (510, 1690)], 8), abi([(548, 1690), (556, 1500), (554, y + R * .6)], 8)]); acu(ctx, st, VERDE, VERDE2, 2, 5, 1, .2); hojita(ctx, 524, 1560, 2.75, 300, 3); hojita(ctx, 550, 1520, .3, 300, 4); top = y - R * .87
        for i, an in enumerate((-1.5, 1.5, -.95, .95, -.42, .42)):
            u = max(0, (t - fa - .12 * i) / 1.9); d = math.copysign(1, an)
            if u <= 0: petalo(ctx, 540 + 30 * math.sin(an), top + 8, an + .02 * math.sin(T * 2 + i), 400, 11 + i)
            elif u < 1.25: petalo(ctx, 540 + d * (60 + 330 * min(1, u) * (.6 + .15 * i)) + 50 * math.sin(u * 7 + i), top - 120 + 820 * u * u, an + d * 2.2 * u + .5 * math.sin(u * 6), 340, 11 + i, max(0, min(1, (1.25 - u) * 4)), .55 + .45 * abs(math.cos(u * 5 + i)))
        manzana(ctx, 540, y, R, math.pi, VERDE if h < 1 else VERDE, VERDE2, tallo=0, sy=lerp(1.25, 1, h), seco=.15 + .5 * h)
        for i in range(8): an = -1.9 + i * .54; L = 330 * (1 - .6 * h) ; (h < .9) and tinta(ctx, abi([(540, top), (540 + math.sin(an) * L * .35, top - L * .45), (540 + math.sin(an) * L * .6, top - L * .78)], 5), 5, mix(VERDE2, OCRE2, .4), 1 - h)
        for d in (-1, 1): arrow(ctx, 540 + d * (R + 30), y, 110 * min(1, h * 3), 0 if d > 0 else math.pi, ROJO, min(1, h * 3) * (1 if h < .98 else .9), 24)
        titulo(ctx, "CAEN LOS PÉTALOS", None, q("pétalos", .4) * (1 - q("abajo", .3, -.35)), 530, 88); titulo(ctx, "LA BASE SE HINCHA", None, q("abajo", .4, .05), 530, 88)
    elif sc == "truth":
        hi = q("fruto", .5); pu = q("muerdes", .4) * (1 - hi); corte_manzana(ctx, 540, 1110, 365, T, hi, pu); b = q("botas", .5, -.35)
        nota(ctx, 300, 1620, "la base de la|flor, que engordó", q("base", .4) * (1 - q("verdad", .3)), (300, 1250), 54); nota(ctx, 760, 1640, "el corazón", q("corazón", .4), (610, 1255), 62, ROJO2)
        if b > .01:       # el corazón mordido
            ctx.save(); ctx.translate(250, 1640); ctx.rotate(-.25 * b + .03 * math.sin(T * 5)); ctx.scale(b, b); acu(ctx, cer([(-74, -112), (0, -98), (74, -112), (62, -72), (26, -30), (22, 26), (54, 74), (66, 104), (0, 94), (-66, 104), (-54, 74), (-22, 26), (-26, -30), (-62, -72)], 6), PULPA, PULPA2, 4, 5, 1, .15)
            for yy, d in ((-106, 1), (100, -1)): acu(ctx, cer([(-76, yy), (0, yy + 12 * d), (76, yy), (66, yy + 24 * d), (0, yy + 32 * d), (-66, yy + 24 * d)], 5), ROJO, ROJO2, 5, 4, 1, .1)
            semilla(ctx, 0, 0, 24, .1); tinta(ctx, abi([(0, -104), (6, -140), (22, -168)], 5), 11, PARDO2); ctx.restore()
        titulo(ctx, "LO QUE MUERDES", "NO ES EL FRUTO", q("muerdes", .4) * (1 - q("fruto", .3)), 490, 66, 82); titulo(ctx, "EL FRUTO DE VERDAD", "ES LO QUE BOTAS", q("fruto", .4, .1), 490, 62, 82)
    elif sc == "fresa":
        hi = q("puntitos", 1.0, -.2); fresa(ctx, 500, 1215, 395 + 6 * math.sin(T * 2), T, hi); nota(ctx, 800, 1600, "lo rojo: otra vez,|la base de la flor", q("rojo", .4) * (1 - hi), (600, 1430), 50)
        def una():
            acu(ctx, cer([(-300, -60), (0, -90), (300, -60), (300, 300), (-300, 300)], 6), hexc("#E4493A"), hexc("#A51F22"), 3, 0, 1, .1); acu(ctx, cer([(-96, 24), (0, -30), (96, 24), (70, 130), (0, 158), (-70, 130)], 6), VINO, hexc("#8E1B1F"), 3, 4, 1, .2); semilla(ctx, 0, 22, 104, .08, .0, 1, 5); acu(ctx, rot(SEM, .08, 0, 22, 104), hexc("#FFE06A"), OCRE, 5, 6, 1, .15); tinta(ctx, abi([(-8, -80), (-22, -112), (-10, -142)], 5), 7)
        lupa(ctx, 785, 1490, 150, una, ease((t - w("puntitos") - .25) / .5), .8); titulo(ctx, "LO ROJO", "NO ES EL FRUTO", q("rojo", .4, .1) * (1 - q("frutos", .3)), 490, 70, 84); titulo(ctx, "CADA PUNTITO", "ES UN FRUTO", q("frutos", .4, .1), 490, 70, 88); nota(ctx, 255, 1620, "unos 200", q("doscientos", .35, -.3), None, 76, ROJO2)
    elif sc == "chueca":
        c = ease((t - w("chueca") + .35) / .9); ab = q("faltó", .4, -.2); L = lerp(1, .66, c); an = -.13 * c; ctx.save(); ctx.translate(560, 1140); ctx.rotate(an); ctx.translate(-560, -1140)
        if ab < .02: manzana(ctx, 560, 1140, 385, 0, L=L, Rr=1, ojo=0)
        else:
            corte_manzana(ctx, 560, 1140, 385, T, 0, 0, L, 1, 0, 1)
            if ab < .98: ctx.push_group(); manzana(ctx, 560, 1140, 385, 0, L=L, Rr=1, ojo=0); ctx.pop_group_to_source(); ctx.paint_with_alpha(1 - ab)
        ctx.restore(); titulo(ctx, "¿MANZANA CHUECA?", None, q0(.1, .35) * max(0, 1 - 2 * ab), 530, 92); titulo(ctx, "LE FALTÓ POLEN", None, max(0, 2 * ab - 1), 530, 96, c2=ROJO2)
        nota(ctx, 250, 1600, "sin semilla:|crece menos", q("menos", .4), (500, 1180), 54, ROJO2); nota(ctx, 800, 1640, "con semilla:|crece más", q("menos", .4, .25), (632, 1150), 54, VERDE3)
    elif sc == "ripe":
        r = ease((t - w("pinta") + .5) / 1.3); s_ = ease((t - w("semillas") + .1) / 1.0); P = rama(ctx, [(40, 700), (300, 660), (620, 690), (1040, 640)], 44, 24); hojita(ctx, 420, 676, 2.1, 300, 3); hojita(ctx, 690, 690, .95, 320, 4); hojita(ctx, 250, 664, 1.5, 230, 6); c1 = mix(LIMA, ORO, r * 2) if r < .5 else mix(ORO, ROJO, r * 2 - 1); c2 = mix(VERDE2, hexc('#D9822B'), r * 2) if r < .5 else mix(hexc('#D9822B'), ROJO2, r * 2 - 1); tinta(ctx, abi([(560, 690), (556, 750), (540, 830)], 6), 15, PARDO2)
        sw = .025 * math.sin(T * 1.7); corta = ease((t - w("semillas") + .25) / .45) * (1 - ease((t - w("pinta") + .45) / .4)); c2_ = ease((t - w("semillas") + .25) / .45)
        ctx.save(); ctx.translate(560, 690); ctx.rotate(sw); ctx.translate(-560, -690)
        if corta < .02: manzana(ctx, 540, 1130, 350, 0, c1, c2, ojo=0, hoja=False)
        else:
            corte_manzana(ctx, 540, 1130, 350, T, 0, 0, c1=c1, c2=c2, q=s_)
            if corta < .98: ctx.push_group(); manzana(ctx, 540, 1130, 350, 0, c1, c2, ojo=0, hoja=False); ctx.pop_group_to_source(); ctx.paint_with_alpha(1 - corta)
        ctx.restore(); hojita(ctx, 250, 690, .9, 330, 5, 1 - r); hojita(ctx, 860, 680, 2.0, 330, 7, 1 - r)
        titulo(ctx, "VERDE Y DURA", None, q("verde", .4) * max(0, 1 - 2 * c2_), 540, 96, c2=ROJO2); titulo(ctx, "SEMILLAS LISTAS", None, max(0, 2 * corta - 1), 540, 92); titulo(ctx, "ROJA Y DULCE", None, q("pinta", .4, .15), 540, 100); nota(ctx, 540, 1640, "para que nadie la toque", q("nadie", .4) * max(0, 1 - 2 * c2_), None, 58, VERDE3); nota(ctx, 800, 1640, "ya están maduras", corta, (600, 1160), 54)
    elif sc == "bribe":
        ctx.save(); ctx.rectangle(56, 56, W - 112, H - 112); ctx.clip(); acu(ctx, np.concatenate([abi([(-200, 1560), (300, 1520), (640, 1548), (1280, 1500)], 9), np.array([(1280, 2100), (-200, 2100)])]), hexc("#D9B887"), hexc("#A67C4C"), 3, 6, 1, .15)
        rama(ctx, [(40, 930), (180, 940), (330, 980)], 34, 14)
        for i, (x, y) in enumerate(((150, 1050), (230, 1080), (300, 1060))): tinta(ctx, abi([(x + 6, 950), (x + 4, 1000), (x, y - 26)], 5), 6, VERDE2); bayita(ctx, x, y, 40)
        hojita(ctx, 120, 936, 2.4, 170, 4); hojita(ctx, 260, 962, -.5, 190, 5); u = ease((t - .2) / 3.4); x, y = lerp(330, 720, u), 1010 - 60 * math.sin(u * math.pi) + 12 * math.sin(T * 5); sl = w("semillas") - .3
        for i in range(4):
            u0 = (t - sl + .5 - i * .42); X = 400 + i * 158; Y1 = 1545 - 6 * (i % 2)
            if u0 > 0:
                f = min(1, u0 / .75); g = ease((u0 - .8) / .8); semilla(ctx, X, lerp(1100, Y1 + 24, f * f), 26, f * 4 + i, 1)
                if g > .02: tinta(ctx, abi([(X, Y1 + 10), (X + 4, Y1 - 60 * g), (X, Y1 - 120 * g)], 5), 11, VERDE2); hojita(ctx, X, Y1 - 116 * g, -2.5, 96 * g, 3 + i); hojita(ctx, X, Y1 - 116 * g, -.6, 96 * g, 5 + i)
        pajaro(ctx, x, y, 1.35, T, 1, t < w("dulce") + .2); ctx.restore(); titulo(ctx, "LA FRUTA", "ES UN SOBORNO", 1 if t > .05 else q0(0, .2), 500, 72, 94)
    elif sc == "cta":
        m = .5 + .5 * math.sin(T * 3); manzana(ctx, 305, 1140 - 14 * m, 210, 0, ojo=0); fresa(ctx, 785, 1120 - 14 * (1 - m), 235, T, .5 + .5 * math.sin(T * 2)); titulo(ctx, "¿CUÁL TE", "SORPRENDIÓ MÁS?", 1, 540, 84, 100); nota(ctx, 305, 1480, "la manzana", q("manzana", .35), None, 64, ROJO2); nota(ctx, 785, 1480, "la fresa", q("fresa", .35), None, 64, ROJO2); letra(ctx, 540, 1480, "o", 60, TINTA, q("fresa", .3), 1); nota(ctx, 540, 1640, "Cuéntame abajo", q("leo", .35, -.3), None, 60)


# ---------- papel envejecido
_r = np.random.default_rng(6); _n = lambda d, s: cv2.resize(_r.normal(0, 1, (H // d + 2, W // d + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * s
_t = 244 + _n(1, 3.2) + _n(4, 2.2) + _n(40, 4.0) + _n(160, 4.5); _y, _x = np.mgrid[0:H, 0:W]; _v = np.clip(np.maximum(np.abs(_x / W - .5), np.abs(_y / H - .5)) * 2 - .8, 0, .2) / .2
TEX = np.stack([_t - 34 * _v ** 2, _t - 22 * _v ** 2, _t + 3 - 12 * _v ** 2, np.full((H, W), 255.)], 2); TEX = np.clip(TEX, 0, 255).astype(np.uint8)
N.POST = lambda fr, tt: cv2.multiply(fr, TEX, scale=1 / 247)
N.scene = scene
if __name__ == "__main__": N.main()
