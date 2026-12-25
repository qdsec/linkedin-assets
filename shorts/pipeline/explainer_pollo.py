#!/usr/bin/env python3
"""¿Por qué no se lava el pollo? Afiche retro de cocina: rayos, tinta gruesa y puntos de imprenta."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, cairocffi as cairo
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/pollo.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "germ", "splash", "study", "salad", "lemon", "heat", "towel", "hands", "order", "cta"]
N.MUSIC_SEED = 71; N.MOOD = "jugueton"; N.HITS = [("study", "seis"), ("heat", "setenta")]
N.ENERGY = dict(hook=2, germ=1, splash=2, study=1, salad=2, lemon=1, heat=3, towel=1, hands=0, order=2, cta=3)
INK, CRM, MUS, MUS2, ROJO, ROJO2, TEAL, TEAL2, VERDE, VERDE2 = map(hexc, ("#2B1B20", "#FFF0CF", "#F3A22B", "#FFC45C", "#D43C2B", "#E8573F", "#1E7F7C", "#2F9C96", "#4F9A35", "#8CC63F"))
PIEL, PIEL2, DOR, DOR2, ACERO, ACERO2, AGUA, LIM = map(hexc, ("#F9C6A6", "#EDA584", "#D9822B", "#A9551A", "#DDE7E6", "#A9BFC0", "#5CC3E0", "#FFDD3C"))


# ---------- tinta, texto y fondo
def ol(ctx, path, col, lw=11, dark=None, dx=0, dy=0, a=1.0):
    """Relleno con contorno de tinta; dark = sombra plana corrida dentro de la figura."""
    ctx.save(); ctx.set_line_join(1); ctx.set_line_cap(1); path(); ctx.set_source_rgba(*(dark or col), a); ctx.fill()
    if dark: ctx.save(); path(); ctx.clip(); ctx.translate(dx, dy); path(); ctx.set_source_rgba(*col, a); ctx.fill(); ctx.restore()
    if lw: path(); ctx.set_source_rgba(*INK, a); ctx.set_line_width(lw); ctx.stroke()
    ctx.restore()


def tubo(ctx, segs, col, o=10):
    """Varias líneas gruesas que se ven como una sola figura con contorno."""
    ctx.save(); ctx.set_line_cap(1); ctx.set_line_join(1)
    for extra, c in ((o * 2, INK), (0, col)):
        ctx.set_source_rgb(*c)
        for pts, w in segs: ctx.new_path(); [ctx.line_to(*p) for p in pts]; ctx.set_line_width(w + extra); ctx.stroke()
    ctx.restore()


def el(ctx, x, y, rx, ry):
    ctx.save(); ctx.new_path(); ctx.translate(x, y); ctx.scale(rx, ry); ctx.arc(0, 0, 1, 0, PI2); ctx.restore(); ctx.close_path()


def pop(a): return max(.001, a + .18 * math.sin(min(1, max(0, a)) * math.pi))


def head(ctx, x, y, t, size, col=CRM, a=1.0, rot=-.025, mx=970):
    """Titular de afiche: Anton con contorno y sombra corrida."""
    if a <= .01: return
    font(ctx, size, "Anton"); w = ctx.text_extents(t)[4]
    if w > mx: size *= mx / w; font(ctx, size, "Anton"); w = ctx.text_extents(t)[4]
    ctx.save(); ctx.translate(x, y - size * .4); ctx.rotate(rot); s = pop(a); ctx.scale(s, s); ctx.set_line_join(1)
    for dx, dy, c, lw in ((size * .07, size * .08, INK, size * .2), (0, 0, INK, size * .2), (0, 0, col, 0)):
        ctx.move_to(-w / 2 + dx, size * .4 + dy); ctx.text_path(t); ctx.set_source_rgb(*c)
        if lw: ctx.set_line_width(lw); ctx.stroke_preserve()
        ctx.fill()
    ctx.restore()


def cinta(ctx, x, y, t, size=52, bg=CRM, fg=INK, a=1.0, rot=0.0):
    if a <= .01: return
    font(ctx, size, "Anton"); w = ctx.text_extents(t)[4] + size * .02 * len(t); h = size * 1.55; b = w / 2 + size * .5
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); s = pop(a); ctx.scale(s, s)
    P = lambda: poly(ctx, [(-b, -h / 2), (b, -h / 2), (b - 16, 0), (b, h / 2), (-b, h / 2), (-b + 16, 0)])
    ctx.save(); ctx.translate(8, 10); P(); ctx.set_source_rgba(*INK, .9); ctx.fill(); ctx.restore(); ol(ctx, P, bg, 8)
    ctx.set_source_rgb(*fg); font(ctx, size, "Anton"); cx = -w / 2
    for ch in t: ctx.move_to(cx, size * .43); ctx.show_text(ch); cx += ctx.text_extents(ch)[4] + size * .02
    ctx.restore()


DOTS = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); _c = cairo.Context(DOTS)
for _j in range(0, H // 26 + 2):
    for _i in range(0, W // 26 + 2):
        _r = 2.2 + 6.5 * max(0, (_j * 26 / H - .25)) ** 1.1; _c.arc(_i * 26 + (_j % 2) * 13, _j * 26, _r, 0, PI2); _c.set_source_rgba(*INK, .085); _c.fill()


def rayos(ctx, A, B, T, cx=540, cy=1050, n=18):
    ctx.set_source_rgb(*A); ctx.paint(); ctx.set_source_rgb(*B)
    for k in range(n): an = k * PI2 / n + T * .035; poly(ctx, [(cx, cy), (cx + 2200 * math.cos(an), cy + 2200 * math.sin(an)), (cx + 2200 * math.cos(an + math.pi / n), cy + 2200 * math.sin(an + math.pi / n))]); ctx.fill()
    ctx.set_source_surface(DOTS); ctx.paint()


def meson(ctx, y, c=ROJO, c2=None, tiles=False):
    ctx.rectangle(-10, y, W + 20, H); ctx.set_source_rgb(*c); ctx.fill(); ctx.rectangle(-10, y, W + 20, 46); ctx.set_source_rgb(*(c2 or CRM)); ctx.fill()
    ctx.set_source_rgb(*INK); ctx.set_line_width(11)
    for yy in (y, y + 46): ctx.move_to(-10, yy); ctx.line_to(W + 10, yy); ctx.stroke()


# ---------- personajes y objetos
def germ(ctx, x, y, s, t, a=1.0, rot=0.0, mood=1, col=VERDE2, face=True):
    """Bacilo con flagelos, como la salmonela."""
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot + .12 * math.sin(t * 3 + x)); k = pop(a) * s; ctx.scale(k, k); ctx.set_line_cap(1)
    for i, (bx, by, an) in enumerate(((-88, -14, 3.4), (-90, 16, 2.85), (-40, -44, 4.2), (-34, 44, 2.1), (34, -44, 5.0), (40, 44, 1.2))):
        ctx.new_path(); L = 92 if i < 2 else 58
        for j in range(15): d = j / 14 * L; o = 9 * math.sin(j * .9 - t * 9 + i) * min(1, j / 4); ctx.line_to(bx + d * math.cos(an) - o * math.sin(an), by + d * math.sin(an) + o * math.cos(an))
        ctx.set_source_rgb(*INK); ctx.set_line_width(8); ctx.stroke()
    ol(ctx, lambda: rrect(ctx, -100, -48, 200, 96, 48), col, 11, VERDE, 0, -15)
    ctx.set_source_rgba(1, 1, 1, .6); ctx.set_line_width(9); ctx.move_to(-56, -28); ctx.line_to(-14, -31); ctx.stroke()
    if face:
        bl = .15 if (t * .6 + x * .01) % 1 > .95 else 1
        for d in (26, 66): el(ctx, d, -8, 15, 17 * bl); ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke(); el(ctx, d + 4, -6, 6.5, 8 * bl); ctx.fill()
        ctx.set_line_width(6); ctx.new_path()
        if mood > 0: ctx.arc(47, 13, 13, .2, math.pi - .2)
        else: ctx.arc(47, 32, 12, math.pi + .3, -.3)
        ctx.stroke()
        for d, q in ((16, 1), (76, -1)): ctx.move_to(d - 9, -36 + (3 if q > 0 else 9) * mood); ctx.line_to(d + 11, -30 - (0 if q > 0 else 6) * mood + 3); ctx.stroke()
    ctx.restore()


def pollo(ctx, x, y, s, roast=0.0, t=0):
    A = tuple(lerp(p, q, roast) for p, q in zip(PIEL, DOR)); B = tuple(lerp(p, q, roast) for p, q in zip(PIEL2, DOR2))
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    def cola(): poly(ctx, [(-236, 40), (-300, -6), (-282, 62), (-300, 100), (-230, 96)])
    def cuerpo(): ctx.new_path(); ctx.move_to(-255, 62); ctx.curve_to(-275, -95, -150, -196, 10, -190); ctx.curve_to(150, -184, 246, -92, 244, 14); ctx.curve_to(240, 112, 130, 152, 0, 152); ctx.curve_to(-130, 152, -246, 144, -255, 62); ctx.close_path()
    def pata(): ctx.new_path(); ctx.move_to(24, 36); ctx.curve_to(30, -74, 160, -104, 224, -40); ctx.curve_to(256, -14, 294, -30, 330, -62); ctx.line_to(358, -26); ctx.curve_to(318, 24, 280, 46, 240, 68); ctx.curve_to(176, 140, 40, 134, 24, 36); ctx.close_path()
    def ala(): ctx.new_path(); ctx.move_to(-190, 6); ctx.curve_to(-176, -78, -74, -96, -34, -40); ctx.curve_to(-62, -6, -76, 8, -60, 52); ctx.curve_to(-110, 76, -184, 62, -190, 6); ctx.close_path()
    ol(ctx, cola, A, 11, B, 0, -12); ol(ctx, cuerpo, A, 12, B, -10, -30)
    ctx.set_line_cap(1); ctx.set_source_rgba(1, 1, 1, .62); ctx.set_line_width(15); ctx.new_path(); ctx.move_to(-188, -78); ctx.curve_to(-150, -140, -90, -160, -50, -166); ctx.stroke(); ctx.arc(-6, -166, 7.5, 0, PI2); ctx.fill()
    ctx.set_source_rgb(*B)
    for px, py in ((-20, -110), (30, -128), (78, -108), (10, -76), (-60, -124), (-210, 40), (-20, 100), (-80, 110)): ctx.arc(px, py, 5.5, 0, PI2); ctx.fill()
    ol(ctx, ala, A, 10, B, 0, -14)
    for cx, cy in ((338, -72), (368, -40)): ol(ctx, lambda: (ctx.new_path(), ctx.arc(cx, cy, 25, 0, PI2)), CRM, 10)
    ctx.set_source_rgb(*CRM); ctx.arc(344, -48, 21, 0, PI2); ctx.fill()
    ol(ctx, pata, A, 11, B, -4, -22); ctx.set_source_rgba(1, 1, 1, .5); ctx.set_line_width(11); ctx.new_path(); ctx.move_to(74, -20); ctx.curve_to(96, -46, 130, -54, 156, -50); ctx.stroke()
    if roast > .5:
        ctx.set_source_rgba(*INK, .5 * roast); ctx.set_line_width(9)
        for px in (-120, -60, 0): ctx.move_to(px, -120 - abs(px + 60) * -.1); ctx.line_to(px + 26, -92); ctx.stroke()
    ctx.restore()


def grifo(ctx, x, y, h, reach=230, on=1, t=0, yw=0):
    """x,y = base; el agua cae desde el pico hasta yw."""
    R = reach / 2; ctx.set_line_cap(0)
    def P(): ctx.new_path(); ctx.move_to(x, y); ctx.line_to(x, y - h + R); ctx.arc(x + R, y - h + R, R, math.pi, 0); ctx.line_to(x + reach, y - h + R + 60)
    if on > 0:
        X = x + reach; Y = y - h + R + 80; ctx.rectangle(X - 27, Y, 54, (yw - Y) * on); ctx.set_source_rgb(*AGUA); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(9); ctx.stroke()
        ctx.set_source_rgba(1, 1, 1, .85); ctx.set_line_width(7); ctx.set_line_cap(1)
        for i in range(5): ph = (t * 2.4 + i / 5) % 1; yy = Y + ph * (yw - Y - 70) * on; ctx.move_to(X - 12 + (i % 3) * 12, yy + 10); ctx.line_to(X - 12 + (i % 3) * 12, yy + 54); ctx.stroke()
    ctx.set_line_cap(0)
    for lw, c in ((78, INK), (56, TEAL2)): P(); ctx.set_source_rgb(*c); ctx.set_line_width(lw); ctx.stroke()
    ctx.new_path(); ctx.move_to(x - 13, y - 10); ctx.line_to(x - 13, y - h + R); ctx.arc(x + R, y - h + R, R + 13, math.pi, math.pi * 1.6); ctx.set_source_rgba(1, 1, 1, .5); ctx.set_line_width(9); ctx.stroke()
    ol(ctx, lambda: rrect(ctx, x + reach - 48, y - h + R + 48, 96, 42, 10), ROJO, 10); ol(ctx, lambda: rrect(ctx, x - 58, y - 34, 116, 40, 10), ROJO, 10)


def fregadero(ctx, x, y, w, h, front=False):
    """Frente del fregadero de acero (el pollo se dibuja antes)."""
    P = lambda: (poly(ctx, [(x, y), (x + w, y), (x + w - 46, y + h), (x + 46, y + h)]))
    ol(ctx, P, ACERO, 12, ACERO2, -26, -22); ol(ctx, lambda: rrect(ctx, x - 26, y - 22, w + 52, 46, 16), CRM, 11)
    ctx.set_source_rgba(1, 1, 1, .8); ctx.set_line_width(12); ctx.set_line_cap(1); ctx.move_to(x + 56, y + 56); ctx.line_to(x + 78, y + h - 60); ctx.stroke()


def corona(ctx, x, y, t, s=1.0):
    """Agua que rompe sobre el pollo."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    def P():
        ctx.new_path(); ctx.move_to(-130, 26)
        for i, (dx, hh) in enumerate(((-104, 60), (-66, 26), (-36, 84), (0, 34), (38, 88), (66, 26), (104, 62))): ctx.line_to(dx, -hh - 12 * math.sin(t * 13 + i * 2))
        ctx.line_to(130, 26); ctx.curve_to(70, 46, -70, 46, -130, 26); ctx.close_path()
    ol(ctx, P, hexc("#BFEAF5"), 9); ctx.restore()


