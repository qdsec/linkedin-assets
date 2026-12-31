#!/usr/bin/env python3
"""¿Cómo funciona el inodoro? Maqueta en corte: porcelana partida a la mitad, resina azul como agua y letras de relieve."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, cairocffi as cairo
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/inodoro.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "cup", "siphon", "trickle", "full", "air", "lever", "refill", "seal", "dry", "dye", "cta"]
N.MUSIC_SEED = 142; N.MOOD = "gotas"; N.HITS = [("siphon", "sifón"), ("full", "vacía")]
N.ENERGY = dict(hook=2, cup=2, siphon=1, trickle=1, full=3, air=0, lever=2, refill=2, seal=1, dry=1, dye=2, cta=3)
CORAL, CORAL2, INK, PORC, PORC2, SOMB, AGUA, AGUA2, AGUA3 = map(hexc, ("#F2674A", "#C9452C", "#16243A", "#FBF8F1", "#DDE1E6", "#AEB7C4", "#2E9FE8", "#1673C2", "#BFE8FF"))
AMA, VERDE, MAG, MADERA, CREMA = map(hexc, ("#FFC72E", "#7FA62B", "#E0218A", "#C98F55", "#FFF7E6"))
MUROS = dict(teal=("#7CC4B8", "#64B0A4"), miel=("#F6CF7A", "#E6BB5F"), rosa=("#F3B3A6", "#E39F92"), lila=("#A9B6E8", "#94A2DA"))
WEIR, TUBW = 1093, 76


# ---------- geometría
def cat(pts, n=16):
    P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n): t = k / n; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(P[-2])]


RIM_L = cat([(214, 890), (220, 960), (246, 1060), (326, 1152), (408, 1226), (455, 1268)])
RIM_R = cat([(500, 1240), (512, 1180), (536, 1116), (562, 1040), (570, 955), (570, 890)])
EJE = cat([(470, 1232), (530, 1228), (590, 1165), (640, 1090), (700, 1055), (755, 1095), (775, 1180), (775, 1300), (775, 1420), (772, 1500), (730, 1572), (650, 1600), (400, 1604), (-600, 1612)], 24)
LE = LineString(EJE); LT = LE.length; LCR = LE.project(LineString([(700, 1000), (700, 1100)]).interpolate(.5, normalized=True)); LFL = LE.project(LineString([(775, 1398), (775, 1402)]).interpolate(.5, normalized=True)); LHOR = LE.project(LineString([(640, 1600), (642, 1600)]).interpolate(.5, normalized=True))
TUBO = LE.buffer(TUBW / 2, cap_style=2); BOWL = Polygon(RIM_L + RIM_R).buffer(0)
OUT = Polygon(cat([(168, 900), (400, 900), (862, 900)], 4) + cat([(862, 900), (850, 1010), (848, 1200), (874, 1400)]) + cat([(300, 1400), (314, 1330), (296, 1230), (222, 1130), (178, 1030), (158, 958)]) + [(148, 940), (148, 914), (156, 902)]).buffer(0)
CANAL = Polygon([(735, 870), (785, 870), (785, 936), (770, 952), (560, 952), (560, 920), (735, 920)])
TANKO = box(662, 632, 940, 902).buffer(-14).buffer(14); TANKI = box(684, 600, 918, 878); LID = box(646, 606, 956, 640).buffer(-12).buffer(12)
_u = unary_union([BOWL, TUBO]); _u = unary_union([_u, _u.buffer(34).buffer(-34).intersection(box(380, 1205, 560, 1400))]); BOWL = unary_union([BOWL, _u.intersection(box(380, 1205, 560, 1400))]).buffer(1).buffer(-1)     # sin escalón en el fondo
CERAM = unary_union([OUT, TANKO])
#; CERAM = unary_union([OUT, TANKO])
VACIO = unary_union([BOWL, TUBO, CANAL]).buffer(.01)
COL = unary_union([unary_union([BOWL, TUBO.intersection(box(-700, 900, 1700, 1400)), CANAL]).buffer(21).intersection(OUT), OUT.difference(OUT.buffer(-19)), TANKO.difference(TANKI), LID]).difference(unary_union([BOWL.union(box(214, 860, 570, 910)), TUBO, CANAL, TANKI.intersection(box(600, 641, 1000, 878))]))
PVC = LineString([p for p in EJE if p[1] > 1396]).buffer(TUBW / 2 + 15, cap_style=2).difference(TUBO)


def at(s):
    """Punto y dirección a la distancia s del eje del tubo."""
    s = max(0, min(LT - 2, s)); a, b = LE.interpolate(s), LE.interpolate(s + 2); return a.x, a.y, math.atan2(b.y - a.y, b.x - a.x)


def tr(ctx, g):
    ctx.new_path()
    for P in (g.geoms if hasattr(g, "geoms") else [g]):
        if P.geom_type != "Polygon": continue
        for r in [P.exterior, *P.interiors]:
            for i, (x, y) in enumerate(r.coords[:-1]): (ctx.move_to if i == 0 else ctx.line_to)(x, y)
            ctx.close_path()


def fil(ctx, g, c, a=1.0):
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); tr(ctx, g)
    ctx.set_source(c) if isinstance(c, cairo.Pattern) else ctx.set_source_rgba(*c, a)
    ctx.fill(); ctx.set_fill_rule(cairo.FILL_RULE_WINDING)


def lin(x0, y0, x1, y1, *st):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for o, c, *a in st: g.add_color_stop_rgba(o, *c, a[0] if a else 1)
    return g


def mix(a, b, f): return tuple(lerp(x, y, max(0, min(1, f))) for x, y in zip(a, b))


# ---------- capas fijas (se dibujan una vez, a doble tamaño)
X0, Y0, X1, Y1, ESC = -260, -80, 1360, 1960, 2
def capa(fn, esc=ESC, fmt=cairo.FORMAT_ARGB32):
    s = cairo.ImageSurface(fmt, int((X1 - X0) * esc), int((Y1 - Y0) * esc)); c = cairo.Context(s); c.scale(esc, esc); c.translate(-X0, -Y0); fn(c); s.flush(); return s, esc


def pon(ctx, cp):
    s, e = cp; ctx.save(); ctx.translate(X0, Y0); ctx.scale(1 / e, 1 / e); ctx.set_source_surface(s); ctx.get_source().set_filter(cairo.FILTER_GOOD if False else cairo.FILTER_BILINEAR); ctx.paint(); ctx.restore()


def borroso(ctx, g, dx, dy, r, a, esc=.5):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, int((X1 - X0) * esc), int((Y1 - Y0) * esc)); c = cairo.Context(s); c.scale(esc, esc); c.translate(-X0 + dx, -Y0 + dy); fil(c, g, (.08, .1, .2), a); s.flush()
    b = np.ndarray((s.get_height(), s.get_width(), 4), np.uint8, s.get_data()); b[:] = cv2.GaussianBlur(b.copy(), (0, 0), r * esc); s.mark_dirty(); pon(ctx, (s, esc))


def rollo(c, x, y):
    borroso(c, box(x - 62, y - 62, x + 62, y + 90), 22, 24, 16, .35)
    c.set_source_rgb(*SOMB); c.set_line_width(12); c.set_line_cap(1); c.move_to(x - 80, y); c.line_to(x + 80, y); c.stroke(); c.set_source(lin(x, y - 62, x, y + 62, (0, PORC), (.6, PORC2), (1, SOMB))); rrect(c, x - 62, y - 60, 124, 120, 22); c.fill()
    c.set_source_rgb(*PORC); c.rectangle(x - 62, y, 124, 112); c.fill(); c.set_source_rgba(*SOMB, .8); c.set_line_width(3); c.set_dash([9, 9]); c.move_to(x - 62, y + 84); c.line_to(x + 62, y + 84); c.stroke(); c.set_dash([])


def planta(c, x, y):
    borroso(c, box(x - 60, y - 230, x + 60, y), 34, 10, 20, .3)
    for k, an in enumerate((-2.5, -2.05, -1.75, -1.35, -1.0, -.62)):
        L = 200 + 34 * ((k * 5) % 3); ex, ey = x + L * math.cos(an), y - 96 + L * math.sin(an) * .95; nx, ny = -math.sin(an) * 34, math.cos(an) * 34; mx, my = (x + ex) / 2, (y - 96 + ey) / 2
        c.new_path(); c.move_to(x, y - 90); c.curve_to(mx + nx, my + ny, mx + nx, my + ny, ex, ey); c.curve_to(mx - nx, my - ny, mx - nx, my - ny, x, y - 90); c.set_source_rgb(*mix(hexc("#2F7D53"), hexc("#5DAE6B"), (k % 3) / 2)); c.fill()
    poly(c, [(x - 62, y - 106), (x + 62, y - 106), (x + 46, y), (x - 46, y)]); c.set_source(lin(x - 60, 0, x + 60, 0, (0, hexc("#FFE1A8")), (1, hexc("#D99A4E")))); c.fill(); c.rectangle(x - 70, y - 118, 140, 26); c.set_source_rgb(*hexc("#F2BE72")); c.fill()


def muro(nom):
    A, B = (hexc(h) for h in MUROS[nom])
    def f(c):
        c.set_source_rgb(*B); c.paint(); rg = np.random.default_rng(3); S = 150
        for j in range(-1, 11):
            for i in range(-1, 13):
                x, y = X0 + i * S - 40, 1400 - (j + 1) * S; k = float(rg.normal(0, .022)); col = tuple(min(1, max(0, v + k)) for v in A)
                c.set_source_rgb(*mix(B, (0, 0, 0), .12)); rrect(c, x + 5, y + 6, S - 6, S - 6, 12); c.fill(); c.set_source(lin(x, y, x + S, y + S, (0, mix(col, (1, 1, 1), .22)), (.35, col), (1, mix(col, (0, 0, 0), .06)))); rrect(c, x + 3, y + 3, S - 7, S - 7, 12); c.fill()
        for q in ([(-300, -80), (150, -80), (760, 1400), (310, 1400)], [(240, -80), (380, -80), (990, 1400), (850, 1400)]): poly(c, q); c.set_source_rgba(1, 1, .92, .17); c.fill()       # luz de la ventana
        rollo(c, 1050, 1010); borroso(c, unary_union([CERAM, LID]), 66, 34, 26, .42); borroso(c, box(100, 1385, 1000, 1402), 20, 0, 14, .4)
        c.set_source_rgb(*CREMA); c.rectangle(X0, 1346, 2000, 54); c.fill(); c.set_source_rgba(0, 0, 0, .12); c.rectangle(X0, 1340, 2000, 6); c.fill(); borroso(c, box(200, 1346, 900, 1400), 60, 0, 12, .3); planta(c, 62, 1402)
    return capa(f, 1.25, cairo.FORMAT_RGB24)


def _suelo(c):
    rg = np.random.default_rng(9)
    c.set_source(lin(0, 1400, 0, 1430, (0, hexc("#F7EBD3")), (1, hexc("#E2CFA9")))); c.rectangle(X0, 1400, 2000, 32); c.fill()
    for x in range(X0, X1, 150): c.set_source_rgba(.45, .36, .25, .6); c.rectangle(x + 70, 1400, 5, 32); c.fill()
    c.set_source_rgb(*hexc("#A9A6A6")); c.rectangle(X0, 1432, 2000, 84); c.fill()
    for _ in range(520):
        x, y, r = rg.uniform(X0, X1), rg.uniform(1440, 1508), rg.uniform(3, 10); c.new_path(); c.arc(x, y, r, 0, PI2); c.set_source_rgb(*mix(hexc("#8D8A8C"), hexc("#D5D0CB"), rg.random())); c.fill()
    c.set_source(lin(0, 1516, 0, 1720, (0, hexc("#9A6A44")), (1, hexc("#6F472B")))); c.rectangle(X0, 1516, 2000, 206); c.fill()
    for _ in range(620):
        x, y, r = rg.uniform(X0, X1), rg.uniform(1524, 1716), rg.uniform(2, 9); c.new_path(); c.arc(x, y, r, 0, PI2); c.set_source_rgba(*mix(hexc("#54341F"), hexc("#C79468"), rg.random()), .8); c.fill()
    c.set_source_rgba(0, 0, 0, .18)
    for y in (1432, 1516): c.rectangle(X0, y, 2000, 7); c.fill()
    c.set_source(lin(0, 1720, 0, 1960, (0, hexc("#E0AB70")), (.06, MADERA), (1, hexc("#8F5C30")))); c.rectangle(X0, 1720, 2000, 300); c.fill()
    for k in range(34):
        y = 1734 + k * 7.5; c.set_source_rgba(.35, .2, .08, .10 + .08 * (k % 3)); c.set_line_width(2 + k % 2); c.new_path()
        for x in range(X0, X1 + 40, 40): c.line_to(x, y + 5 * math.sin(x * .006 + k * .9))
        c.stroke()
    c.set_source_rgba(1, 1, 1, .35); c.rectangle(X0, 1720, 2000, 4); c.fill()


def _atras(c, tapa=True):
    _suelo(c); G = unary_union([CERAM, LID]) if tapa else CERAM.difference(box(600, 500, 1000, 646))
    for k in range(17, 0, -1):          # espesor de la mitad que queda detrás del corte
        c.save(); c.translate(k * 2, -k * 1.5); fil(c, G, mix(PORC, SOMB, .15 + .35 * (k / 17))); c.restore()
    fil(c, G, lin(150, 0, 940, 0, (0, hexc("#8E99AB")), (.5, hexc("#B9C1CD")), (1, hexc("#95A0B1"))))
    fil(c, TANKI.intersection(box(600, 640, 1000, 878)), lin(684, 0, 918, 0, (0, PORC2), (.4, PORC), (1, hexc("#C6CDD6"))))
    fil(c, PVC, hexc("#E9EDF2")); fil(c, PVC, lin(0, 1540, 0, 1660, (0, hexc("#FFFFFF"), .7), (.5, hexc("#9AA7B8"), .3), (1, hexc("#6D7B90"), .8)))
    fil(c, unary_union([TUBO, CANAL]), hexc("#C2C9D3")); c.save(); tr(c, TUBO); c.clip()
    for w, a in ((62, .25), (44, .3), (24, .35)): c.new_path(); [c.line_to(*p) for p in EJE]; c.set_source_rgba(1, 1, 1, a); c.set_line_width(w); c.stroke()
    c.restore(); fil(c, BOWL, lin(214, 0, 570, 0, (0, hexc("#C3CAD4")), (.3, PORC), (.62, hexc("#FFFFFF")), (1, hexc("#CBD1DA"))))


def _frente(c, tapa=True):
    COL = globals()['COL'] if tapa else globals()['COL'].difference(box(600, 500, 1000, 646)); fil(c, COL, CORAL); c.save(); c.set_fill_rule(1); tr(c, COL); c.clip(); c.set_fill_rule(0); c.set_source_rgba(1, 1, 1, .17); c.set_line_width(5)
    for k in range(-1300, 1500, 17): c.move_to(k, 1500); c.line_to(k + 1000, 500); c.stroke()
    c.restore(); c.set_line_join(1); tr(c, COL); c.set_source_rgb(*CORAL2); c.set_line_width(3.2); c.stroke()
    c.save(); c.translate(-1.5, -2); tr(c, COL); c.set_source_rgba(1, 1, 1, .35); c.set_line_width(1.6); c.stroke(); c.restore()
    c.set_line_cap(1); c.set_line_width(12)         # manguera
    c.new_path(); c.move_to(877, 904); c.curve_to(877, 1010, 915, 1000, 912, 1090); c.set_source_rgb(*hexc("#7D8899")); c.stroke_preserve() if False else c.stroke()
    c.new_path(); c.move_to(875, 904); c.curve_to(875, 1010, 912, 1000, 909, 1090); c.set_line_width(4); c.set_source_rgba(1, 1, 1, .7); c.set_dash([5, 7]); c.stroke(); c.set_dash([]); rrect(c, 888, 1086, 48, 34, 8); c.set_source_rgb(*hexc("#6B7688")); c.fill(); c.arc(912, 1130, 17, 0, PI2); c.set_source_rgb(*AMA); c.fill()


L = {}
def prep():
    if L: return
    L["atras"], L["frente"] = capa(_atras), capa(_frente); L["atras2"], L["frente2"] = (capa(lambda c, f=f: f(c, False)) for f in (_atras, _frente))
    for m in MUROS: L[m] = muro(m)


# ---------- agua
def cinta(ctx, a, b, w, c, al=1.0, off=None, dash=None, do=0.0):
    """Trazo sobre el eje del tubo, entre las distancias a y b; off(s) lo corre hacia un lado."""
    if b - a < 4: return
    n = max(2, int((b - a) / 10)); ctx.new_path()
    for k in range(n + 1):
        s = lerp(a, b, k / n); x, y, d = at(s); o = off(s) if off else 0; ctx.line_to(x - math.sin(d) * o, y + math.cos(d) * o)
    ctx.set_line_cap(1 if dash else 0); ctx.set_line_join(1); ctx.set_source_rgba(*c, al); ctx.set_line_width(w)
    if dash: ctx.set_dash(dash, do)
    ctx.stroke(); ctx.set_dash([])


LADO = lambda s: lerp(-24, 26, ease((s - LFL - 60) / 150)) if False else 25 * (1 - 2 * ease((s - (LHOR - 130)) / 120)) if s > LCR + 60 else lerp(28, 25, 1)
def onda(ctx, y, T, x0=-700, x1=1100, amp=4, bottom=1420):
    ctx.new_path(); ctx.move_to(x0, bottom)
    x = x0
    while x <= x1: ctx.line_to(x, y + amp * math.sin(x * .045 + T * 5) + amp * .5 * math.sin(x * .09 - T * 7)); x += 8
    ctx.line_to(x1, bottom); ctx.close_path()


BUR = np.random.default_rng(4).random((60, 4))
def burbujas(ctx, x0, x1, y0, y1, T, a, n=20, r=7):
    if a <= .01: return
    for i in range(n):
        q = BUR[i % 60]; ph = (T * (.5 + q[0]) + q[1]) % 1; ctx.new_path(); ctx.arc(lerp(x0, x1, q[2]) + 6 * math.sin(T * 6 + i), lerp(y1, y0, ph), r * (.4 + q[3]), 0, PI2); ctx.set_source_rgba(1, 1, 1, a * .75 * min(1, 4 * (1 - ph))); ctx.fill()


def agua(ctx, T, lvl=WEIR, tubo=None, hilo=0.0, rim=0.0, tq=714, tinte=0.0, ttq=0.0, amp=3, solo_tubo=False, air=0.0):
    """lvl: nivel en la taza. tubo=(a,b): tramo lleno. hilo: chorrito que se escurre. rim: caída desde el tanque. tq: nivel del tanque."""
    c1, c2 = mix(AGUA, MAG, tinte * .75), mix(AGUA2, hexc("#A8106A"), tinte * .75)
    ctx.save(); tr(ctx, VACIO); ctx.clip()
    if hilo > .01:
        ctx.push_group(); cinta(ctx, LCR - 40, LT, 20 + 5 * math.sin(T * 9), c1, 1, LADO); cinta(ctx, LCR - 40, LT, 6, AGUA3, .9, LADO, [26, 34], -T * 420); ctx.pop_group_to_source(); ctx.paint_with_alpha(min(1, hilo))
    if tubo:
        a, b = tubo; q = lambda s: 0 if s < LHOR - 150 else -15 * ease((s - LHOR + 150) / 120)
        cinta(ctx, a, b, 80, c1); cinta(ctx, a, b, 40, mix(c1, AGUA3, .3), .5)
        for o, w, v in ((-20, 6, 620), (4, 5, 760), (22, 6, 540)): cinta(ctx, a, b, w, (1, 1, 1), .6, lambda s, o=o: o, [44, 60], -T * v)
    ctx.restore(); ctx.save(); tr(ctx, unary_union([BOWL, TUBO]) if False else VACIO); ctx.clip()
    ctx.rectangle(150, 860, 705 - 150, 560); ctx.clip(); onda(ctx, lvl, T, 150, 720, amp); ctx.set_source(lin(0, lvl, 0, lvl + 200, (0, mix(c1, AGUA3, .25), 1), (1, c2, 1))); ctx.fill()
    ctx.new_path(); x = 150
    while x <= 712: ctx.line_to(x, lvl + amp * math.sin(x * .045 + T * 5) + amp * .5 * math.sin(x * .09 - T * 7)); x += 8
    ctx.set_source_rgba(1, 1, 1, .85); ctx.set_line_width(6); ctx.stroke()
    ctx.restore()
    if rim > .01:
        ctx.save(); tr(ctx, CANAL); ctx.clip(); ctx.rectangle(500, 860, 400, 100); ctx.set_source_rgba(*c1, rim); ctx.fill(); ctx.set_source_rgba(1, 1, 1, .6 * rim); ctx.set_line_width(5); ctx.set_dash([30, 30], -T * 600); ctx.move_to(760, 870); ctx.line_to(760, 936); ctx.line_to(560, 936); ctx.stroke(); ctx.set_dash([]); ctx.restore()
        ctx.save(); tr(ctx, BOWL); ctx.clip(); ctx.rectangle(200, 925, 400, max(1, lvl - 915)); ctx.clip()
        for pts, s in ((RIM_L, 1), ([(570, 935)] + RIM_R[::-1], -1)):
            for w, c, al in ((40, c1, .85), (18, AGUA3, .8)): ctx.new_path(); [ctx.line_to(px + s * 6, py) for px, py in pts]; ctx.set_source_rgba(*c, al * rim); ctx.set_line_width(w + 7 * math.sin(T * 13 + s)); ctx.stroke()
        burbujas(ctx, 280, 540, lvl - 30, lvl + 50, T, rim, 26, 8); ctx.restore()
    if tq < 876:
        d1, d2 = mix(AGUA, MAG, ttq * .85), mix(AGUA2, hexc("#A8106A"), ttq * .85); ctx.save(); ctx.rectangle(684, 640, 234, 238); ctx.clip(); onda(ctx, tq, T, 680, 924, 2.5, 890); ctx.set_source(lin(0, tq, 0, 880, (0, mix(d1, AGUA3, .25), .92), (1, d2, .95))); ctx.fill(); onda(ctx, tq, T, 680, 924, 2.5, 890); ctx.set_source_rgba(1, 1, 1, .75); ctx.set_line_width(4); ctx.stroke(); ctx.restore()


def tanque(ctx, T, tq=714, tapon=0.0, palanca=0.0, luz=0.0):
    """Piezas del tanque. tapon 0 cerrado, 1 levantado; palanca 0 en reposo, 1 abajo."""
    ctx.set_line_cap(1); ctx.set_line_join(1)
    ctx.set_source(lin(800, 0, 824, 0, (0, hexc("#F4F6F8")), (1, hexc("#9BA6B5")))); rrect(ctx, 802, 700, 20, 178, 6); ctx.fill()                    # rebosadero
    ctx.set_source(lin(866, 0, 890, 0, (0, hexc("#5A6A82")), (1, INK))); rrect(ctx, 868, 664, 18, 214, 6); ctx.fill(); rrect(ctx, 856, 656, 42, 26, 8); ctx.fill()
    fy = min(tq, 846); rrect(ctx, 851, fy - 22, 52, 44, 12); ctx.set_source(lin(851, 0, 903, 0, (0, hexc("#FFDD70")), (1, hexc("#E89F14")))); ctx.fill_preserve(); ctx.set_source_rgb(*hexc("#A96C06")); ctx.set_line_width(2.5); ctx.stroke()
    an = tapon * 1.05; tx, ty = 795 - 58 * math.cos(an), 868 - 58 * math.sin(an); ay = 688 - palanca * 34
    ctx.set_source_rgb(*hexc("#44536A")); ctx.set_line_width(3.5); ctx.set_dash([4, 5]); ctx.new_path(); ctx.move_to(752, ay); ctx.curve_to(752, lerp(ay, ty, .5), tx + 12 * (1 - tapon), lerp(ay, ty, .6), tx, ty - 4); ctx.stroke(); ctx.set_dash([])
    ctx.save(); ctx.translate(795, 868); ctx.rotate(an); ctx.set_source_rgb(*hexc("#B3261E")); rrect(ctx, -72, -10, 76, 15, 7); ctx.fill(); ctx.new_path(); ctx.arc(-35, 3, 20, 0, math.pi); ctx.fill(); ctx.restore(); ctx.arc(797, 868, 6, 0, PI2); ctx.set_source_rgb(*INK); ctx.fill()
    ctx.set_source_rgb(*INK); ctx.set_line_width(9); ctx.move_to(672, 688); ctx.line_to(752, ay); ctx.stroke(); ctx.save(); ctx.translate(664, 688); ctx.rotate(-palanca * .62)
    ctx.set_source(lin(0, -14, 0, 14, (0, hexc("#FFE48A") if luz > .5 else hexc("#FFFFFF")), (1, hexc("#7C889A")))); rrect(ctx, -92, -13, 96, 26, 13); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(4); ctx.stroke(); ctx.arc(0, 0, 17, 0, PI2); ctx.fill(); ctx.restore()


def sif(k):
    """Etapas de la descarga: 0-1 sube, 1-2 se llena el tubo, 2-3 se vacía la taza, 3-4 entra aire."""
    if k < 1: return dict(lvl=lerp(WEIR, 1012, ease(k)), hilo=min(1, k * 3) if k > .02 else 0, amp=3 + 5 * k)
    if k < 2: return dict(lvl=lerp(1012, 1028, k - 1), tubo=(LCR - 150, lerp(LCR, LT, (k - 1) ** 1.3)), hilo=1, amp=7)
    if k < 3: return dict(lvl=lerp(1028, 1190, (k - 2) ** 1.2), tubo=(0, LT), amp=6)
    return dict(lvl=1190 - 14 * ease(k - 3), tubo=(lerp(30, LT, ease(min(1, k - 3)) ** 1.5), LT) if k < 4 else None, amp=5 if k < 4 else 3)


# ---------- objetos
def balde(ctx, x, y, rot, s=1.0, lleno=1.0, col=(AMA, hexc("#E39A10"))):
    """El labio derecho queda en (x, y); rot en radianes lo inclina hacia la derecha."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rotate(rot); ctx.set_line_join(1); ctx.set_line_cap(1)
    ctx.set_source_rgb(*hexc("#5D6A7E")); ctx.set_line_width(9); ctx.new_path(); ctx.move_to(-206, 10); ctx.curve_to(-190, -110, -30, -110, -6, 10); ctx.stroke()
    P = lambda: poly(ctx, [(-212, 0), (0, 0), (-28, 218), (-184, 218)])
    P(); ctx.set_source(lin(-212, 0, 0, 0, (0, mix(col[0], (1, 1, 1), .35)), (.45, col[0]), (1, col[1]))); ctx.fill()
    rrect(ctx, -222, -10, 232, 30, 12); ctx.set_source_rgb(*mix(col[0], (1, 1, 1), .3)); ctx.fill_preserve(); ctx.set_source_rgb(*mix(col[1], (0, 0, 0), .25)); ctx.set_line_width(4); ctx.stroke(); P(); ctx.stroke(); ctx.set_source_rgba(1, 1, 1, .5); rrect(ctx, -180, 44, 16, 120, 8); ctx.fill(); ctx.restore()


