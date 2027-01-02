#!/usr/bin/env python3
"""¿Cómo suena una guitarra? Gráfico abstracto: colores planos, círculos y una guitarra dibujada con sus medidas reales (en mm)."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, cairocffi as cairo
from shapely.geometry import Polygon
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/guitarra.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "delgada", "electrica", "puente", "tapa", "aire", "energia", "notas", "traste", "prueba", "cta"]
N.MUSIC_SEED = 205; N.MOOD = "cuerdas"; N.HITS = [("delgada", "madera"), ("energia", "energía")]
N.ENERGY = dict(hook=2, delgada=2, electrica=1, puente=2, tapa=3, aire=2, energia=3, notas=1, traste=1, prueba=1, cta=3)
N.NOTES = [("hook", None, 0.02, 40, 2.0, 24, 108), ("hook", None, .06, 47, 2, 24, 100), ("hook", None, .10, 52, 2, 24, 100), ("hook", None, .14, 55, 2, 24, 98), ("hook", None, .18, 59, 2, 24, 98), ("hook", None, .22, 64, 2, 24, 100),
           ("notas", "gruesa", .35, 40, 2.2, 24, 118), ("notas", "delgada", .4, 64, 2.0, 24, 112), ("traste", None, .1, 40, 1.6, 24, 112), ("traste", "octava", .35, 52, 2.2, 24, 118), ("prueba", "quinta", .3, 45, 2.0, 24, 118), ("prueba", "pierden", .3, 45, 1.4, 24, 84)]
CORAL, CIRU, CREMA, AMA, CIAN, TEAL, NARA, MAG, AZUL, LILA, MAD, MAD2 = map(hexc, ("#FF5A4F", "#240A2C", "#FFF1DC", "#FFD21F", "#55DFF7", "#0B7F84", "#FF9A3D", "#B81E5B", "#2747D9", "#8C5BD6", "#F0A04B", "#D97A2B"))
mezcla = lambda a, b, f: tuple(lerp(x, y, max(0, min(1, f))) for x, y in zip(a, b))
FACE = "Anton"


# ---------- utilidades gráficas
def texto(ctx, x, y, t, size, col, a=1.0, mx=960, anchor="c"):
    if a <= .01: return
    font(ctx, size, FACE); w = ctx.text_extents(t)[4]
    if w > mx: size *= mx / w; font(ctx, size, FACE); w = ctx.text_extents(t)[4]
    ctx.set_source_rgba(*col, min(1, a)); ctx.move_to(x - (w / 2 if anchor == "c" else 0), y + (1 - min(1, a)) * 24); ctx.show_text(t)


def tit(ctx, l1, l2, a=1.0, c1=CREMA, c2=AMA, y=560, s1=104, s2=134):
    texto(ctx, 540, y, l1, s1, c1, a); l2 and texto(ctx, 540, y + s2 * 1.14, l2, s2, c2, a)


def ficha(ctx, x, y, t, a=1.0, bg=CREMA, fg=CIRU, fg2=CORAL, size=50):
    if a <= .01: return
    L = t.split("|"); font(ctx, size, FACE); ws = [ctx.text_extents(l)[4] for l in L]; w = max(ws) + size * .95; h = size * (1.3 * len(L) + .45); x = max(w / 2 + 44, min(W - w / 2 - 44, x)); s = .75 + .25 * a
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); rrect(ctx, -w / 2, -h / 2, w, h, 14); ctx.set_source_rgba(*bg, a); ctx.fill()
    for i, l in enumerate(L): ctx.set_source_rgba(*(fg if i == 0 else fg2), a); ctx.move_to(-ws[i] / 2, -h / 2 + size * (1.3 * i + 1.27)); font(ctx, size, FACE); ctx.show_text(l)
    ctx.restore()


def disco(ctx, x, y, r, col, a=1.0): ctx.new_path(); ctx.arc(x, y, max(0, r), 0, PI2); ctx.set_source_rgba(*col, a); ctx.fill()
def aro(ctx, x, y, r, col, lw, a=1.0, dash=None):
    if r <= 0 or a <= .01: return
    ctx.new_path(); ctx.arc(x, y, r, 0, PI2); ctx.set_source_rgba(*col, a); ctx.set_line_width(lw); dash and ctx.set_dash(dash); ctx.stroke(); ctx.set_dash([])


def linea(ctx, P, col, lw, a=1.0, cap=1):
    ctx.new_path(); ctx.set_line_cap(cap); ctx.set_line_join(1)
    for q_ in P: ctx.line_to(*q_)
    ctx.set_source_rgba(*col, a); ctx.set_line_width(lw); ctx.stroke()


def fondo(ctx, c0, c1, x, y, n=7, r0=170, dr=190, T=0, amp=12):
    """Círculos concéntricos planos que respiran con la música."""
    ctx.set_source_rgb(*c0); ctx.paint()
    for i in range(n, 0, -1): disco(ctx, x, y, r0 + dr * (i - 1) + amp * math.sin(T * 2.4 - i * .8), mezcla(c0, c1, (n - i + 1) / n))


def flecha(ctx, x, y, L, ang, col, a=1.0, th=26):
    if a <= .01 or L < 10: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang); hd = min(56, L * .55); poly(ctx, [(0, -th / 2), (L - hd, -th / 2), (L - hd, -th * 1.3), (L, 0), (L - hd, th * 1.3), (L - hd, th / 2), (0, th / 2)]); ctx.set_source_rgba(*col, a); ctx.fill(); ctx.restore()


def curva(pts, n=12, cierra=True):
    P = [np.array(p, float) for p in pts]; P = ([P[-1]] + P + P[:2]) if cierra else ([2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]); o = []; ts = np.linspace(0, 1, n, endpoint=False)[:, None]
    for i in range(1, len(P) - 2): a, b, c, d = P[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * ts + (2 * a - 5 * b + 4 * c - d) * ts ** 2 + (3 * b - a - 3 * c + d) * ts ** 3))
    return np.concatenate(o + ([] if cierra else [P[-2][None]]))


def cuerda(ctx, x0, y0, x1, y1, A, T, col=CREMA, lw=4, modo=1, f=18, rastro=True, a=1.0, velo=.20):
    """Cuerda que vibra entre dos puntos fijos: velo con la zona que barre, fantasmas y la línea del instante."""
    d = np.array([x1 - x0, y1 - y0], float); L = np.hypot(*d); d /= L; n = np.array([-d[1], d[0]]); u = np.linspace(0, 1, 46); forma = np.sin(modo * math.pi * u); base = np.array([x0, y0]) + np.outer(u * L, d)
    G = lambda k: base + np.outer(forma * A * k, n)
    if A > 1.5 and rastro:
        ctx.new_path(); [ctx.line_to(*p) for p in G(1)]; [ctx.line_to(*p) for p in G(-1)[::-1]]; ctx.close_path(); ctx.set_source_rgba(*col, velo * a); ctx.fill()
        for k in (-1, -.55, .55, 1): linea(ctx, G(k), col, max(1, lw * .5), .5 * a)
    linea(ctx, G(math.sin(T * f)), col, lw, a)


# ---------- guitarra en milímetros: origen en el traste 12 (unión de mástil y caja), y hacia abajo; tiro de 650 mm
_d = [(0, 0), (62, 2), (112, 22), (139, 72), (138, 122), (122, 172), (117, 212), (134, 262), (168, 312), (185, 370), (172, 432), (124, 474), (60, 489)]
CAJA = curva(_d + [(0, 491)] + [(-x, y) for x, y in _d[::-1][:-1]], 10); POLI = Polygon(CAJA)
TRASTE = lambda n: -325 + 650 * (1 - 2 ** (-n / 12)); HOYO = (0, 152); RB = 43; PUENTE = 325
XS = lambda i, y: (i - 2.5) * lerp(8.6, 11.6, (y + 325) / 650)
LWS = (3.6, 3.0, 2.5, 2.1, 1.7, 1.4)        # de la sexta (grave, a la izquierda) a la primera


def traza(ctx, P):
    ctx.new_path(); [ctx.line_to(*p) for p in P]; ctx.close_path()


def contorno(k):
    g = POLI.buffer(-k); g = max(g.geoms, key=lambda x: x.area) if g.geom_type == "MultiPolygon" else g; return np.array(g.exterior.coords)


def guitarra(ctx, x, y, s, rot=0.0, T=0, A=(0,) * 6, tapa=MAD, aro_=AMA, borde=CIRU, mastil=CIRU, pulso=0.0, hoyo=CIRU, cols=(CREMA,) * 6, f=18, cabeza=True, puente=CIRU, trastes=True, cuerdas=True, pica=None, velo=.2):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    if pulso: ctx.save(); k = 1 + .018 * pulso * math.sin(T * f); ctx.translate(0, 245); ctx.scale(k, k); ctx.translate(0, -245)
    traza(ctx, CAJA); ctx.set_source_rgb(*borde); ctx.fill_preserve(); ctx.set_line_width(13); ctx.set_line_join(1); ctx.stroke(); traza(ctx, CAJA); ctx.set_source_rgb(*tapa); ctx.fill()
    ctx.save(); traza(ctx, CAJA); ctx.clip(); ctx.set_source_rgb(*mezcla(tapa, (0, 0, 0), .10)); ctx.rectangle(0, -10, 200, 520); ctx.fill(); ctx.restore()      # mitad en sombra: corte gráfico
    for r, c, lw in ((RB + 15, aro_, 9), (RB + 15, borde, 2.2)): aro(ctx, *HOYO, r, c, lw, dash=[5, 5] if lw < 3 else None)
    disco(ctx, *HOYO, RB, hoyo)
    if pulso: ctx.restore()
    # mástil y cabeza
    poly(ctx, [(-27, -326), (27, -326), (32.5, 104), (-32.5, 104)]); ctx.set_source_rgb(*mastil); ctx.fill()
    if cabeza:
        poly(ctx, [(-28, -324), (-37, -352), (-37, -500), (-20, -516), (20, -516), (37, -500), (37, -352), (28, -324)]); ctx.set_source_rgb(*aro_); ctx.fill()
        for d in (-1, 1):
            for k in range(3): rrect(ctx, d * 47 - 9, -386 - k * 46, 18, 20, 7); ctx.set_source_rgb(*borde); ctx.fill(); disco(ctx, d * 17, -376 - k * 46, 5, borde)
    if trastes:
        for n in range(0, 20): yy = TRASTE(n); h = lerp(26, 32, (yy + 325) / 430); linea(ctx, [(-h, yy), (h, yy)], CREMA if n == 0 else aro_, 5 if n == 0 else 1.8, 1 if n == 0 else .75, 0)
    rrect(ctx, -86, PUENTE - 9, 172, 28, 7); ctx.set_source_rgb(*puente); ctx.fill(); rrect(ctx, -42, PUENTE - 3, 84, 5, 2); ctx.set_source_rgb(*CREMA); ctx.fill()
    if cuerdas:
        for i in range(6): cuerda(ctx, XS(i, -325), -325, XS(i, 325), 325, A[i], T + i * .13, cols[i], LWS[i], f=f + i * 1.7, velo=velo)
    if pica: pica()
    ctx.restore()


def dedo(ctx, x, y, s=1.0, rot=0.0, piel=CREMA, una=CORAL, borde=None):
    """Dedo geométrico; la yema queda en (x, y) y apunta hacia abajo."""
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); rrect(ctx, -46, -420, 92, 420, 46); ctx.set_source_rgb(*piel); ctx.fill_preserve()
    if borde: ctx.set_source_rgb(*borde); ctx.set_line_width(8); ctx.stroke()
    ctx.new_path(); rrect(ctx, -29, -86, 58, 70, 27); ctx.set_source_rgb(*una); ctx.fill()
    for k in (0, 1): linea(ctx, [(-22, -190 - k * 18), (22, -190 - k * 18)], una, 6, .5)
    ctx.restore()


def volumen(ctx, x, y, w, niv, a=1.0, col=CORAL, off=CREMA, n=12, h=150):
    """Barras de volumen crecientes."""
    if a <= .01: return
    for i in range(n): hh = h * (.22 + .78 * i / (n - 1)); g = w / n; on = max(0, min(1, niv * n - i)); rrect(ctx, x - w / 2 + i * g + 5, y - hh, g - 10, hh, 6); ctx.set_source_rgba(*mezcla(off, col, on), a * (.28 + .72 * on)); ctx.fill()


def puntos(ctx, x0, y0, x1, y1, nx, ny, desp, col, r=7, a=1.0):
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)); D = desp(X, Y); ctx.set_source_rgba(*col, a)
    for x, y in zip((X + D).ravel(), Y.ravel()): ctx.new_sub_path(); ctx.arc(x, y, r, 0, PI2)
    ctx.fill()


def ondas(ctx, x, y, T, col, r0, r1, n=4, a=1.0, v=.6, lw=16, a0=0, a1=PI2):
    for i in range(n):
        u = (T * v + i / n) % 1; ctx.new_path(); ctx.arc(x, y, lerp(r0, r1, u), a0, a1); ctx.set_source_rgba(*col, a * (1 - u) * min(1, u * 8)); ctx.set_line_width(lw * (1 - .5 * u)); ctx.set_line_cap(1); ctx.stroke()


_d2 = [(-34, 70), (-96, 44), (-152, 92), (-128, 186), (-168, 296), (-122, 392), (8, 414), (126, 376), (170, 262), (112, 178), (98, 88), (38, 74)]
ELEC = curva(_d2, 10)
def electrica(ctx, x, y, s, rot, T, A):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); traza(ctx, ELEC); ctx.set_source_rgb(*CIRU); ctx.set_line_width(14); ctx.set_line_join(1); ctx.stroke(); traza(ctx, ELEC); ctx.set_source_rgb(*CORAL); ctx.fill()
    ctx.save(); traza(ctx, ELEC); ctx.clip(); ctx.set_source_rgb(*mezcla(CORAL, CIRU, .16)); ctx.rectangle(0, 0, 220, 460); ctx.fill(); ctx.restore()
    poly(ctx, [(-25, -326), (25, -326), (30, 120), (-30, 120)]); ctx.set_source_rgb(*CIRU); ctx.fill()
    poly(ctx, [(-26, -324), (-34, -350), (-44, -486), (30, -506), (30, -350), (26, -324)]); ctx.set_source_rgb(*AMA); ctx.fill()
    for k in range(6): rrect(ctx, -60 - k * 1.3, -372 - k * 22, 18, 13, 5); ctx.set_source_rgb(*CREMA); ctx.fill(); disco(ctx, -26 + k * 3, -366 - k * 22, 4, CIRU)
    for n in range(0, 21): yy = TRASTE(n); linea(ctx, [(-27, yy), (27, yy)], CREMA if n == 0 else AMA, 5 if n == 0 else 1.8, 1 if n == 0 else .75, 0)
    for yy in (170, 252): rrect(ctx, -44, yy - 14, 88, 28, 8); ctx.set_source_rgb(*CIRU); ctx.fill(); [disco(ctx, XS(i, yy), yy, 3.2, CREMA) for i in range(6)]
    rrect(ctx, -46, 314, 92, 24, 6); ctx.set_source_rgb(*CREMA); ctx.fill()
    for k, (kx, ky) in enumerate(((96, 300), (78, 346))): disco(ctx, kx, ky, 15, AMA); linea(ctx, [(kx, ky), (kx + 9, ky - 9)], CIRU, 4)
    for i in range(6): cuerda(ctx, XS(i, -325), -325, XS(i, 325), 325, A, T + i * .13, CREMA, LWS[i], f=18 + i * 1.7)
    ctx.restore()


# ---------- corte de la guitarra de lado
def lado(ctx, T, y0, A, rock, temb, hueco=False, xh=None):
    """Cuerda, puente, tapa y caja vistos de lado. y0 = altura de la tapa."""
    f = 13; pb = 700; ang = .10 * rock * math.sin(T * f)
    tapa = lambda x: y0 + temb * 26 * math.sin(T * f) * math.exp(-((x - pb) / 260) ** 2)
    x0, x1 = 90, 990
    rrect(ctx, x0, y0 + 10, x1 - x0, 360, 26); ctx.set_source_rgb(*MAD2); ctx.fill(); rrect(ctx, x0 + 26, y0 + 20, x1 - x0 - 52, 324, 14); ctx.set_source_rgb(*mezcla(CIRU, AZUL, .18)); ctx.fill()
    xs = np.arange(x0, x1 + 1, 10); seg = [(x0, xh[0]), (xh[1], x1)] if hueco else [(x0, x1)]
    for a_, b_ in seg:
        X = [x for x in xs if a_ <= x <= b_]; ctx.new_path(); [ctx.line_to(x, tapa(x) - 13) for x in X]; [ctx.line_to(x, tapa(x) + 17) for x in X[::-1]]; ctx.close_path(); ctx.set_source_rgb(*AMA); ctx.fill()
    return pb, tapa, ang


def scene(ctx, sc, p, t, w, T):
    q = lambda word, d=.45, off=-.12: ease((t - w(word) - off) / d)
    ctx.set_line_join(1); ctx.set_dash([])
    if sc == "hook":
        fondo(ctx, CORAL, MAG, 430, 1210, 6, 420, 170, T, 16); k = 11 * (1 + .25 * math.sin(T * 5))
        z = 1.95 + .05 * ease(p); guitarra(ctx, 660, 1045, z, 1.06, T, [k] * 6, f=17)
        tit(ctx, "LAS CUERDAS", "CASI NO SUENAN", 1, CREMA, AMA, 560, 120, 150)
        m = q("casi", .3); ctx.save(); rrect(ctx, 650, 1465, 370, 250, 22); ctx.set_source_rgba(*CIRU, m); ctx.fill(); ctx.restore(); volumen(ctx, 835, 1690, 320, .10 + .03 * math.sin(T * 9), m, AMA, CREMA, 11, 130); texto(ctx, 835, 1535, "VOLUMEN", 50, CREMA, m)
    elif sc == "delgada":
        b = q("escuchas", .5, -.25)
        if t < w("escuchas") - .25:
            fondo(ctx, CIRU, hexc("#431553"), 540, 1180, 6, 150, 170, T, 8); sx = 540 + 92 * math.sin(T * 9)
            r_ = lambda X, Y: 46 * np.exp(-((X - sx) / 62) ** 2) * np.sign(X - sx)
            puntos(ctx, 90, 800, 990, 1560, 16, 14, r_, CIAN, 8, .9)
            for k in range(1, 5): linea(ctx, [(540 + 92 * math.sin((T - k * .035) * 9), 760), (540 + 92 * math.sin((T - k * .035) * 9), 1600)], AMA, 7, .22 / k)
            linea(ctx, [(sx, 760), (sx, 1600)], AMA, 9); tit(ctx, "TAN DELGADA QUE", "CORTA EL AIRE", 1, CREMA, AMA)
            ficha(ctx, 810, 1660, "aire: casi quieto", q("moverlo"), CIAN, CIRU, size=52); ficha(ctx, 270, 1660, "cuerda", q("delgadas", .4, 0), AMA, CIRU, size=52)
        else:
            fondo(ctx, TEAL, hexc("#15A3A0"), 120, 1180, 7, 200, 170, T, 10); g = q("madera", .5, -.3); am = .35 + .65 * g; px = 60 + 34 * am * math.sin(T * 9)
            d_ = lambda X, Y: am * 44 * np.sin(T * 9 - (X - 250) / 92)
            puntos(ctx, 345, 800, 1040, 1560, 13, 14, d_, CREMA, 9, .95)
            rrect(ctx, px, 740, 170, 880, 26); ctx.set_source_rgb(*MAD); ctx.fill()
            for k in range(5): linea(ctx, [(px + 26 + k * 30 + 7 * math.sin(yy / 90 + k), yy) for yy in range(770, 1595, 15)], MAD2, 6, .8)
            tit(ctx, "LO QUE OYES ES", "LA MADERA", 1, CREMA, AMA); ficha(ctx, 720, 1660, "la madera sí lo mueve", g, CREMA, CIRU, size=54)
    elif sc == "electrica":
        fondo(ctx, AMA, NARA, 540, 1150, 6, 260, 170, T, 10); d = q("desconectada", .55, -.25); ap = q("apenas", .4)
        P = curva([(-60, 1560), (60, 1700), (lerp(190, 210, d), lerp(1720, 1735, d)), (lerp(262, 330, d), lerp(1580, 1690, d))], 14, False); linea(ctx, P, CIRU, 20); e = P[-1]; an = math.atan2(P[-1][1] - P[-4][1], P[-1][0] - P[-4][0])
        ctx.save(); ctx.translate(*e); ctx.rotate(an); rrect(ctx, -10, -24, 80, 48, 12); ctx.set_source_rgb(*CIRU); ctx.fill(); rrect(ctx, 66, -10, 58, 20, 8); ctx.set_source_rgb(*CREMA); ctx.fill(); ctx.restore()
        electrica(ctx, 660, 1075, 1.5, .98, T, 9 * min(1, q("toca", .2) + .3))
        tit(ctx, "ELÉCTRICA", "Y SIN CABLE", 1 if t < w("apenas") - .12 else 0, CIRU, MAG); tit(ctx, "APENAS", "SE OYE", ap, CIRU, MAG)
        ctx.save(); rrect(ctx, 650, 1465, 370, 250, 22); ctx.set_source_rgba(*CIRU, ap); ctx.fill(); ctx.restore(); volumen(ctx, 835, 1690, 320, .12 + .03 * math.sin(T * 9), ap, CORAL, CREMA, 11, 130); texto(ctx, 835, 1535, "VOLUMEN", 50, CREMA, ap)
    elif sc == "puente":
        if t < w("cuerda") - .2:
            fondo(ctx, AZUL, hexc("#4C6BF2"), 540, 1230, 6, 200, 170, T, 10); ondas(ctx, 540, 1290, T, AMA, 150, 900, 5, q("llena", .5, -.2), .55, 30); guitarra(ctx, 540, 1262, .86, 0, T, [4] * 6, pulso=1); tit(ctx, "¿CÓMO LLENA", "UN CUARTO?", 1)
        else:
            ctx.set_source_rgb(*AZUL); ctx.paint(); disco(ctx, 700, 1160, 430 + 14 * math.sin(T * 3), hexc("#3A58E8")); disco(ctx, 700, 1160, 300 + 12 * math.sin(T * 3 + 1), hexc("#4F6DF5"))
            r = q("sacude", .5, -.2); tb = ease((t - w("aquí") - .75) / .5); y0 = 1260; pb, tapa, ang = lado(ctx, T, y0, 1, r, tb)
            yp = tapa(pb); ctx.save(); ctx.translate(pb, yp - 12); ctx.rotate(ang); poly(ctx, [(-100, 0), (-78, -52), (78, -52), (100, 0)]); pu = q("puente", .3); ctx.set_source_rgb(*mezcla(CREMA, CORAL, pu)); ctx.fill(); rrect(ctx, -12, -92, 24, 48, 8); ctx.set_source_rgb(*CREMA); ctx.fill(); ctx.restore()
            tip = (pb + 92 * math.sin(ang), yp - 104 * math.cos(ang)); cuerda(ctx, -40, y0 - 128, tip[0], tip[1], 62 * r + 8, T, CREMA, 11, f=13); linea(ctx, [tip, (pb + 62, yp - 58)], CREMA, 9)
            for k in range(3): u = (T * .9 + k / 3) % 1; tb > .1 and ondas(ctx, pb, y0 - 40, T + k, AMA, 130, 460, 1, tb * .8, .5, 18, math.pi * 1.12, math.pi * 1.88)
            tit(ctx, "LA CUERDA SACUDE", "EL PUENTE", 1 if t < w("aquí") + .6 else 0); tit(ctx, "EL PUENTE SACUDE", "LA TAPA", tb)
            ficha(ctx, 190, y0 - 250, "cuerda", 1 - tb * 0, size=50); flecha(ctx, 700, y0 - 330, 170 + 16 * math.sin(T * 8), math.pi / 2, CORAL, q("esta", .3) * (1 - tb), 34); ficha(ctx, 890, y0 - 150, "puente", pu, CORAL, CREMA, size=50); ficha(ctx, 300, y0 + 76, "tapa", tb, AMA, CIRU, size=50); texto(ctx, 540, y0 + 230, "caja vista de lado", 46, CREMA, .8)
    elif sc == "tapa":
        fondo(ctx, TEAL, hexc("#19B0A8"), 540, 1150, 6, 330, 160, T, 10); k = q("temblar", .5, -.2); g = q("milímetros", .4, -.5)
        if k > .02: [ondas(ctx, 540 + d * 210, 1180, T, CREMA, 180, 620, 4, q("empuja", .5, -.3), .7, 26, -.75 if d > 0 else math.pi - .75, .75 if d > 0 else math.pi + .75) for d in (-1, 1)]
        ctx.save(); ctx.translate(540, 760); s = 1.68 * (1 + .012 * k * math.sin(T * 15)); ctx.translate(0, 410); ctx.scale(s, s); ctx.translate(0, -245); traza(ctx, CAJA); ctx.set_source_rgb(*CIRU); ctx.set_line_width(13); ctx.stroke()
        C = [MAD, NARA, AMA, CREMA, CORAL, MAG]
        for i in range(8):       # curvas de nivel: por dónde tiembla la madera
            kk = i * 15; lat = .5 + .5 * math.sin(T * 15 - i * .55); traza(ctx, contorno(kk) if kk else CAJA); ctx.set_source_rgb(*mezcla(MAD if i % 2 == 0 else hexc("#E58D38"), C[(i + 1) % 6], k * (.25 + .75 * lat))); ctx.fill()
        aro(ctx, *HOYO, RB + 15, AMA, 9); aro(ctx, *HOYO, RB + 15, CIRU, 2.2, dash=[5, 5]); disco(ctx, *HOYO, RB, CIRU); rrect(ctx, -86, PUENTE - 9, 172, 28, 7); ctx.set_source_rgb(*CIRU); ctx.fill(); ctx.restore()
        tit(ctx, "LA TAPA:", "UNA LÁMINA FINA", 1 if t < w("temblar") - .1 else 0); tit(ctx, "EMPUJA MUCHO", "MÁS AIRE", q("empuja", .4, -.2), CREMA, AMA); tit(ctx, "AL TEMBLAR", None, k * (1 if t < w("empuja") - .2 else 0), AMA, AMA, 620, 150)
        if g > .01 and k < .98:      # grosor
            a = g * (1 - k); ctx.save(); ctx.translate(0, (1 - g) * 60); rrect(ctx, 250, 1480, 580, 240, 24); ctx.set_source_rgba(*CIRU, a); ctx.fill(); rrect(ctx, 290, 1560, 220, 26, 4); ctx.set_source_rgba(*MAD, a); ctx.fill()
            for yy, d in ((1552, -1), (1594, 1)): linea(ctx, [(400, yy), (400, yy + d * 46)], AMA, 7, a); linea(ctx, [(386, yy + d * 14), (400, yy), (414, yy + d * 14)], AMA, 7, a)
            texto(ctx, 670, 1610, "2,5 mm", 92, AMA, a); texto(ctx, 670, 1676, "de grosor, más o menos", 34, CREMA, a, 290); ctx.restore()
    elif sc == "aire":
        ctx.set_source_rgb(*LILA); ctx.paint(); bo = q("soplas", .5, -.3); gr = q("refuerza", .5, -.2); [disco(ctx, 400, 1130, r + 12 * math.sin(T * 2.5 + i), mezcla(LILA, CREMA, .07 * (i + 1))) for i, r in enumerate((620, 450, 290))]
        y0 = 1010; lado(ctx, T, y0, 0, 0, 0, True, (300, 500)); mv_ = math.sin(T * 5.2); am = .25 + .75 * q("entra", .5, -.2)
        for i in range(7):
            for j in range(11): u = j / 10; x = 322 + i * 26; y = lerp(y0 + 200, y0 - 150, u) - am * 62 * mv_; disco(ctx, x + (i - 3) * 14 * max(0, abs(u - .57) - .12), y, 8.5, CIAN, .95 - .55 * abs(u - .5))
        rs = np.random.default_rng(4); pts = rs.uniform([140, y0 + 60], [940, y0 + 325], (90, 2))
        for (x, y) in pts:
            if 300 < x < 505 and y < y0 + 245: continue
            d = math.hypot(x - 400, y - y0); disco(ctx, x + (x - 400) / d * 16 * am * -mv_, y + (y - y0) / d * 16 * am * -mv_, 8, CIAN, .55)
        up = mv_ > 0; fl = q("entra", .3); flecha(ctx, 250, y0 - 40, 150, -math.pi / 2, AMA, fl * max(0, math.cos(T * 5.2)), 30); flecha(ctx, 560, y0 - 190, 150, math.pi / 2, AMA, fl * max(0, -math.cos(T * 5.2)), 30)
        ficha(ctx, 760, y0 - 80, "el hueco", q("hueco", .4) * (1 - bo), size=50)
        if t < w("soplas") - .3 or t > w("refuerza") - .2: pass
        if bo > .01:      # botella
            ctx.save(); ctx.translate(820, 1562 + (1 - bo) * 420); ctx.scale(.8, .8); ctx.new_path(); B = curva([(-34, -175), (-34, -95), (-82, -20), (-86, 70), (-86, 205), (-60, 232), (60, 232), (86, 205), (86, 70), (82, -20), (34, -95), (34, -175)], 8, False); traza(ctx, B); ctx.set_source_rgb(*TEAL); ctx.fill_preserve(); ctx.set_source_rgb(*CREMA); ctx.set_line_width(12); ctx.stroke(); rrect(ctx, -44, -196, 88, 26, 10); ctx.set_source_rgb(*CREMA); ctx.fill()
            for j in range(1, 7): disco(ctx, 0, -230 + j * 34 - 20 * mv_, 9, CIAN)
            ctx.restore()
            for k in range(3): ph = (T * 1.3 + k / 3) % 1; linea(ctx, [(lerp(470, 680, ph) + d, 1396 + k * 14 + 4 * math.sin(d / 20 + T * 9)) for d in range(0, 90, 10)], CREMA, 9, bo * math.sin(ph * math.pi))
        if gr > .01: linea(ctx, [(x, 1560 + 78 * gr * math.sin(x / 105 - T * 6)) for x in range(60, 650, 8)], AMA, 30, gr)
        tit(ctx, "EL SECRETO", "ESTÁ EN EL AIRE", 1 if t < w("soplas") - .3 else 0, CREMA, AMA); tit(ctx, "IGUAL QUE UNA", "BOTELLA", bo * (1 if t < w("refuerza") - .2 else 0), CREMA, AMA); tit(ctx, "REFUERZA", "LOS GRAVES", gr, CREMA, AMA)
    elif sc == "energia":
        fondo(ctx, CORAL, hexc("#FF7D5C"), 540, 1180, 6, 200, 170, T, 10); td = q("toda", .4, -.1); cv = q("convierte", .6, -.5); ctx.set_source_rgb(*CIRU); ctx.rectangle(0, 1180, W, H); ctx.fill()
        pl = (t * 1.1) % 1; am = max(0, 1 - pl) * 1.0
        for x, k in ((290, 0), (790, 1)):
            A = 30 * am * td; cuerda(ctx, x - 190, 1040, x + 190, 1040, A + 2, T, CREMA, 9, f=22)
            dy = -20 * math.sin(min(1, pl * 5) * math.pi); td > .01 and dedo(ctx, x + 10, 1034 + dy - (1 - td) * 200, .62, 0, CREMA, MAG, CIRU)
            for j in range(3):       # la misma energía para las dos
                u = (pl + j * .13) % 1; td > .5 and disco(ctx, x + (j - 1) * 46, lerp(1060, 1260, u), 15, AMA, math.sin(u * math.pi))
            R = lerp(40, (46, 235)[k], cv)
            if k: 
                ctx.save(); ctx.translate(x, 1270); ctx.scale(.62, .62); ctx.set_line_width(13); traza(ctx, CAJA); ctx.set_source_rgb(*MAD); ctx.fill(); aro(ctx, *HOYO, RB + 12, AMA, 9); disco(ctx, *HOYO, RB, CIRU); rrect(ctx, -86, PUENTE - 9, 172, 28, 7); ctx.set_source_rgb(*CIRU); ctx.fill(); ctx.restore(); ondas(ctx, x, 1420, T, CIAN, 105, 200, 4, cv, .9, 20)
            else: linea(ctx, [(x - 120, 1420), (x + 120, 1420)], CREMA, 9); ondas(ctx, x, 1420, T, CIAN, 20, 75, 2, cv, .9, 9)
        texto(ctx, 290, 1655, "SOLA", 62, CREMA); texto(ctx, 790, 1655, "CON CAJA", 62, CREMA); linea(ctx, [(540, 1230), (540, 1640)], CREMA, 5, .35); ficha(ctx, 540, 1180, "la misma energía", td, AMA, CIRU, size=50); texto(ctx, 540, 1722, "azul: lo que se vuelve sonido (sin escala)", 36, CIAN, cv)
        tit(ctx, "LA CAJA NO AGREGA", "ENERGÍA", 1 if t < w("toda") - .1 else 0, CREMA, CIRU); tit(ctx, "TODA SALE", "DE TU DEDO", td * (1 if t < w("convierte") - .5 else 0), CREMA, CIRU); tit(ctx, "LA CAJA LA VUELVE", "SONIDO", cv, CREMA, CIRU)
    elif sc == "notas":
        ctx.set_source_rgb(*MAG); ctx.paint(); [disco(ctx, 540, 1180, r + 10 * math.sin(T * 2 + i), mezcla(MAG, CIRU, .2 * (i + 1))) for i, r in enumerate((610, 450, 300))]
        g, d = q("gruesa", .4), q("delgada", .4); LW = (26, 20, 15, 11, 8, 5)
        for i in range(6):
            x = 190 + i * 140; A = {0: 52 * g, 5: 40 * d}.get(i, 0); c = {0: mezcla(CREMA, AMA, g), 5: mezcla(CREMA, CIAN, d)}.get(i, CREMA); al = 1 if i in (0, 5) else 1 - .6 * g; cuerda(ctx, x, 800, x, 1560, A, T, c, LW[i], f=(7.5, 0, 0, 0, 0, 30)[i], a=al); texto(ctx, x, 1650, str(6 - i), 54, c, al)
        rrect(ctx, 110, 772, 860, 30, 8); ctx.set_source_rgb(*CREMA); ctx.fill(); rrect(ctx, 110, 1558, 860, 30, 8); ctx.fill()
        a1, a2 = q("ochenta", .6, -.5), q("trescientas", .8, -.5)
        for (x, v, a, c) in ((400, int(round(82 * a1)), a1, AMA), (680, int(round(330 * a2)), a2, CIAN)):
            if a > .01: rrect(ctx, x - 125, 1070 if c == AMA else 1310, 250, 190, 20); ctx.set_source_rgba(*CIRU, min(1, a * 2)); ctx.fill(); yy = 1070 if c == AMA else 1310; texto(ctx, x, yy + 112, str(v), 108, c, min(1, a * 2)); texto(ctx, x, yy + 165, "veces por segundo", 34, CREMA, min(1, a * 2), 222)
        tit(ctx, "¿Y LAS", "NOTAS?", 1 if t < w("gruesa") - .12 else 0); tit(ctx, "LA GRUESA", "VIBRA LENTO", g * (1 if t < w("delgada") - .12 else 0), CREMA, AMA); tit(ctx, "LA DELGADA", "VIBRA RÁPIDO", d, CREMA, CIAN)
    elif sc == "traste":
        ctx.set_source_rgb(*AMA); ctx.paint(); [disco(ctx, 560, 1180, r + 10 * math.sin(T * 2 + i), mezcla(AMA, NARA, .3 * (i + 1))) for i, r in enumerate((620, 440, 270))]
        y0, y1 = 780, 1620; Y = lambda n: y0 + (y1 - y0) * (1 - 2 ** (-n / 12)); ym = Y(12); ps = q("doce", .3, -.3); mt = q("mitad", .4, -.2); db = q("doble", .4); oc = q("octava", .4, -.3)
        poly(ctx, [(405, y0), (715, y0), (735, Y(19)), (385, Y(19))]); ctx.set_source_rgb(*CIRU); ctx.fill()
        for n in range(1, 20): on = n == 12; linea(ctx, [(400 - n, Y(n)), (720 + n, Y(n))], CORAL if on else MAD, 16 if on else 7, 1, 0)
        rrect(ctx, 385, y0 - 24, 350, 26, 6); ctx.set_source_rgb(*CREMA); ctx.fill(); rrect(ctx, 370, y1 - 4, 380, 40, 10); ctx.set_source_rgb(*CIRU); ctx.fill()
        if ps < .6: cuerda(ctx, 560, y0, 560, y1, 88 * (1 - ps) + 2, T, CREMA, 11, f=11, velo=.3)
        else: cuerda(ctx, 560, y0, 560, ym, 1, T, CREMA, 11, a=.6); cuerda(ctx, 560, ym, 560, y1, 74 * ps, T, CIAN, 11, f=22, velo=.38)
        if ps > .01: dedo(ctx, lerp(1250, 590, ps), ym - 26, .98, math.pi / 2 + .12, CREMA, CORAL, CIRU)
        if mt > .01: linea(ctx, [(335, ym + 8), (305, ym + 8), (305, y1 - 8), (335, y1 - 8)], CIRU, 10, mt); ficha(ctx, 165, (ym + y1) / 2, "la|mitad", mt, CIRU, CREMA, CIAN, 64)
        ficha(ctx, 175, ym - 10, "traste 12", ps * (1 - 0 * mt), CORAL, CREMA, size=48); ficha(ctx, 900, 1420, "82|165", oc, CIRU, AMA, CIAN, 84); texto(ctx, 900, 1606, "por segundo", 38, CIRU, oc)
        tit(ctx, "PISA EL", "TRASTE 12", 1 if t < w("mitad") - .1 else 0, CIRU, MAG); tit(ctx, "VIBRA SOLO", "LA MITAD", mt * (1 if t < w("doble") - .1 else 0), CIRU, MAG); tit(ctx, "EL DOBLE", "DE RÁPIDO", db * (1 if t < w("octava") - .3 else 0), CIRU, MAG); tit(ctx, "LA MISMA NOTA,", "UNA OCTAVA ARRIBA", oc, CIRU, MAG, s2=118)
    elif sc == "prueba":
        fondo(ctx, CIRU, hexc("#4A1A5C"), 540, 1150, 6, 300, 150, T, 8); c = q("cartón", .7, -.9); q5 = q("quinta", .4, -.2); pr = q("pierden", .7, -.4); A = [0] * 6; A[1] = lerp(8.5, 4.5, pr) * q5; cs = [CREMA] * 6; cs[1] = mezcla(CREMA, CIAN, q5)
        ctx.save(); ctx.rectangle(0, 752, W, 958); ctx.clip()
        guitarra(ctx, 400, 790, 2.15, 0, T, A, f=15, cabeza=False, cols=cs, velo=.35); ctx.restore()
        if q5 > .01 and c < .5: dedo(ctx, 400 - 1.5 * 2.15 * 10.9 - 8 - 12 * math.sin(min(1, (t - w("quinta")) * 3) * math.pi), 1330 + (1 - q5) * 300, .8, math.pi * .86, CREMA, CORAL, CIRU)
        if c > .01:      # cartón sobre la boca
            ctx.save(); ctx.translate(lerp(-300, 400, c), 1117); ctx.rotate(-.06); rrect(ctx, -165, -130, 330, 260, 10); ctx.set_source_rgb(*hexc("#C98F55")); ctx.fill_preserve(); ctx.set_source_rgb(*hexc("#8E5E31")); ctx.set_line_width(8); ctx.stroke()
            for k in range(7): linea(ctx, [(-140, -96 + k * 32), (140, -96 + k * 32)], hexc("#B27A43"), 6)
            texto(ctx, 0, 24, "CARTÓN", 62, hexc("#5E3A1B")); ctx.restore()
        # medidor de graves
        nv = lerp(.92, .38, pr) * (.04 + .96 * q5) + .03 * math.sin(T * 7); rrect(ctx, 835, 800, 180, 800, 24); ctx.set_source_rgb(*CREMA); ctx.fill()
        for k in range(13): on = k < nv * 13; rrect(ctx, 860, 1480 - k * 50, 130, 38, 8); ctx.set_source_rgba(*(CORAL if on else CIRU), 1 if on else .13); ctx.fill()
        texto(ctx, 925, 1578, "GRAVES", 48, CIRU)
        tit(ctx, "HAZ", "LA PRUEBA", 1 if t < w("quinta") - .2 else 0); tit(ctx, "TOCA LA", "QUINTA CUERDA", q5 * (1 if t < w("tapa") - .15 else 0), CREMA, CIAN); tit(ctx, "TAPA EL HUECO", "CON UN CARTÓN", q("tapa", .4) * (1 if t < w("graves") - .1 else 0), CREMA, AMA); tit(ctx, "LOS GRAVES", "PIERDEN FUERZA", q("graves", .4), CREMA, CORAL)
    elif sc == "cta":
        ctx.set_source_rgb(*CREMA); ctx.paint(); tit(ctx, "¿QUÉ INSTRUMENTO", "APRENDERÍAS?", 1, CIRU, CORAL); BG = (CORAL, AZUL, AMA, TEAL, LILA, MAG)
        for i in range(6):
            cx, cy = 295 + (i % 2) * 490, 905 + (i // 2) * 300; b = abs(math.sin(T * 3.65 + i * 1.05)); rrect(ctx, cx - 232, cy - 138, 464, 276, 26); ctx.set_source_rgb(*BG[i]); ctx.fill(); disco(ctx, cx, cy, 118 + 12 * b, mezcla(BG[i], CREMA, .2)); ctx.save(); rrect(ctx, cx - 232, cy - 138, 464, 276, 26); ctx.clip(); ctx.translate(cx, cy - 9 * b); INSTR[i](ctx, T, b); ctx.restore()
        texto(ctx, 540, 1735, "Cuéntame abajo", 70, CIRU, q("leo", .4, -.5))


# ---------- instrumentos del cierre
def i_guit(ctx, T, b): guitarra(ctx, 24, 12, .36, 1.25, T, [5] * 6, trastes=False)
def i_piano(ctx, T, b):
    rrect(ctx, -165, -88, 330, 176, 14); ctx.set_source_rgb(*CIRU); ctx.fill()
    for k in range(8): on = k == int(T * 3.6) % 8; rrect(ctx, -152 + k * 38, -52, 35, 128 + 5 * on, 5); ctx.set_source_rgb(*(AMA if on else CREMA)); ctx.fill()
    for k in (0, 1, 3, 4, 5): rrect(ctx, -152 + k * 38 + 25, -52, 22, 76, 4); ctx.set_source_rgb(*CIRU); ctx.fill()
def i_tambor(ctx, T, b):
    rrect(ctx, -105, -36, 210, 130, 12); ctx.set_source_rgb(*CORAL); ctx.fill()
    linea(ctx, [(-100 + k * 25, -20 if k % 2 else 78) for k in range(9)], CREMA, 7); rrect(ctx, -116, 76, 232, 24, 10); ctx.set_source_rgb(*CIRU); ctx.fill()
    ctx.save(); ctx.translate(0, -38); ctx.scale(1, .3); disco(ctx, 0, 0, 116, CIRU); disco(ctx, 0, 0, 100, CREMA); ctx.restore()
    for d in (-1, 1): h = abs(math.sin(T * 7.3 + (d > 0) * 1.57)); ex, ey = d * 32, -44 - 34 * h; linea(ctx, [(d * 165, -118 - 20 * h), (ex, ey)], MAD2, 12); disco(ctx, ex, ey, 13, CIRU)
def i_violin(ctx, T, b):
    ctx.rotate(.95); P = curva([(0, 2), (48, 10), (56, 42), (34, 66), (36, 92), (62, 118), (56, 162), (0, 176), (-56, 162), (-62, 118), (-36, 92), (-34, 66), (-56, 42), (-48, 10)], 8); ctx.translate(0, -28); traza(ctx, P); ctx.set_source_rgb(*hexc("#B4491F")); ctx.fill_preserve(); ctx.set_source_rgb(*CIRU); ctx.set_line_width(6); ctx.stroke(); rrect(ctx, -9, -126, 18, 190, 6); ctx.set_source_rgb(*CIRU); ctx.fill(); disco(ctx, 0, -130, 15, hexc("#B4491F")); rrect(ctx, -22, 100, 44, 7, 3); ctx.set_source_rgb(*CREMA); ctx.fill()
    for d in (-1, 1): linea(ctx, curva([(d * 26, 74), (d * 22, 88), (d * 29, 100), (d * 25, 114)], 6, False), CIRU, 5); linea(ctx, [(d * 4, -120), (d * 4, 140)], CREMA, 2)
    k = 46 * math.sin(T * 4.5); ctx.translate(0, 84); ctx.rotate(-.12); linea(ctx, [(-130 + k, 0), (130 + k, 0)], CREMA, 5); linea(ctx, curva([(-134 + k, 0), (0 + k, -15), (134 + k, 0)], 8, False), AMA, 8)
def i_quena(ctx, T, b):
    ctx.rotate(-.38); rrect(ctx, -185, -23, 370, 46, 18); ctx.set_source_rgb(*MAD); ctx.fill()
    for x in (-118, 60, 158): rrect(ctx, x, -25, 13, 50, 3); ctx.set_source_rgb(*CORAL); ctx.fill()
    for k in range(6): on = (int(T * 3) + k) % 3 == 0; disco(ctx, -74 + k * 33 + (20 if k > 3 else 0), 0, 10, AMA if on else CIRU)
    ctx.new_path(); ctx.arc(-185, 0, 11, -math.pi / 2, math.pi / 2); ctx.set_source_rgb(*CIRU); ctx.fill()
def i_trompeta(ctx, T, b):
    linea(ctx, [(-165, -22), (70, -22)], AMA, 18); ctx.new_path(); ctx.move_to(60, -32); ctx.curve_to(110, -34, 140, -60, 165, -92); ctx.line_to(165, 48); ctx.curve_to(140, 16, 110, -10, 60, -12); ctx.close_path(); ctx.set_source_rgb(*AMA); ctx.fill(); rrect(ctx, 158, -96, 15, 148, 7); ctx.set_source_rgb(*CREMA); ctx.fill(); rrect(ctx, -182, -36, 20, 28, 6); ctx.fill()
    rrect(ctx, -92, -22, 176, 74, 36); ctx.set_source_rgb(*AMA); ctx.set_line_width(16); ctx.stroke()
    for k in range(3): dn = 12 * ((int(T * 4) + k) % 3 == 0); rrect(ctx, -46 + k * 36, -48, 26, 112, 8); ctx.set_source_rgb(*CREMA); ctx.fill(); linea(ctx, [(-33 + k * 36, -50), (-33 + k * 36, -74 + dn)], CIRU, 8); rrect(ctx, -46 + k * 36, -84 + dn, 26, 12, 5); ctx.set_source_rgb(*CIRU); ctx.fill()
INSTR = [i_guit, i_piano, i_tambor, i_violin, i_quena, i_trompeta]
N.scene = scene
_g = cv2.resize(np.random.default_rng(8).normal(0, 1, (H // 2, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); _g = np.clip(3 + _g * 5, 0, 15).astype(np.uint8); GR = cv2.merge([_g, _g, _g, _g * 0])
N.POST = lambda fr, tt: cv2.subtract(np.ascontiguousarray(fr), GR)      # grano fino de serigrafía
if __name__ == "__main__": N.main()