def arco(p0, p1, up, f): return (lerp(p0[0], p1[0], f), lerp(p0[1], p1[1], f) - 4 * up * f * (1 - f))


def gotas(ctx, p0, targets, t, a=1.0, bad=True):
    if a <= .01: return
    for i, (x, y, up) in enumerate(targets):
        for k in range(3):
            f = (t * .8 + k / 3 + i * .17) % 1; X, Y = arco(p0, (x, y), up, f); X2, Y2 = arco(p0, (x, y), up, min(1, f + .04)); an = math.atan2(Y2 - Y, X2 - X + .001); r = 15 * min(1, f * 6) * a
            if r < 2: continue
            ctx.save(); ctx.translate(X, Y); ctx.rotate(an)
            ol(ctx, lambda: (ctx.new_path(), ctx.move_to(-r * 2.3, 0), ctx.curve_to(-r, -r * .5, -r * .6, -r, 0, -r), ctx.arc(0, 0, r, -math.pi / 2, math.pi / 2), ctx.curve_to(-r * .6, r, -r, r * .5, -r * 2.3, 0), ctx.close_path()), AGUA, 7)
            if bad: el(ctx, 0, 0, r * .55, r * .34); ctx.set_source_rgb(*VERDE); ctx.fill()
            ctx.restore()