def vaso(ctx, x, y, rot, s=1.0, lleno=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rotate(rot); P = lambda: poly(ctx, [(-130, 0), (0, 0), (-16, 176), (-114, 176)])
    P(); ctx.set_source_rgba(1, 1, 1, .5); ctx.fill(); ctx.save(); P(); ctx.clip(); ctx.translate(-65, 176 - 150 * lleno); ctx.rotate(-rot); ctx.rectangle(-400, 0, 800, 500); ctx.set_source_rgba(*AGUA, .9 if lleno > .03 else 0); ctx.fill(); ctx.restore()
    P(); ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(9); ctx.set_line_join(1); ctx.stroke_preserve(); ctx.set_source_rgba(*INK, .55); ctx.set_line_width(3); ctx.stroke(); ctx.restore()


def chorro(ctx, x0, y0, x1, y1, w, T, a=1.0, prog=1.0):
    """Agua que cae desde (x0,y0) hasta (x1,y1)."""
    if a <= .02 or prog <= .02: return
    pts = [(lerp(x0, x1, 1 - (1 - f) ** 2.2), lerp(y0, y1, f ** 1.35)) for f in np.linspace(0, prog, 22)]
    for ww, c, al in ((w, AGUA, .95), (w * .62, mix(AGUA, AGUA3, .55), .9), (w * .2, (1, 1, 1), .85)):
        L_, R_ = [], []
        for i, (x, y) in enumerate(pts): h = ww / 2 * (1 - .25 * i / 22) * (1 + .1 * math.sin(i * 1.1 - T * 22)); L_.append((x - h, y)); R_.append((x + h, y))
        poly(ctx, L_ + R_[::-1]); ctx.set_source_rgba(*c, al * a); ctx.fill()
    if prog > .95:
        for i in range(12): ph = (T * 2.6 + i / 12) % 1; an = -math.pi * (.12 + .76 * ((i * 7) % 12) / 12); ctx.new_path(); ctx.arc(x1 + math.cos(an) * w * 1.3 * ph, y1 + math.sin(an) * w * 1.1 * ph + 60 * ph * ph, 7 * (1 - ph) + 2, 0, PI2); ctx.set_source_rgba(*AGUA3, a * (1 - ph)); ctx.fill()


SAL = [EJE[i] for i in range(len(EJE) - 1, -1, -1) if EJE[i][0] > -560] + cat([(470, 1232), (420, 1150), (400, 1020), (390, 880), (380, 700), (300, 560)], 12); LS = LineString(SAL); LSC = LS.project(LineString([(700, 1054), (700, 1056)]).interpolate(.5, normalized=True))
def olor(ctx, tope, T, a=1.0, n=13, ini=480):
    """Volutas de mal olor que suben por el tubo hasta la distancia 'tope'."""
    if a <= .01: return
    G1, G2 = hexc("#C6E45C"), hexc("#7FA32A"); ctx.set_line_cap(1); ctx.set_line_join(1)
    def pos(u, o): p, p2 = LS.interpolate(u), LS.interpolate(u + 3); d = math.atan2(p2.y - p.y, p2.x - p.x); return p.x - math.sin(d) * o, p.y + math.cos(d) * o
    m = int(n * 2.6)
    for i in range(m):          # nubecitas de gas
        ph = (T * .15 + i / m) % 1; x, y = pos(lerp(ini, tope, ph), 17 * math.sin(i * 2.4 + T * 1.3)); f = a * min(1, ph * 6) * min(1, (1 - ph) * 9 + .2); R = 15 + 7 * math.sin(i * 1.7) + 9 * max(0, (lerp(ini, tope, ph) - LSC - 330) / 700); ctx.new_path(); ctx.arc(x, y, R, 0, PI2); ctx.set_source_rgba(*G2, .55 * f); ctx.fill(); ctx.arc(x - R * .2, y - R * .25, R * .68, 0, PI2); ctx.set_source_rgba(*G1, .6 * f); ctx.fill()
    for i in range(n):          # volutas cortas
        ph = (T * .15 + (i + .5) / n) % 1; s = lerp(ini, tope, ph); ctx.new_path()
        for k in range(10): ctx.line_to(*pos(min(tope, s + k * 6), 9 * math.sin(k * .95 + T * 4 + i * 2) + 10 * math.sin(i * 2.1)))
        f = a * min(1, ph * 6) * min(1, (1 - ph) * 7 + .25); ctx.set_source_rgba(*hexc("#4A6410"), f); ctx.set_line_width(7); ctx.stroke()


# ---------- letras en relieve, tarjetas y cámara
def tit(ctx, t, y, size=96, a=1.0, col=CREMA, x=540, mx=960, lado=CORAL2):
    if a <= .01: return
    ctx.select_font_face("Poppins", 0, 1); ctx.set_font_size(size); w = ctx.text_extents(t)[4]
    if w > mx: size *= mx / w; ctx.set_font_size(size); w = ctx.text_extents(t)[4]
    s = max(.01, a + .16 * math.sin(min(1, a) * math.pi)); ctx.save(); ctx.translate(x, y - size * .35); ctx.scale(s, s); ctx.set_line_join(1); d = int(size * .13)
    def P(dx, dy): ctx.move_to(-w / 2 + dx, size * .35 + dy); ctx.text_path(t)
    ctx.new_path(); P(d + 7, d + 10); ctx.set_source_rgba(.05, .08, .16, .35); ctx.set_line_width(size * .2); ctx.stroke_preserve(); ctx.fill()
    for k in range(d, -1, -2): P(k * .75, k); ctx.set_source_rgb(*mix(INK, (0, 0, 0), .15 * k / max(1, d))); ctx.set_line_width(size * .17); ctx.stroke_preserve(); ctx.fill()
    P(0, 0); ctx.set_source_rgb(*col); ctx.fill(); ctx.restore()


def tarj(ctx, x, y, t, a=1.0, size=44, a_=None, bg=CREMA, fg=INK, borde=CORAL):
    """Tarjeta de maqueta; a_=(x,y) dibuja un alfiler hasta la pieza."""
    if a <= .01: return
    ctx.select_font_face("Poppins", 0, 1); ctx.set_font_size(size); ls = t.split("|"); ws = [ctx.text_extents(l)[4] for l in ls]; w = max(ws) + size * 1.1; h = size * (1.18 * len(ls) + .62); e = ease(a); x = max(44 + w / 2, min(W - 44 - w / 2, x)); ctx.push_group()
    if a_:
        X, Y = lerp(x, a_[0], e), lerp(y, a_[1], e)
        for lw, c in ((11, INK), (5, CREMA)): ctx.set_source_rgb(*c); ctx.set_line_width(lw); ctx.set_line_cap(1); ctx.move_to(x, y); ctx.line_to(X, Y); ctx.stroke()
        for r, c in ((17, INK), (11, AMA)): ctx.new_path(); ctx.arc(X, Y, r, 0, PI2); ctx.set_source_rgb(*c); ctx.fill()
    ctx.save(); ctx.translate(x, y); s = .6 + .4 * e; ctx.scale(s, s); ctx.set_source_rgba(.05, .08, .16, .3 * e); rrect(ctx, -w / 2 + 8, -h / 2 + 11, w, h, 14); ctx.fill(); ctx.set_source_rgb(*bg); rrect(ctx, -w / 2, -h / 2, w, h, 14); ctx.fill_preserve(); ctx.set_source_rgb(*borde); ctx.set_line_width(6); ctx.stroke()
    ctx.set_source_rgb(*fg)
    for i, l in enumerate(ls): ctx.move_to(-ws[i] / 2, -h / 2 + size * (1.18 * i + 1.13)); ctx.show_text(l)
    ctx.restore(); ctx.pop_group_to_source(); ctx.paint_with_alpha(min(1, a * 1.4))


def camara(ctx, cx, cy, z):
    ctx.translate(540, 1000); ctx.scale(z, z); ctx.translate(-cx, -cy); return lambda x, y: (540 + (x - cx) * z, 1000 + (y - cy) * z)


def prohibido(ctx, x, y, r, a):
    if a <= .01: return
    s = a + .25 * math.sin(a * math.pi); r *= s
    for lw, c in ((26, CREMA), (16, hexc("#D7261E"))): ctx.set_source_rgb(*c); ctx.set_line_width(lw); ctx.set_line_cap(1); ctx.new_path(); ctx.arc(x, y, r, 0, PI2); ctx.stroke(); ctx.move_to(x - r * .7, y - r * .7); ctx.line_to(x + r * .7, y + r * .7); ctx.stroke()


def reloj(ctx, x, y, r, f, a):
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.scale(a, a); ctx.new_path(); ctx.arc(8, 12, r + 10, 0, PI2); ctx.set_source_rgba(.05, .08, .16, .3); ctx.fill(); ctx.arc(0, 0, r + 10, 0, PI2); ctx.set_source_rgb(*INK); ctx.fill(); ctx.arc(0, 0, r, 0, PI2); ctx.set_source_rgb(*CREMA); ctx.fill()
    ctx.move_to(0, 0); ctx.arc(0, 0, r * .86, -math.pi / 2, -math.pi / 2 + PI2 * f / 6 + .001); ctx.close_path(); ctx.set_source_rgb(*AMA); ctx.fill(); ctx.set_source_rgb(*INK); ctx.set_line_cap(1)
    for k in range(12): an = k * PI2 / 12; ctx.set_line_width(7 if k % 3 == 0 else 4); ctx.move_to(r * .82 * math.cos(an), r * .82 * math.sin(an)); ctx.line_to(r * .92 * math.cos(an), r * .92 * math.sin(an)); ctx.stroke()
    ctx.set_line_width(9); an = -math.pi / 2 + PI2 * f / 6; ctx.move_to(0, 0); ctx.line_to(r * .72 * math.cos(an), r * .72 * math.sin(an)); ctx.stroke(); ctx.arc(0, 0, 10, 0, PI2); ctx.fill(); ctx.restore()


def enchufe(ctx, x, y, s, a):
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.scale(s * a, s * a); ctx.set_source_rgb(*INK); ctx.set_line_width(16); ctx.set_line_cap(1); ctx.new_path(); ctx.move_to(0, 70); ctx.curve_to(0, 130, 60, 100, 50, 160); ctx.stroke(); rrect(ctx, -56, -26, 112, 100, 26); ctx.fill(); ctx.rectangle(-34, -78, 16, 56); ctx.rectangle(18, -78, 16, 56); ctx.fill(); ctx.set_source_rgb(*AMA); poly(ctx, [(8, -10), (-24, 32), (-2, 32), (-10, 62), (24, 18), (2, 18)]); ctx.fill(); ctx.restore()


def motor(ctx, x, y, s, a):
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.scale(s * a, s * a); ctx.set_source_rgb(*INK)
    for k in range(8): ctx.save(); ctx.rotate(k * PI2 / 8); rrect(ctx, -15, -84, 30, 40, 7); ctx.fill(); ctx.restore()
    ctx.new_path(); ctx.arc(0, 0, 60, 0, PI2); ctx.fill(); ctx.arc(0, 0, 26, 0, PI2); ctx.set_source_rgb(*AMA); ctx.fill(); ctx.restore()


def papelitos(ctx, T, k, a=1.0):
    """Trocitos de papel: flotan y se van con el agua."""
    for i in range(7):
        x, y, r = 330 + i * 30, sif(k)["lvl"] - 5 + 5 * math.sin(T * 4 + i), .4 * math.sin(T * 2 + i)
        if k > 2: f = min(1, max(0, (k - 2) * 1.5 - i * .07)); s = f ** 1.4 * (LT * .55); px, py, d = at(s); g = min(1, f * 5); x, y, r = lerp(x, px, g), lerp(y, py, g), r + f * 9
        if x < -200: continue
        ctx.save(); ctx.translate(x, y); ctx.rotate(r); rrect(ctx, -15, -11, 30, 22, 4); ctx.set_source_rgba(1, 1, 1, a); ctx.fill_preserve(); ctx.set_source_rgba(*SOMB, a); ctx.set_line_width(2); ctx.stroke(); ctx.restore()


def scene(ctx, sc, p, t, w, T):
    prep(); q = lambda word, d=.42, off=-.1: ease((t - w(word) - off) / d); q0 = lambda s, d=.42: ease((t - s) / d); seg = lambda a, b: max(0, min(1, (t - a) / max(.05, b - a)))
    def base(cam, muro_, st=None, k=None, **tk):
        ctx.save(); S = camara(ctx, *cam); pon(ctx, L[muro_]); pon(ctx, L["atras2" if sc == "dye" else "atras"]); st = dict(st or {}); kw = {**(sif(k) if k is not None else {}), **st}; agua(ctx, T, **kw); tanque(ctx, T, kw.get("tq", 714), **tk); return S
    fin = lambda: pon(ctx, L["frente2" if sc == "dye" else "frente"])
    if sc == "hook":
        b = w("balde"); k = 0 if t < b - .5 else seg(b - .5, b + .15) + seg(b + .15, b + .55); S = base((540, 950, lerp(1, 1.05, p)), "teal", None, k); fin()
        go = ease(seg(.0, 1.1)); inc = ease(seg(b - 1.0, b - .45)); x, y = lerp(286, 372, go), lerp(760, 776, go) + 10 * math.sin(T * 2.4) * (1 - inc); rot = lerp(-.1, .25, go) + .95 * inc
        chorro(ctx, x + 6, y + 6, 420, sif(k)["lvl"], 74, T, 1, seg(b - .75, b - .42)); balde(ctx, x, y, rot, .8); lx, ly = 612, 690; prohibido(ctx, lx, ly, 70, max(.001, ease(seg(.25, .6)))); ctx.restore()
        tit(ctx, "SIN TOCAR", 505, 92); tit(ctx, "LA PALANCA", 598, 92, col=AMA)
    elif sc == "cup":
        g = w("vaso"); f = seg(0, .5) * .999 + 1 * (t > .5) * seg(.5, .95) + seg(.95, w("va.") + .35) + seg(w("va.") + .35, w("va.") + .9); back = ease((t - g + .75) / .55); k = 1 + f if back <= 0 else 0
        S = base((lerp(480, 460, back), 878, 1.2), "teal" if back <= 0 else "rosa", None if back <= 0 else dict(lvl=WEIR - 5 * abs(math.sin(T * 3)), hilo=.8 * q("vaso", .4), amp=4), k if back <= 0 else None)
        if back <= 0: papelitos(ctx, T, k)
        fin()
        if back <= 0: o = ease(seg(0, .7)); balde(ctx, 372 - 330 * o, 742 - 60 * o, 1.1 - .5 * o, .86)
        else:
            c = ((t - g + .35) / .92) % 1; inc = ease(c / .3) * (1 - ease((c - .75) / .25)); chorro(ctx, 392, 800, 420, WEIR, 26, T, min(1, inc * 2) if c < .8 else 0, max(0, min(1, (c - .18) / .2))); vaso(ctx, 388, 790, .15 + 1.05 * inc, .8, 1 - .92 * ease((c - .2) / .5))
        ctx.restore()
        if back <= 0: tit(ctx, "DE GOLPE:", 510, 92); tit(ctx, "TODO SE VA", 606, 92, col=AMA, a=max(.001, q("va.", .3, -.35)))
        else: tit(ctx, "VASO POR VASO:", 510, 92, a=back); tit(ctx, "NADA", 640, 140, col=AMA, a=q("nada.", .3, -.15))
    elif sc == "siphon":
        z = ease(p * 1.6); S = base((lerp(560, 640, z), lerp(900, 868, z), lerp(1.1, 1.38, z)), "lila"); fin()
        u = w("sube,"); s1 = LE.project(LineString([(640, 1088), (640, 1092)]).interpolate(.5, normalized=True)); ends = [(u - .1, 20), (w("vuelta") - .1, s1), (w("baja.") - .05, LCR + 90), (w("baja.") + .65, LT * .62)]; h = 20
        for (a, sa), (b, sb) in zip(ends, ends[1:]):
            if t >= a: h = lerp(sa, sb, seg(a, b))
        gl = .5 + .5 * math.sin(T * 5); a0 = ease(seg(.15, .7)); ctx.save(); tr(ctx, TUBO.intersection(box(-700, 900, 1700, 1402)).difference(BOWL)); ctx.set_source_rgba(*AMA, a0 * (.25 + .2 * gl) * (1 if t < u + 3 else .6)); ctx.fill_preserve(); ctx.set_source_rgba(*AMA, a0); ctx.set_line_width(9); ctx.stroke(); ctx.restore()
        cinta(ctx, 20, h, 25, INK, 1); cinta(ctx, 20, h, 13, AMA, 1)
        if h > 40: x, y, d = at(h); ctx.save(); ctx.translate(x, y); ctx.rotate(d); poly(ctx, [(44, 0), (-14, -36), (-14, 36)]); ctx.set_line_join(1); ctx.set_source_rgb(*INK); ctx.set_line_width(14); ctx.stroke_preserve(); ctx.set_source_rgb(*AMA); ctx.fill(); ctx.restore()
        ctx.restore(); big_ = q("sifón.", .35, -.12); tit(ctx, "ESCONDIDO ATRÁS", 560, 84, a=q("escondido", .35) * (1 - big_)); tit(ctx, "EL SIFÓN", 590, 150, col=AMA, a=big_)
        tarj(ctx, 230, 1580, "1. SUBE", q("sube,"), a_=S(604, 1140)); tarj(ctx, 300, 1090, "2. DA LA VUELTA", q("vuelta", .42, -.5), a_=S(690, 1050)); tarj(ctx, 920, 1440, "3. BAJA", q("baja."), a_=S(776, 1230))
    elif sc == "trickle":
        S = base((560, 880, 1.32), "miel", dict(lvl=WEIR - 5 * abs(math.sin(T * 3)), hilo=q("sobra", .4, -.6), amp=4)); fin()
        c = (t / 1.05) % 1; inc = ease(c / .3) * (1 - ease((c - .75) / .25)); chorro(ctx, 372, 856, 400, WEIR, 24, T, min(1, inc * 2) if c < .8 else 0, max(0, min(1, (c - .18) / .2))); vaso(ctx, 366, 846, .15 + 1.05 * inc, .72, 1 - .92 * ease((c - .2) / .5))
        g = q("taza", .5, -.2)
        if g > .01: ctx.set_source_rgb(*INK); ctx.set_line_width(8); ctx.set_dash([20, 16]); ctx.move_to(262, WEIR - 26); ctx.line_to(262 + 280 * g, WEIR - 26); ctx.stroke(); ctx.set_dash([])
        ctx.restore(); tit(ctx, "CON POCA AGUA", 540, 96); tarj(ctx, 880, 1130, "LO QUE SOBRA|SE ESCURRE", q("curva"), 44, S(712, 1078)); tarj(ctx, 250, 1610, "LA TAZA|SIGUE IGUAL", q("taza"), 48, S(420, 1130))
    elif sc == "full":
        a, b, c, d = w("golpe,") - .7, w("llena") + .1, w("caer,"), w("vacía.") + .3; k = seg(a, b) + seg(b, c + .3) + seg(c + .5, d) + .15 * seg(d, d + .4)
        z = ease(p * 1.3); S = base((lerp(530, 580, z), lerp(886, 876, z), lerp(1.2, 1.3, z)), "teal", None, k); fin(); inc = ease(seg(a - .5, a + .05)) * (1 - ease(seg(b, b + .5))); o = ease(seg(b + .1, b + .8))
        chorro(ctx, 380, 800, 416, sif(k)["lvl"], 74, T, 1 - ease(seg(b - .1, b + .2)), seg(a - .1, a + .15)); balde(ctx, 376 - 420 * o, 796 - 60 * o, .15 + inc, .84)
        if k >= 2:
            for i in range(3): s = LCR + 110 + ((T * 260 + i * 190) % 560); x, y, dd = at(s); ctx.save(); ctx.translate(x, y); ctx.rotate(dd); f = min(1, (k - 2) * 6); poly(ctx, [(30, 0), (-14, -24), (-4, 0), (-14, 24)]); ctx.set_source_rgba(1, 1, 1, .95 * f); ctx.fill(); ctx.restore()
        ctx.restore(); v = q("vacía.", .35, -.15); tit(ctx, "MUCHA, DE GOLPE", 540, 96, a=1 - q("caer,", .3)); tit(ctx, "UNA JALA A LA OTRA", 540, 90, a=q("arrastra", .35, -.3) * (1 - v)); tit(ctx, "¡SE VACÍA!", 570, 140, col=AMA, a=v)
        tarj(ctx, 880, 1120, "TUBO LLENO", q("completo."), 48, S(716, 1040))
    elif sc == "air":
        en = w("aire."); k = 2.86 + .14 * seg(0, en - .3) + 1.0 * seg(en - .3, w("corta.") + .3); S = base((610, 872, 1.36), "lila", None, k); ctx.save(); tr(ctx, VACIO); ctx.clip()
        a = 1 - .75 * seg(w("corta."), w("corta.") + .5); burbujas(ctx, 430, 600, 1090, 1260, T * 1.6, a, 26, 9); s0 = 10
        for i in range(26): q_ = BUR[i]; s = 20 + ((T * (260 + 180 * q_[0]) + q_[1] * 700) % 620); x, y, d = at(s); o = (q_[2] - .5) * 56; ctx.new_path(); ctx.arc(x - math.sin(d) * o, y + math.cos(d) * o, 5 + 11 * q_[3], 0, PI2); ctx.set_source_rgba(1, 1, 1, .85 * a); ctx.fill_preserve(); ctx.set_source_rgba(*AGUA2, .6 * a); ctx.set_line_width(2.5); ctx.stroke()
        ctx.restore(); fin(); g = q("aire.", .4) * (1 - q("corta.", .4, .3)); ctx.restore()
        for i in range(2): x, y = S(330 + i * 95, 905 + i * 10); arrow(ctx, x, y + 14 * math.sin(T * 8), 210, 1.35, AMA, g, 32)
        sh = 7 * math.sin(T * 34) * (1 - q("aire.", .3)); tit(ctx, "¡GLU GLU GLU!", 550, 118, x=540 + sh, a=1 - q("aire.", .25)); tit(ctx, "ES AIRE", 570, 150, col=AMA, a=q("aire.", .3)); tarj(ctx, 300, 1650, "SIFÓN CORTADO", q("corta."), 52, S(775, 1290))
    elif sc == "lever":
        a = w("palanca"); u = w("levanta"); g = w("suelta"); b = w("balde"); z = ease((t - g) / .9); pal = ease(seg(a - .15, a + .15)) * (1 - .0); tap = ease(seg(u - .05, u + .3)); tq = lerp(714, 868, seg(g - .15, g + 1.7)); fl = ease(seg(g - .1, g + .2)); k = seg(g + .3, g + 1.4) + seg(g + 1.4, g + 2.0)
        S = base((lerp(800, 610, z), lerp(778, 866, z), lerp(1.9, 1.28, z)), "miel", {**sif(k), "rim": fl * (1 - .0), "tq": tq}, None, tapon=tap, palanca=pal, luz=1 if t < u else 0); fin(); m = q("balde", .4)
        ctx.restore()
        if m > .01: x, y = S(801, 768); s = 1.62 * (.8 + .2 * m); ctx.push_group(); balde(ctx, x + 106 * s, y - 104 * s, 0, s); ctx.pop_group_to_source(); ctx.paint_with_alpha(.8 * m)
        tit(ctx, "¿Y LA PALANCA?", 550, 108, a=1 - q("solo", .25, -.3)); tit(ctx, "LA PALANCA SOLO", 520, 84, a=q("solo", .35, -.2) * (1 - q("balde", .3, -.35))); tit(ctx, "LEVANTA UN TAPÓN", 612, 84, col=AMA, a=q("levanta", .35) * (1 - q("balde", .3, -.35))); tit(ctx, "ES TU BALDE", 520, 96, a=q("balde", .35)); tit(ctx, "AUTOMÁTICO", 618, 96, col=AMA, a=q("automático.", .35, -.2))
        tarj(ctx, 480, 1400, "TAPÓN", q("tapón.", .35, -.25) * (1 - q("suelta", .3)), 54, S(757, 850))
    elif sc == "refill":
        c = w("cae,"); f0 = w("tanque"); f1 = w("cierra") + .3; tq = lerp(866, 714, ease(seg(c + .1, f1))); tap = 1 - ease(seg(c - .3, c)); ll = 1 if t < f1 else 0
        S = base((790, 778, 1.95), "rosa", dict(tq=tq), None, tapon=tap, palanca=1 - ease(seg(0, .4)))
        if c < t < f1 + .1: ctx.set_source_rgba(*AGUA, .95); ctx.set_line_width(10 + 2 * math.sin(T * 30)); ctx.set_line_cap(1); ctx.new_path(); ctx.move_to(858, 676); ctx.curve_to(838, 690, 838, 720, 838, min(872, tq)); ctx.stroke(); burbujas(ctx, 824, 852, tq - 10, tq + 26, T, 1, 9, 4)
        fin(); ctx.restore(); s = q("motor", .4); nc = 1 - s
        tit(ctx, "SE LLENA SOLO", 560, 104, a=q("tanque", .35) * nc); tarj(ctx, 300, 1390, "EL TAPÓN CAE", q("cae,") * (1 - q("flotador", .3)), 50, S(760, 868)); tarj(ctx, 800, 1390, "EL FLOTADOR SUBE|Y CIERRA EL PASO", q("flotador"), 46, S(877, tq))
        x0 = 250; tit(ctx, "SIN MOTOR", 540, 82, a=s); tit(ctx, "SIN ELECTRICIDAD", 626, 82, col=AMA, a=q("electricidad.", .35, -.25)); e2 = q("electricidad.", .4, -.2)
        if s > .01: ctx.set_source_rgb(*CREMA); ctx.new_path(); ctx.arc(230, 1530, 112 * s, 0, PI2); ctx.fill(); motor(ctx, 230, 1530, .8, s); prohibido(ctx, 230, 1530, 112, s)
        if e2 > .01: ctx.set_source_rgb(*CREMA); ctx.new_path(); ctx.arc(850, 1580, 112 * e2, 0, PI2); ctx.fill(); enchufe(ctx, 850, 1566, .8, e2); prohibido(ctx, 850, 1580, 112, e2)
    elif sc == "seal":
        o = q("olores", .7, -1.5); ta = q("tapa", .4); S = base((560, 940, 1.05), "lila"); olor(ctx, lerp(500, LSC + 50, o), T, min(1, o * 2)); fin()
        if ta > .01: ctx.save(); tr(ctx, unary_union([BOWL, TUBO]).intersection(box(150, WEIR, 700, 1320))); ctx.set_source_rgba(*AMA, .9 * ta); ctx.set_line_width(10 + 3 * math.sin(T * 6)); ctx.set_line_join(1); ctx.stroke(); ctx.restore()
        ctx.restore(); tit(ctx, "¿Y ESTA AGUA?", 540, 104, a=1 - ta); tit(ctx, "ES UNA TAPA", 550, 124, col=AMA, a=ta); tarj(ctx, 250, 760, "SIEMPRE|QUEDA AQUÍ", q("queda") * (1 - ta), 46, S(400, 1110)); tarj(ctx, 250, 1560, "ALCANTARILLA", q("alcantarilla.", .4, -.3), 44, S(330, 1602)); tarj(ctx, 365, 1000, "EL OLOR NO|PUEDE PASAR", q("contra", .4, .2), 46, S(700, 1060))
    elif sc == "dry":
        ev = w("evapora."); bj = w("baja"); lo = ease(seg(.5, ev + .3)); fl = ease(seg(bj, bj + .25)) * (1 - ease(seg(bj + 1.2, bj + 1.6))); re = ease(seg(bj + .1, bj + 1.3)); lvl = lerp(lerp(WEIR, 1212, lo), WEIR, re); pas = ease(seg(w("mal") - .6, ev + .1)); paso = (lerp(LSC + 50, LS.length, pas)) if lo > .5 else LSC + 50; esc = 1 - ease(seg(bj + .25, bj + .9))
        S = base((540, 940, 1.05), "miel", dict(lvl=lvl, rim=fl, tq=lerp(714, 850, seg(bj + .1, bj + 1.4)), hilo=0), None, palanca=ease(seg(bj - .1, bj + .15)) * (1 - ease(seg(bj + 1.1, bj + 1.4))), tapon=fl)
        olor(ctx, paso if re < .6 else LSC + 50, T, esc if re < .75 else .9, 13 + int(9 * pas)); va = min(1, lo * 5) * (1 - ease(seg(ev + .2, ev + .5)))
        for i in range(6):
            ph = (T * .5 + i / 6) % 1; ctx.new_path()
            for j in range(12): ctx.line_to(290 + i * 45 + 9 * math.sin(j * .6 + T * 3 + i), lvl - 20 - ph * 170 - j * 6)
            ctx.set_line_cap(1); ctx.set_source_rgba(1, 1, 1, .9 * va * min(1, ph * 5) * (1 - ph)); ctx.set_line_width(11); ctx.stroke()
        fin()
        if re < .1:             # telaraña: nadie lo usa
            ctx.set_source_rgba(1, 1, 1, .85); ctx.set_line_width(3)
            for r in (36, 72, 108): ctx.new_path(); ctx.move_to(647, 640 + r); ctx.curve_to(620, 640 + r * .8, 662 - r * .7, 660, 647 - r, 640); ctx.stroke()
            for an in (1.6, 2.1, 2.6, 3.1): ctx.move_to(647, 640); ctx.line_to(647 + 118 * math.cos(an), 640 + 118 * math.sin(an)); ctx.stroke()
        ctx.restore(); L2 = q("listo.", .3, -.15); m = q("mal", .35, -.2) * (1 - q("baja", .3, -.2)); tit(ctx, "BAÑO SIN USO", 540, 104, a=1 - q("mal", .3, -.25)); tit(ctx, "HUELE MAL", 550, 124, col=hexc("#C7E85A"), a=m); tit(ctx, "BAJA LA PALANCA", 540, 100, a=q("baja", .35) * (1 - L2)); tit(ctx, "¡LISTO!", 570, 160, col=AMA, a=L2)
        tarj(ctx, 260, 1560, "EL AGUA|SE EVAPORA", q("agua", .4) * (1 - q("baja", .3)), 48, S(455, 1225))
    elif sc == "dye":
        c = w("colorante"); d = w("diez"); pi = w("pinta,"); tin = ease(seg(c + .3, c + 1.5)); fu = seg(d, pi + .3); S = base((575, 900, 1.08), "rosa", dict(tinte=ease(fu), ttq=tin), None, tapon=.07)
        if fu > .02: ctx.save(); tr(ctx, unary_union([CANAL, BOWL])); ctx.clip(); ctx.set_source_rgb(*MAG); ctx.set_line_width(9); ctx.new_path(); ctx.move_to(757, 872); ctx.line_to(757, 938); ctx.line_to(566, 944); [ctx.line_to(x - 7, y) for x, y in RIM_R[::-1] if 950 < y < WEIR + 6]; ctx.stroke(); ctx.restore()
        fin(); ctx.restore(); ap = ease(seg(c - .6, c - .1)) * (1 - ease(seg(c + 1.5, c + 1.9))); x, y = S(735, 640)
        if ap > .01:            # frasco gotero, con la tapa del tanque a un lado
            ctx.save(); [(ctx.new_path(), ctx.arc(x + 26, y + 30 + ((T * 1.7 + i / 3) % 1) * 90, 9, 0, PI2), ctx.set_source_rgb(*MAG), ctx.fill()) for i in range(3) if seg(c - .1, c) >= 1 and t < c + 1.5]; ctx.translate(x - 4, y - 48 - 260 * (1 - ap)); ctx.rotate(2.7); rrect(ctx, -44, -10, 88, 108, 20); ctx.set_source_rgb(*MAG); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(6); ctx.stroke(); poly(ctx, [(-24, -10), (24, -10), (9, -66), (-9, -66)]); ctx.set_source_rgb(*CREMA); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.stroke(); ctx.restore()
        reloj(ctx, 220, 760, 104, 10 * seg(w("espera") + .1, d + .9) / 10, q("espera", .4)); f = q("fuga.", .3, -.15)
        tit(ctx, "TRUCO", 530, 110, col=AMA, a=1 - q("colorante", .3)); tit(ctx, "COLORANTE EN EL TANQUE", 500, 78, a=q("colorante", .35, .1) * (1 - q("espera", .3))); tit(ctx, "ESPERA 10 MINUTOS", 530, 92, a=q("espera", .35) * (1 - f)); tit(ctx, "¡HAY FUGA!", 560, 140, col=AMA, a=f)
        tarj(ctx, 270, 1600, "SIN BAJAR|LA PALANCA", q("minutos."), 46); tarj(ctx, 780, 1600, "AGUA PINTADA", q("pinta,"), 46, S(455, 1170))
    elif sc == "cta":
        te = w("te"); k = 4 * seg(te - 1.0, te + 1.2); S = base((540, lerp(990, 950, ease(p)), lerp(1.14, 1.0, ease(p))), "teal", None, 0); fin(); g = .5 + .5 * math.sin(T * 5)
        ctx.save(); tr(ctx, unary_union([BOWL, TUBO]).intersection(box(150, WEIR, 700, 1320))); ctx.set_source_rgba(*AMA, .5 + .5 * g); ctx.set_line_width(9); ctx.set_line_join(1); ctx.stroke(); ctx.restore(); ctx.restore(); tit(ctx, "¿TÚ LO SABÍAS?", 545, 112, col=AMA); tarj(ctx, 250, 760, "LA TAPA|DE AGUA", q("agua"), 48, S(400, 1108)); tarj(ctx, 540, 1640, "CUÉNTAME ABAJO", q("te", .35), 52)


_y, _x = np.mgrid[0:H, 0:W].astype(np.float32); _v = np.clip(1.04 - .34 * (((_x - 540) / 760) ** 2 + ((_y - 960) / 1250) ** 2) ** 1.4, .6, 1.0); _g = np.random.default_rng(6).normal(0, .012, (H, W)).astype(np.float32); VIN = cv2.merge([np.clip((_v + _g) * 255, 0, 255).astype(np.uint8)] * 4)
N.POST = lambda fr, T: cv2.multiply(fr, VIN, scale=1 / 255)
N.scene = scene
if __name__ == "__main__": N.main()