def ensalada(ctx, x, y, s, t=0, c=TEAL2):
    """x,y = base del tazón."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    def hoja(cx, cy, r, an, c1, c2):
        ctx.save(); ctx.translate(cx, cy); ctx.rotate(an)
        def P():
            ctx.new_path()
            for k in range(61): th = k / 60 * PI2; q = r * (1 + .1 * math.sin(9 * th)); ctx.line_to(q * .72 * math.cos(th), q * math.sin(th))
            ctx.close_path()
        ol(ctx, P, c1, 9, c2, -8, -10); ctx.set_source_rgba(*CRM, .85); ctx.set_line_width(6); ctx.move_to(0, r * .8); ctx.line_to(0, -r * .6); ctx.move_to(0, 0); ctx.line_to(r * .34, -r * .32); ctx.move_to(0, r * .3); ctx.line_to(-r * .36, -r * .02); ctx.stroke(); ctx.restore()
    for q in ((-128, -190, 84, -.7, VERDE2, VERDE), (126, -192, 84, .7, VERDE2, VERDE), (-48, -238, 92, -.2, VERDE, hexc("#37762A")), (58, -236, 90, .28, VERDE2, VERDE)): hoja(*q)
    for cx, cy, r in ((-92, -186, 44), (84, -178, 46)):
        ol(ctx, lambda: (ctx.new_path(), ctx.arc(cx, cy, r, 0, PI2)), ROJO, 9); ctx.arc(cx, cy, r * .7, 0, PI2); ctx.set_source_rgb(*ROJO2); ctx.fill(); ctx.set_source_rgb(*MUS2)
        for k in range(5): an = k * PI2 / 5 - .4; el(ctx, cx + r * .42 * math.cos(an), cy + r * .42 * math.sin(an), 5, 5); ctx.fill()
    ol(ctx, lambda: (ctx.new_path(), ctx.arc(0, -180, 42, 0, PI2)), VERDE2, 9); ctx.arc(0, -180, 29, 0, PI2); ctx.set_source_rgb(*hexc("#E4F2B0")); ctx.fill()
    ol(ctx, lambda: (ctx.new_path(), ctx.move_to(-215, -160), ctx.line_to(215, -160), ctx.curve_to(208, -50, 130, 0, 70, 0), ctx.line_to(-70, 0), ctx.curve_to(-130, 0, -208, -50, -215, -160), ctx.close_path()), CRM, 12, MUS2, -8, -26)
    ctx.set_line_width(20); ctx.set_source_rgb(*c); ctx.new_path(); ctx.move_to(-193, -106); ctx.line_to(193, -106); ctx.stroke(); ctx.restore()


def mano(ctx, x, y, s, rot=0.0, col=None, flip=1, largo=190):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s * flip, s); col = col or hexc("#C98A5E")
    segs = [([(0, 10), (0, 40)], 112), ([(-40, 0), (-52, -98)], 30), ([(-14, -6), (-18, -124)], 31), ([(14, -6), (17, -120)], 31), ([(41, 0), (50, -88)], 28), ([(38, 48), (96, -6)], 34), ([(0, 60), (0, largo)], 78)]
    tubo(ctx, segs, col); ctx.set_source_rgba(*INK, .55); ctx.set_line_width(6); ctx.set_line_cap(1)
    for dx in (-27, 0, 27): ctx.move_to(dx, -34); ctx.line_to(dx, -8)
    ctx.stroke(); ctx.new_path(); ctx.arc(34, 40, 34, math.pi * .8, math.pi * 1.3); ctx.stroke()
    ol(ctx, lambda: rrect(ctx, -58, largo - 30, 116, 90, 16), ROJO, 11); ctx.restore()


def persona(ctx, x, y, s, k, bad):
    """Busto con delantal; bad 0..1 lo tiñe y le pone la marca."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); sk = [hexc(c) for c in ("#F2C39A", "#C98A5E", "#8E5A3A", "#E0A878", "#A96F48")][k % 5]; hr = [INK, hexc("#5B2E1C"), INK, hexc("#8A4B22"), INK][k % 5]
    ropa = tuple(lerp(p, q, bad) for p, q in zip(TEAL2, ROJO))
    if k % 2: ol(ctx, lambda: rrect(ctx, -58, -196, 116, 150, 52), hr, 9)
    ol(ctx, lambda: (ctx.new_path(), ctx.move_to(-88, 40), ctx.curve_to(-88, -46, -50, -58, 0, -58), ctx.curve_to(50, -58, 88, -46, 88, 40), ctx.close_path()), ropa, 10)
    ol(ctx, lambda: rrect(ctx, -40, -24, 80, 64, 10), CRM, 8); ol(ctx, lambda: rrect(ctx, -20, -86, 40, 44, 14), sk, 8)
    ol(ctx, lambda: (ctx.new_path(), ctx.arc(0, -128, 50, 0, PI2)), sk, 10)
    ol(ctx, lambda: (ctx.new_path(), ctx.arc(0, -134, 52, math.pi * 1.02, -.06), ctx.curve_to(30, -156, -20, -170, -52, -136), ctx.close_path()), hr, 7)
    ctx.set_source_rgb(*INK)
    for d in (-17, 17): el(ctx, d, -122, 5.5, 7); ctx.fill()
    ctx.set_line_width(6); ctx.set_line_cap(1); ctx.new_path()
    if bad > .5: ctx.arc(0, -90, 11, math.pi + .4, -.4)
    else: ctx.arc(0, -108, 14, .4, math.pi - .4)
    ctx.stroke(); ctx.restore()


def llamas(ctx, y, t, a=1.0):
    for r, (c, hh, n, wd) in enumerate(((ROJO, 250, 8, 100), (MUS, 185, 9, 72), (LIM, 115, 9, 46))):
        for i in range(n):
            x = (i + .5) * 1080 / n + 8 * math.sin(i * 3); h = a * hh * (.8 + .2 * math.sin(t * 7 + i * 2.1 + r)); k = 16 * math.sin(t * 5 + i * 1.7)
            ol(ctx, lambda: (ctx.new_path(), ctx.move_to(x - wd * .7, y + 40), ctx.curve_to(x - wd * 1.2, y - h * .35, x - wd * .1, y - h * .45, x + k, y - h), ctx.curve_to(x + wd * .25, y - h * .55, x + wd * 1.2, y - h * .3, x + wd * .7, y + 40), ctx.close_path()), c, 9)
    ol(ctx, lambda: ctx.rectangle(-20, y, W + 40, H), hexc("#5E2A2A"), 12)


def termo(ctx, tip, c, f, a, R=150):
    """Termómetro de aguja: la punta entra al centro de la carne."""
    if a <= .01: return
    ctx.set_line_cap(1)
    for lw, k in ((30, INK), (12, ACERO)): ctx.set_source_rgb(*k); ctx.set_line_width(lw); ctx.move_to(*c); ctx.line_to(*tip); ctx.stroke()
    ol(ctx, lambda: (ctx.new_path(), ctx.arc(c[0], c[1], R, 0, PI2)), ACERO2, 12); ol(ctx, lambda: (ctx.new_path(), ctx.arc(c[0], c[1], R - 24, 0, PI2)), CRM, 8)
    a0, a1 = math.pi * .8, math.pi * 2.2
    for u, v, k in ((0, .74, AGUA), (.74, 1, ROJO)): ctx.new_path(); ctx.arc(c[0], c[1], R - 48, lerp(a0, a1, u), lerp(a0, a1, v)); ctx.set_source_rgb(*k); ctx.set_line_width(22); ctx.set_line_cap(0); ctx.stroke()
    an = lerp(a0, a1, .1 + .64 * f); ctx.set_source_rgb(*INK); ctx.set_line_width(13); ctx.set_line_cap(1); ctx.move_to(*c); ctx.line_to(c[0] + (R - 50) * math.cos(an), c[1] + (R - 50) * math.sin(an)); ctx.stroke(); ctx.arc(c[0], c[1], 16, 0, PI2); ctx.fill()


def toalla(ctx, x, y, s, rot=0.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    P = lambda: (poly(ctx, [(-90, -90)] + [(-90 + i * 18, -90 - 9 * (i % 2)) for i in range(11)] + [(96, 84), (40, 96), (-20, 84), (-92, 94)]))
    ol(ctx, P, hexc("#FFFFFF"), 10, hexc("#CFE6EC"), -10, -12); ctx.set_source_rgb(*TEAL2)
    for i in range(3):
        for j in range(3): el(ctx, -52 + i * 50, -48 + j * 50, 7, 7); ctx.fill()
    ctx.restore()


def basurero(ctx, x, y, s, ab):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ol(ctx, lambda: poly(ctx, [(-90, -170), (90, -170), (72, 40), (-72, 40)]), TEAL2, 11, TEAL, -16, -8)
    ctx.set_source_rgb(*INK); ctx.set_line_width(8)
    for d in (-36, 0, 36): ctx.move_to(d, -130); ctx.line_to(d * .82, 8); ctx.stroke()
    ctx.translate(-104, -178); ctx.rotate(-.9 * ab); ol(ctx, lambda: rrect(ctx, 0, -20, 208, 34, 12), CRM, 10); ctx.restore()


def burbujas(ctx, x, y, t, n=9, r=70):
    for i in range(n):
        an = i * 2.4; d = r * (.5 + .5 * ((i * 37) % 10) / 10); X = x + d * 1.5 * math.cos(an); Y = y + d * math.sin(an) - ((t * 26 + i * 17) % 50); q = 13 + (i * 7) % 16
        ctx.arc(X, Y, q, 0, PI2); ctx.set_source_rgba(1, 1, 1, .88); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(5); ctx.stroke(); ctx.arc(X - q * .3, Y - q * .3, q * .22, 0, PI2); ctx.set_source_rgb(*AGUA); ctx.fill()


def panel(ctx, y, h, c, a, side):
    """Viñeta de afiche; devuelve el desplazamiento de entrada."""
    dx = (1 - a) * 1100 * side; ctx.save(); ctx.translate(dx, 0); ctx.rectangle(82, y + 14, 940, h); ctx.set_source_rgb(*INK); ctx.fill(); ol(ctx, lambda: rrect(ctx, 66, y, 940, h, 22), c, 11)


def botella(ctx, x, y, s, rot=0.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s)
    ol(ctx, lambda: (ctx.new_path(), ctx.move_to(-34, -250), ctx.line_to(34, -250), ctx.line_to(34, -170), ctx.curve_to(40, -120, 88, -110, 88, -50), ctx.line_to(88, 170), ctx.curve_to(88, 190, 70, 196, 60, 196), ctx.line_to(-60, 196), ctx.curve_to(-70, 196, -88, 190, -88, 170), ctx.line_to(-88, -50), ctx.curve_to(-88, -110, -40, -120, -34, -170), ctx.close_path()), hexc("#F1E2A6"), 11, hexc("#D9BC62"), -16, 0)
    ol(ctx, lambda: rrect(ctx, -88, -30, 176, 150, 4), CRM, 9); font(ctx, 46, "Anton"); e = ctx.text_extents("VINAGRE"); ctx.set_source_rgb(*ROJO); ctx.move_to(-e[4] / 2, 62); ctx.show_text("VINAGRE"); ol(ctx, lambda: rrect(ctx, -40, -282, 80, 44, 8), ROJO, 10); ctx.restore()


def limon(ctx, x, y, s, rot=0.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); ol(ctx, lambda: (ctx.new_path(), ctx.arc(0, 0, 130, 0, PI2)), LIM, 12); ctx.arc(0, 0, 108, 0, PI2); ctx.set_source_rgb(*CRM); ctx.fill()
    for k in range(8):
        a0 = k * PI2 / 8 + .07; a1 = a0 + PI2 / 8 - .14; m = (a0 + a1) / 2; ctx.new_path(); ctx.move_to(12 * math.cos(m), 12 * math.sin(m)); ctx.line_to(92 * math.cos(a0), 92 * math.sin(a0)); ctx.arc(0, 0, 97, a0, a1); ctx.close_path(); ctx.set_source_rgb(*hexc("#FFE76B")); ctx.fill_preserve(); ctx.set_source_rgb(*MUS); ctx.set_line_width(5); ctx.stroke()
    ctx.restore()


def cocina_lavado(ctx, T, y0=1330, on=1):
    """Fregadero grande con el pollo bajo el chorro."""
    grifo(ctx, 230, y0 - 6, 690, 300, on, T, y0 - 262); pollo(ctx, 510, y0 - 80, 1.0); corona(ctx, 530, y0 - 262, T, 1.0 * on + .001); fregadero(ctx, 150, y0, 780, 330)


def scene(ctx, sc, p, t, w, T):
    q = lambda word, d=.4, off=-.1: ease((t - w(word) - off) / d)
    q0 = lambda s, d=.4: ease((t - s) / d)
    if sc == "hook":
        rayos(ctx, MUS, MUS2, T, 530, 1060); meson(ctx, 1500, ROJO, ROJO2); cocina_lavado(ctx, T, 1390)
        b = q("repartiendo", .9, -.2)
        gotas(ctx, (530, 1100), ((70, 1050, 260), (1010, 990, 260), (150, 1290, 300), (970, 1320, 300)), T, 1, b > .3)
        for i, (x, y, s, r) in enumerate(((120, 1050, .9, -.3), (945, 930, 1.05, .25), (890, 1240, .8, -.15), (330, 1570, .85, .1), (740, 1600, .95, -.2))): f = max(0, min(1, b * 1.6 - i * .14)); X, Y = arco((530, 1100), (x, y), 120, f); germ(ctx, X, Y, s, T, min(1, f * 1.5), r)
        head(ctx, 305, 605, "NO LO", 175, CRM, q0(-.2, .3)); head(ctx, 765, 594, "LAVES", 175, ROJO2, q0(-.1, .3))
    elif sc == "germ":
        rayos(ctx, TEAL, TEAL2, T, 540, 1080); meson(ctx, 1440, MUS, MUS2); el(ctx, 540, 1430, 430, 60); ctx.set_source_rgb(*CRM); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(12); ctx.stroke(); pollo(ctx, 510, 1270, 1.18)
        g = q("salmonela", .6, -.4)
        if g > .01:
            X, Y, R = lerp(1250, 640, g), lerp(700, 960, g), 270; ctx.set_line_cap(1); ctx.set_line_width(84); ctx.set_source_rgb(*INK); ctx.move_to(X + 200, Y + 200); ctx.line_to(X + 350, Y + 350); ctx.stroke(); ctx.set_line_width(58); ctx.set_source_rgb(*ROJO); ctx.move_to(X + 200, Y + 200); ctx.line_to(X + 350, Y + 350); ctx.stroke()
            ctx.new_path(); ctx.arc(X, Y, R, 0, PI2); ctx.set_source_rgb(*hexc("#FFE1CC")); ctx.fill(); ctx.save(); ctx.arc(X, Y, R, 0, PI2); ctx.clip()
            for i, (dx, dy, s, r) in enumerate(((-110, -110, .85, -.4), (110, -40, 1.0, .3), (-80, 70, 1.05, .1), (110, 150, .8, -.5))): germ(ctx, X + dx + 12 * math.sin(T * 1.3 + i), Y + dy + 9 * math.cos(T * 1.7 + i), s, T + i, 1, r)
            ctx.restore(); ctx.new_path(); ctx.arc(X, Y, R, 0, PI2); ctx.set_source_rgb(*INK); ctx.set_line_width(48); ctx.stroke_preserve(); ctx.set_source_rgb(*CRM); ctx.set_line_width(26); ctx.stroke()
            ctx.set_source_rgba(1, 1, 1, .8); ctx.set_line_width(16); ctx.new_path(); ctx.arc(X, Y, R - 48, 3.5, 4.3); ctx.stroke()
        head(ctx, 540, 590, "SALMONELA", 150, LIM, q("salmonela", .35)); cinta(ctx, 330, 1590, "NO SE VE", 62, CRM, INK, q("ves", .35), -.03); cinta(ctx, 740, 1590, "HUELE NORMAL", 62, ROJO, CRM, q("huele", .35), .03)
    elif sc == "splash":
        rayos(ctx, MUS, MUS2, T, 330, 1000); Y = 1240; meson(ctx, Y, TEAL, CRM)
        grifo(ctx, 110, Y - 6, 560, 260, 1, T, Y - 190); pollo(ctx, 345, Y - 52, .72); corona(ctx, 370, Y - 184, T, .85); fregadero(ctx, 80, Y, 560, 270); ensalada(ctx, 868, Y, .82, T)
        f1, f2, f3 = q("fregadero"), q("mesón"), q("comida"); k = q("salpica", .4, -.3); gotas(ctx, (370, 1040), ((110, 1210, 180), (700, 1230, 330), (870, 1050, 300), (560, 1210, 210)), T, k)
        germ(ctx, 190, 1370, .72, T, f1, -.2); germ(ctx, 480, 1420, .6, T, f1, .3); germ(ctx, 690, 1222, .5, T, f2, .1); germ(ctx, 830, 1035, .58, T, f3, -.2); germ(ctx, 940, 1090, .5, T, f3, .3)
        head(ctx, 540, 580, "EL AGUA SALPICA", 130, CRM, k); cinta(ctx, 300, 1590, "FREGADERO", 50, CRM, INK, f1, -.03); cinta(ctx, 770, 1470, "MESÓN", 50, LIM, INK, f2, .03); cinta(ctx, 880, 1335, "COMIDA", 50, ROJO, CRM, f3, -.02)
    elif sc == "study":
        rayos(ctx, CRM, hexc("#FBE2AE"), T, 540, 1050); s = q("seis", .3)
        head(ctx, 540, 545, "ESTUDIO DEL USDA", 92, TEAL2, q("estudio", .35)); n = q0(w("diez") - .3, .5); r = q("inofensiva", .35) * (1 - q("diez", .3, -.5))
        if r > .01: germ(ctx, 540, 960, 2.1, T, r, -.1, 1); cinta(ctx, 540, 1230, "BACTERIA INOFENSIVA", 64, TEAL, CRM, r); cinta(ctx, 540, 1345, "PUESTA COMO RASTRO", 50, CRM, INK, r)
        else:
            u = 1 - q("diez", .3, -.5)
            if u > .3 and t < w("inofensiva"):
                v = q0(.5); ol(ctx, lambda: rrect(ctx, 270, 720 + (1 - v) * 1200, 540, 700, 30), MUS, 12); ol(ctx, lambda: rrect(ctx, 312, 780 + (1 - v) * 1200, 456, 600, 12), hexc("#FFFFFF"), 9); ol(ctx, lambda: rrect(ctx, 430, 690 + (1 - v) * 1200, 220, 80, 18), ACERO2, 10)
                for i in range(4):
                    yy = 860 + i * 130 + (1 - v) * 1200; ol(ctx, lambda: rrect(ctx, 346, yy, 58, 58, 8), CRM, 8); ctx.set_source_rgb(*ACERO2); rrect(ctx, 436, yy + 8, 290 - 50 * (i % 2), 18, 9); ctx.fill(); rrect(ctx, 436, yy + 38, 220, 18, 9); ctx.fill()
                    if t > .9 + i * .45: ctx.set_source_rgb(*ROJO); ctx.set_line_width(13); ctx.set_line_cap(1); ctx.move_to(356, yy + 28); ctx.line_to(372, yy + 46); ctx.line_to(408, yy - 4); ctx.stroke()
        if n > .01:
            for i in range(10):
                a = ease(n * 2.2 - i * .13); b = ease((t - w("seis") + .1 - i * .09) / .3) if i < 6 else 0
                if a > .01: x = 156 + (i % 5) * 192; y = 860 + (i // 5) * 290; persona(ctx, x, y + (1 - a) * 60, 1.0 * pop(a), i, b); germ(ctx, x + 56, y - 176, .42, T + i, b, .2)
        head(ctx, 540, 1390, "6 DE CADA 10", 170, ROJO2, s); cinta(ctx, 540, 1510, "BACTERIAS EN EL FREGADERO", 58, INK, CRM, q("fregadero", .35))
    elif sc == "salad":
        rayos(ctx, VERDE, hexc("#66AE45"), T, 540, 1080); b = q("cuatro", .4, .1)
        for i, (x, y) in enumerate(((290, 1040), (790, 1040), (290, 1380), (790, 1380))):
            a = ease((t + .1 - i * .1) / .35); ensalada(ctx, x, y + (1 - a) * 80, .9 * pop(a), T, (TEAL2, TEAL2, TEAL2, ROJO)[i] if b > .5 else TEAL2)
        for i, (dx, dy, s, r) in enumerate(((-90, -235, .62, -.3), (70, -245, .66, .25), (10, -140, .6, 0))): germ(ctx, 790 + dx, 1380 + dy, s, T + i, ease((t - w("cuatro") - .1 - i * .15) / .35), r)
        head(ctx, 540, 640, "1 DE CADA 4", 190, LIM, b); cinta(ctx, 540, 1530, "LA ENSALADA NO SE COCINA", 62, CRM, INK, q("nadie", .35))
    elif sc == "lemon":
        rayos(ctx, hexc("#E9C22E"), LIM, T, 540, 1150); meson(ctx, 1500, VERDE, VERDE2); sq = .5 + .5 * math.sin(T * 5); limon(ctx, 300, 800, 1.15, -.3 + .05 * sq); botella(ctx, 800, 800, .95, .0 + 2.35 * q("vinagre", .5, -.2) * -1)
        for i in range(5):
            ph = (T * 1.1 + i / 5) % 1; X, Y = 300 + 14 * (i % 3 - 1), 960 + ph * 230; ol(ctx, lambda: (ctx.new_path(), ctx.arc(X, Y, 13, 0, PI2)), LIM, 6)
            if q("vinagre") > .9: X = 606; Y = 1000 + ph * 200; ol(ctx, lambda: (ctx.new_path(), ctx.arc(X + 10 * (i % 2), Y, 12, 0, PI2)), hexc("#F1E2A6"), 6)
        for i, (x, y, s, r) in enumerate(((290, 1330, 1.35, -.1), (570, 1290, 1.2, .1), (820, 1360, 1.4, -.05))): germ(ctx, x, y + 12 * abs(math.sin(T * 5 + i)), s, T + i, 1, r)
        head(ctx, 540, 560, "¿LIMÓN? ¿VINAGRE?", 118, CRM, q0(.0)); head(ctx, 540, 1690, "NO LAS DESTRUYE", 140, ROJO2, q("destruye", .35, -.3))
    elif sc == "heat":
        rayos(ctx, ROJO, ROJO2, T, 540, 1150); k = q("calor", 1.6, -.3); llamas(ctx, 1530, T, k); f = q("setenta", 1.3, -.7)
        ol(ctx, lambda: poly(ctx, [(110, 1400), (970, 1400), (900, 1490), (180, 1490)]), ACERO2, 12, hexc("#7F9899"), 0, -20); pollo(ctx, 500, 1270, 1.15, k, T); termo(ctx, (505, 1250), (800, 860), f, q0(.1), 165)
        for i, (x, y, s) in enumerate(((180, 1130, .8), (330, 1010, .75), (880, 1190, .7))): d = ease((t - w("calor") - .15 - i * .22) / .3); germ(ctx, x, y, s, T, 1 - d, .2, -1); _poof(ctx, x, y, (t - w("calor") - .15 - i * .22) / .45)
        head(ctx, 320, 890, "74 °C", 200, LIM, q("setenta", .4, -.1), mx=520); cinta(ctx, 540, 555, "EL CALOR SÍ LAS MATA", 74, CRM, ROJO, q("calor", .35)); cinta(ctx, 540, 1625, "EN EL CENTRO DE LA CARNE", 58, INK, CRM, q("centro", .35))
    elif sc == "towel":
        rayos(ctx, TEAL, TEAL2, T, 540, 1050); a1, a2, a3 = q("toalla", .45, -.5), q("bótala", .45, -.35), q("lávate", .45, -.35)
        def num(y, n): ol(ctx, lambda: (ctx.new_path(), ctx.arc(112, y + 46, 42, 0, PI2)), LIM, 9); font(ctx, 56, "Anton"); e = ctx.text_extents(n); ctx.set_source_rgb(*INK); ctx.move_to(112 - e[4] / 2, y + 68); ctx.show_text(n)
        if a1 > .01:
            y = 480; panel(ctx, y, 350, MUS2, a1, -1); ctx.save(); rrect(ctx, 72, y + 6, 928, 338, 18); ctx.clip(); pollo(ctx, 330, y + 220, .62); m = 12 * math.sin(T * 5); toalla(ctx, 350, y + 120 + m, .78, .1); mano(ctx, 440, y + 90 + m, .8, -2.2 + .35, largo=420); ctx.restore(); num(y, "1"); cinta(ctx, 775, y + 130, "TOALLA DE", 58, CRM, INK, 1); cinta(ctx, 775, y + 232, "PAPEL HÚMEDA", 58, CRM, INK, 1); ctx.restore()
        if a2 > .01:
            y = 865; panel(ctx, y, 350, ROJO2, a2, 1); f = q("bótala", .7, .1); basurero(ctx, 330, y + 288, 1.0, 1 - ease((t - w("bótala") - .9) / .3)); toalla(ctx, lerp(560, 335, f), lerp(y + 100, y + 160, f) - 120 * math.sin(f * math.pi) * .6, .5 * (1 - .75 * ease(f * 2 - 1)), f * 3) if f < .99 else None; num(y, "2"); cinta(ctx, 770, y + 178, "A LA BASURA", 66, CRM, INK, 1); ctx.restore()
        if a3 > .01:
            y = 1250; panel(ctx, y, 350, hexc("#BFE6EE"), a3, -1); ctx.save(); rrect(ctx, 72, y + 6, 928, 338, 18); ctx.clip(); m = 16 * math.sin(T * 7); mano(ctx, 262 + m, y + 200, .95, .75, largo=330); mano(ctx, 410 - m, y + 200, .95, -.75, hexc("#D79A6E"), -1, largo=330); burbujas(ctx, 336, y + 180, T, 13, 84); ctx.restore(); num(y, "3")
            z = q("veinte", 1.1, -.2); ctx.new_path(); ctx.arc(775, y + 128, 88, 0, PI2); ctx.set_source_rgb(*CRM); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(12); ctx.stroke()
            if z > .01: ctx.new_path(); ctx.arc(775, y + 128, 68, -math.pi / 2, -math.pi / 2 + PI2 * z); ctx.set_source_rgb(*ROJO); ctx.set_line_width(20); ctx.stroke()
            font(ctx, 74, "Anton"); tx = str(int(round(20 * z))); e = ctx.text_extents(tx); ctx.set_source_rgb(*INK); ctx.move_to(775 - e[4] / 2, y + 158); ctx.show_text(tx); cinta(ctx, 775, y + 280, "SEGUNDOS CON JABÓN", 42, CRM, INK, 1); ctx.restore()
    elif sc == "hands":
        rayos(ctx, hexc("#3B5560"), hexc("#46636F"), T, 540, 1080); meson(ctx, 1440, MUS, MUS2); ensalada(ctx, 640, 1440, 1.45, T); f = q("contaminó", .9, -.9); X, Y = lerp(150, 420, f), lerp(900, 985, f); mano(ctx, X, Y, 1.55, 1.95 + .06 * math.sin(T * 2), largo=460)
        g = q("ensalada", .4, -.2)
        for i, (dx, dy, s, r) in enumerate(((-10, 40, .55, .4), (100, -45, .5, -.2), (120, 60, .48, .2))): germ(ctx, X + dx, Y + dy, s, T + i, q("contaminó", .4, -1.0), r)
        for i, (x, y, s, r) in enumerate(((640, 1050, .75, -.2), (840, 1090, .7, .3), (720, 1210, .66, 0))): germ(ctx, x, y, s, T + i, ease(g * 1.6 - i * .25), r)
        head(ctx, 540, 565, "NO LAVARLO", 130, CRM, q0(.1)); head(ctx, 540, 710, "NO BASTA", 150, LIM, q("basta", .35, -.2)); cinta(ctx, 540, 1590, "SOSPECHA: MANOS MAL LAVADAS", 60, ROJO, CRM, q("sospechan", .35))
    elif sc == "order":
        rayos(ctx, MUS, MUS2, T, 540, 1080); a, b = q("primero", .45, -.2), q("pollo", .45, -.3)
        for x, yt, c, n, al in ((300, 1240, VERDE, "1", a), (780, 1340, ROJO, "2", b)):
            y = yt + (1 - al) * 700; ol(ctx, lambda: ctx.rectangle(x - 210, y, 420, 900), c, 12, tuple(v * .8 for v in c), -30, 0); ol(ctx, lambda: rrect(ctx, x - 232, y - 24, 464, 54, 12), CRM, 11); head(ctx, x, y + 235, n, 200, CRM, 1, 0)
        if a > .01: ensalada(ctx, 300, 1216 + (1 - a) * 700, 1.0, T)
        if b > .01: pollo(ctx, 760, 1212 + (1 - b) * 700, .66)
        head(ctx, 540, 590, "EL TRUCO: EL ORDEN", 118, ROJO2, q0(.1)); cinta(ctx, 300, 800, "LA ENSALADA", 58, CRM, INK, a, -.03); cinta(ctx, 780, 960, "EL POLLO, AL FINAL", 50, CRM, INK, q("final", .35), .03)
    elif sc == "cta":
        rayos(ctx, ROJO, ROJO2, T, 540, 1150); meson(ctx, 1500, TEAL, CRM); el(ctx, 540, 1490, 400, 52); ctx.set_source_rgb(*CRM); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(12); ctx.stroke(); pollo(ctx, 510, 1340 - 10 * abs(math.sin(T * 5)), 1.1, 0)
        def globo(x, y, tx, c, fg, a, d):
            if a <= .01: return
            ctx.save(); ctx.translate(x, y); s = pop(a); ctx.scale(s, s); ctx.rotate(.04 * math.sin(T * 3 + x)); ol(ctx, lambda: (ctx.new_path(), ctx.arc(0, 0, 122, .9 if d > 0 else 2.6, (.5 if d > 0 else 2.2) + PI2), ctx.line_to(d * 128, 160), ctx.close_path()), c, 12); font(ctx, 130, "Anton"); e = ctx.text_extents(tx); ctx.set_source_rgb(*fg); ctx.move_to(-e[4] / 2, 56); ctx.show_text(tx); ctx.restore()
        globo(250, 930, "SÍ", LIM, INK, q0(.5), 1); globo(830, 930, "NO", CRM, ROJO, q0(.8), -1); head(ctx, 540, 555, "¿EN TU CASA", 130, CRM, q0(.0)); head(ctx, 540, 710, "LO LAVAN?", 150, LIM, q0(.15)); cinta(ctx, 540, 1610, "MÁNDASELO A QUIEN SIEMPRE LO HACE", 54, CRM, INK, q("mándale", .35))


def _poof(ctx, x, y, f):
    if not 0 < f < 1: return
    for k in range(9): an = k * PI2 / 9; r0, r1 = 40 + 50 * f, 60 + 90 * f; ctx.set_source_rgba(*LIM, 1 - f * f); ctx.set_line_width(14); ctx.set_line_cap(1); ctx.move_to(x + r0 * math.cos(an), y + r0 * math.sin(an)); ctx.line_to(x + r1 * math.cos(an), y + r1 * math.sin(an)); ctx.stroke()


# ---------- papel impreso: grano, motas y un registro de color apenas corrido
_r = np.random.default_rng(12); _g = cv2.GaussianBlur(_r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .9); _m = cv2.resize(_r.normal(0, 1, (H // 40, W // 40)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
TEX = np.clip(7 + _g * 9 + _m * 3, 0, 28).astype(np.uint8); _s = (cv2.GaussianBlur(_r.random((H, W)).astype(np.float32), (0, 0), 1.3) > .655).astype(np.uint8) * 34; TEX4 = cv2.merge([TEX, TEX, TEX, np.zeros_like(TEX)]); MOT = cv2.merge([_s, _s, _s, np.zeros_like(_s)])
def POST(fr, tt):
    o = fr.copy(); o[2:, 3:, 2] = fr[:-2, :-3, 2]; return cv2.add(cv2.subtract(o, TEX4), MOT)


N.POST = POST; N.scene = scene
if __name__ == "__main__": N.main()
