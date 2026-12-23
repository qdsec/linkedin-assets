#!/usr/bin/env python3
"""Nochebuena: siluetas y ventanas encendidas en la noche andina."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, cairocffi as cairo
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/nochebuena.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "day", "dusk", "misa", "street", "home", "ecu", "starts", "call", "cta"]; N.MUSIC_SEED = 41; N.MOOD = "villancico"; N.HITS = [("starts", "nochebuena")]
N.ENERGY = dict(hook=2, day=1, dusk=1, misa=2, street=3, home=2, ecu=3, starts=3, call=0, cta=3)
INK, DEEP, DUSK, PLUM = map(hexc, ("#0B1030", "#141B4D", "#2B2F77", "#5B3B8C")); GOLD, AMB, ROSE, CRM = map(hexc, ("#FFD15C", "#FF9E3D", "#F2647A", "#FFF1D0"))
H1, H2, H3 = map(hexc, ("#1C2158", "#12163F", "#090C28"))


def mix(a, b, f): return tuple(lerp(x, y, max(0, min(1, f))) for x, y in zip(a, b))


def glow(ctx, x, y, r, col=GOLD, a=.5):
    if a <= .01: return
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(.4, *col, a * .32); g.add_color_stop_rgba(1, *col, 0); ctx.set_source(g); ctx.rectangle(x - r, y - r, 2 * r, 2 * r); ctx.fill(); ctx.restore()


RS = np.random.default_rng(8); STARS = [(RS.random() * W, RS.random() * 1050, RS.random() * 2.6 + 1.2, RS.random() * 6) for _ in range(150)]
def sky(ctx, n, t):
    """n=0 atardecer, n=1 noche."""
    g = cairo.LinearGradient(0, 0, 0, 1350)
    for o, a, b in ((0, DUSK, INK), (.45, PLUM, DEEP), (.75, ROSE, DUSK), (1, AMB, PLUM)): g.add_color_stop_rgb(o, *mix(a, b, n))
    ctx.set_source(g); ctx.paint()
    for x, y, r, p in STARS: ctx.arc(x, y, r, 0, PI2); ctx.set_source_rgba(1, .97, .88, n * (.45 + .45 * math.sin(t * 1.6 + p))); ctx.fill()


def hills(ctx, base=1180):
    for dy, c, pts in ((0, H1, (0, -190, -60, -330, -120, -240, -40)), (110, H2, (-60, 10, -110, -30, -140, -10, -90))):
        n = len(pts) - 1; ctx.set_source_rgb(*c); smooth(ctx, [(i * 1100 / n - 10, base + dy + p) for i, p in enumerate(pts)]); ctx.fill()


def win(ctx, x, y, w, h, on, arch=False):
    ctx.new_path()
    if arch: ctx.move_to(x, y + h); ctx.line_to(x, y + w / 2); ctx.arc(x + w / 2, y + w / 2, w / 2, math.pi, 0); ctx.line_to(x + w, y + h); ctx.close_path()
    else: ctx.rectangle(x, y, w, h)
    ctx.set_source_rgb(*mix(hexc("#1E2459"), GOLD, on)); ctx.fill(); glow(ctx, x + w / 2, y + h / 2, w * 2.3, AMB, .5 * on)
    ctx.set_source_rgb(*H3); ctx.set_line_width(4); ctx.move_to(x + w / 2, y); ctx.line_to(x + w / 2, y + h); ctx.move_to(x, y + h * .5); ctx.line_to(x + w, y + h * .5); ctx.stroke()


def casa(ctx, x, y, w, h, on, seed=0, c=H3):
    ctx.set_source_rgb(*c); ctx.rectangle(x, y - h, w, h + 5); ctx.fill(); poly(ctx, [(x - 16, y - h), (x + w * .12, y - h - 46), (x + w * .88, y - h - 46), (x + w + 16, y - h)]); ctx.fill()
    n = max(1, int(w // 78)); g = w / n
    for r in range(max(1, int(h // 100))):
        for k in range(n): win(ctx, x + g * k + g / 2 - 19, y - h + 26 + r * 96, 38, 52, max(0, min(1, on * 4 - ((k * 7 + r * 5 + seed * 3) % 11) / 3.7)))


def church(ctx, x, y, s, on, t=0, ring=0, rooster=False):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.set_source_rgb(*H3)
    ctx.rectangle(-170, -260, 340, 265); ctx.fill(); poly(ctx, [(-180, -258), (0, -360), (180, -258)]); ctx.fill()
    for d in (-1, 1):
        ctx.set_source_rgb(*H3); ctx.rectangle(d * 215 - 62, -430, 124, 435); ctx.fill(); ctx.new_path(); ctx.arc(d * 215, -430, 62, math.pi, 0); ctx.fill(); ctx.rectangle(d * 215 - 5, -560, 10, 90); ctx.rectangle(d * 215 - 22, -540, 44, 9); ctx.fill()
        ctx.new_path(); X, Y = d * 215, -350; ctx.move_to(X - 34, Y + 60); ctx.line_to(X - 34, Y - 16); ctx.arc(X, Y - 16, 34, math.pi, 0); ctx.line_to(X + 34, Y + 60); ctx.close_path(); ctx.set_source_rgb(*mix(DUSK, AMB, on)); ctx.fill(); glow(ctx, X, Y, 150, AMB, .5 * on)
        ctx.save(); ctx.translate(X, Y - 34); ctx.rotate(.42 * ring * math.sin(t * 6 + d)); ctx.set_source_rgb(*H3); ctx.new_path(); ctx.move_to(-28, 62); ctx.curve_to(-18, 46, -18, 8, 0, 6); ctx.curve_to(18, 8, 18, 46, 28, 62); ctx.close_path(); ctx.fill(); ctx.arc(0, 66, 7, 0, PI2); ctx.fill(); ctx.restore()
        win(ctx, X - 22, -200, 44, 84, on, True)
    win(ctx, -40, -120, 80, 124, on, True); ctx.arc(0, -210, 36, 0, PI2); ctx.set_source_rgb(*mix(DUSK, GOLD, on)); ctx.fill(); glow(ctx, 0, -210, 130, AMB, .6 * on)
    ctx.set_source_rgb(*H3); ctx.set_line_width(5)
    for k in range(4): a = k * math.pi / 4; ctx.move_to(36 * math.cos(a), -210 + 36 * math.sin(a)); ctx.line_to(-36 * math.cos(a), -210 - 36 * math.sin(a))
    ctx.stroke(); ctx.restore()


def gallo(ctx, x, y, s, a, t):
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.set_source_rgba(*GOLD, a); ctx.new_path(); ctx.move_to(-70, -92); ctx.curve_to(-118, -96, -112, -10, -58, 6); ctx.curve_to(-30, 26, 30, 26, 46, -8); ctx.curve_to(58, -44, 50, -70, 66, -98); ctx.line_to(90, -90); ctx.line_to(72, -112); ctx.curve_to(66, -132, 36, -132, 30, -106); ctx.curve_to(24, -60, -20, -38, -40, -52); ctx.curve_to(-60, -62, -44, -84, -70, -92); ctx.close_path(); ctx.fill()
    ctx.set_source_rgba(*ROSE, a)
    for dx in (36, 50, 64): ctx.new_path(); ctx.arc(dx, -130, 10, 0, PI2); ctx.fill()
    ctx.arc(74, -84, 8, 0, PI2); ctx.fill(); ctx.set_source_rgba(*INK, a); ctx.arc(56, -110, 5, 0, PI2); ctx.fill()
    ctx.set_source_rgba(*GOLD, a); ctx.set_line_width(7); ctx.move_to(-6, 16); ctx.line_to(-6, 44); ctx.move_to(14, 14); ctx.line_to(14, 44); ctx.stroke(); ctx.restore(); glow(ctx, x, y - 50 * s, 210 * s, GOLD, .25 * a)


def persona(ctx, x, y, s, c=H3, hat=0, lamp=0, arm=0.0, skirt=False):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.set_source_rgb(*c); ctx.new_path(); ctx.arc(0, -186, 27, 0, PI2); ctx.fill()
    poly(ctx, [(-34, -150), (34, -150), (54 if skirt else 30, 0), (-54 if skirt else -30, 0)]); ctx.set_line_join(1); ctx.set_line_width(14); ctx.fill_preserve(); ctx.stroke()
    if hat: ctx.rectangle(-42, -208, 84, 9); ctx.rectangle(-24, -240, 48, 36); ctx.fill()
    ctx.set_line_width(17); ctx.set_line_cap(1); ex, ey = 34 + 58 * math.cos(arm), -134 - 58 * math.sin(arm); ctx.move_to(30, -134); ctx.line_to(ex, ey); ctx.stroke()
    if lamp: ctx.set_source_rgb(*GOLD); rrect(ctx, ex - 13, ey + 6, 26, 36, 8); ctx.fill()
    ctx.restore()
    if lamp: glow(ctx, x + ex * s, y + (ey + 24) * s, 130 * s, AMB, .75)


def pueblo(ctx, on, t, y=1420):
    hills(ctx); church(ctx, 560, y - 40, .8, on, t)
    for i, (x, w, h, yy) in enumerate(((-30, 190, 190, 0), (170, 150, 250, 10), (820, 170, 230, 0), (985, 160, 170, 10), (60, 210, 130, 110), (300, 180, 190, 130), (560, 230, 140, 120), (815, 200, 180, 125))): casa(ctx, x, y + yy, w, h, on, i, H3 if yy < 50 else hexc("#060818"))
    ctx.set_source_rgb(*hexc("#04051a")); ctx.rectangle(0, y + 115, W, 900); ctx.fill()


def garland(ctx, y, t, a=1.0, sag=70, n=15):
    ctx.set_line_width(4); ctx.set_source_rgba(*H3, a); ctx.new_path()
    pts = [(i * W / n, y + sag * math.sin(math.pi * ((i * 2 / n) % 1))) for i in range(n + 1)]
    for i, p in enumerate(pts): (ctx.move_to if i == 0 else ctx.line_to)(*p)
    ctx.stroke()
    for i, (x, yy) in enumerate(pts):
        c = (GOLD, ROSE, hexc("#5AD1C8"), AMB)[i % 4]; b = a * (.6 + .4 * math.sin(t * 3 + i * 1.7)); ctx.arc(x, yy + 13, 12, 0, PI2); ctx.set_source_rgba(*c, a); ctx.fill(); glow(ctx, x, yy + 13, 70, c, .6 * b)


def hoja(ctx, x, y, n, a, hi=False, s=1.0):
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.scale(s * (.75 + .25 * a), s * (.75 + .25 * a)); shadowed(ctx, lambda: rrect(ctx, -130, -150, 260, 300, 26), GOLD if hi else CRM, a, 12); ctx.set_source_rgba(*ROSE, a); rrect(ctx, -130, -150, 260, 74, 26); ctx.fill(); ctx.rectangle(-130, -104, 260, 28); ctx.fill()
    font(ctx, 38); e = ctx.text_extents("DIC"); ctx.set_source_rgba(1, 1, 1, a); ctx.move_to(-e[4] / 2, -98); ctx.show_text("DIC"); font(ctx, 150); e = ctx.text_extents(n); ctx.set_source_rgba(*INK, a); ctx.move_to(-e[4] / 2, 96); ctx.show_text(n); ctx.restore()


def ring(ctx, x, y, R, start, a, t, prog):
    """Reloj de 24 h: arriba medianoche, abajo mediodía."""
    if a <= .01: return
    for k in range(96):
        h = k / 4; an = -math.pi / 2 + k / 96 * PI2; day = max(0, math.sin((h - 6) / 12 * math.pi)); c = mix(DEEP, AMB, day ** .6); ctx.new_path(); ctx.arc(x, y, R, an, an + PI2 / 96 + .012); ctx.set_source_rgba(*c, a); ctx.set_line_width(74); ctx.stroke()
    s = -math.pi / 2 + start / 24 * PI2; ctx.set_line_cap(1); ctx.new_path(); ctx.arc(x, y, R + 62, s, s + PI2 * max(.001, min(.985, prog))); ctx.set_source_rgba(*GOLD, a); ctx.set_line_width(18); ctx.stroke()
    px, py = x + (R + 62) * math.cos(s), y + (R + 62) * math.sin(s); ctx.arc(px, py, 26, 0, PI2); ctx.set_source_rgba(*ROSE, a); ctx.fill(); glow(ctx, px, py, 120, ROSE, .6 * a)
    ctx.arc(x, y + R, 26, 0, PI2); ctx.set_source_rgba(*GOLD, a); ctx.fill(); ctx.arc(x, y - R, 24, 0, PI2); ctx.set_source_rgba(*CRM, a); ctx.fill(); ctx.arc(x + 11, y - R - 7, 20, 0, PI2); ctx.set_source_rgba(*DEEP, a); ctx.fill()


def mesa(ctx, y, a=1.0, t=0, food=True, gap=False):
    """Mesa familiar iluminada; gap = silla vacía."""
    glow(ctx, 540, y - 250, 760, AMB, .55 * a)
    ppl = ((150, .95, 0, 0), (320, 1.12, 1, 0), (760, 1.12, 0, 1), (930, .9, 0, 0))
    for i, (x, s, hat, sk) in enumerate(ppl): persona(ctx, x, y + 40, s * 1.25, (H3, H2, H2, H3)[i], hat, skirt=bool(sk), arm=-.4 + .12 * math.sin(t * 2 + i))
    if gap:
        ctx.set_source_rgba(*GOLD, .95); ctx.set_line_width(14); ctx.set_line_cap(1); rrect(ctx, 470, y - 260, 140, 170, 22); ctx.stroke(); [(ctx.move_to(478, y - k), ctx.line_to(602, y - k)) for k in (210, 160)]; ctx.stroke(); glow(ctx, 540, y - 180, 260, GOLD, .4)
    else: persona(ctx, 540, y + 40, 1.0 * 1.25, H3, 0, skirt=True)
    ctx.set_source_rgb(*hexc("#7A2340")); rrect(ctx, 40, y - 20, 1000, 60, 22); ctx.fill(); ctx.set_source_rgb(*hexc("#5A1730")); ctx.rectangle(70, y + 30, 940, 200); ctx.fill(); ctx.set_source_rgb(*GOLD); ctx.rectangle(70, y + 210, 940, 12); ctx.fill()
    for x in (250, 830):
        ctx.set_source_rgb(*CRM); ctx.rectangle(x - 10, y - 110, 20, 92); ctx.fill(); f = 5 * math.sin(t * 9 + x); ctx.new_path(); ctx.move_to(x - 12, y - 116); ctx.curve_to(x - 14, y - 138, x + f, y - 146, x + f, y - 166); ctx.curve_to(x + 10, y - 142, x + 14, y - 134, x + 12, y - 116); ctx.close_path(); ctx.set_source_rgb(*GOLD); ctx.fill(); glow(ctx, x, y - 135, 200, AMB, .7)
    if food: pavo(ctx, 540, y - 28, 1.0)


def plato(ctx, x, y, w):
    ctx.save(); ctx.translate(x, y); ctx.scale(1, .2); ctx.arc(0, 0, w, 0, PI2); ctx.restore(); ctx.set_source_rgb(*CRM); ctx.fill()


def pavo(ctx, x, y, s):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); plato(ctx, 0, 4, 150); ctx.set_source_rgb(*hexc("#B85A22")); ctx.new_path(); ctx.move_to(-104, 0); ctx.curve_to(-120, -90, -30, -128, 26, -112); ctx.curve_to(96, -100, 116, -40, 100, 0); ctx.close_path(); ctx.fill()
    ctx.set_source_rgb(*hexc("#D97B32")); ctx.new_path(); ctx.move_to(10, -10); ctx.curve_to(10, -80, 90, -90, 110, -42); ctx.line_to(150, -66); ctx.line_to(158, -48); ctx.line_to(118, -20); ctx.curve_to(90, 6, 30, 8, 10, -10); ctx.close_path(); ctx.fill()
    ctx.set_source_rgb(*CRM); ctx.arc(158, -64, 11, 0, PI2); ctx.arc(164, -50, 11, 0, PI2); ctx.fill(); ctx.set_source_rgba(1, .9, .7, .5); ctx.set_line_width(9); ctx.set_line_cap(1); ctx.new_path(); ctx.arc(-20, -30, 60, -2.7, -1.6); ctx.stroke(); ctx.restore()


def pristinos(ctx, x, y, s):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); plato(ctx, 0, 6, 140)
    for dx, dy in ((-62, -30), (62, -30), (0, -66)):
        ctx.new_path()
        for k in range(49): a = k / 48 * PI2; r = 52 + 12 * math.cos(8 * a); (ctx.move_to if k == 0 else ctx.line_to)(dx + r * math.cos(a), dy + r * .72 * math.sin(a))
        ctx.new_sub_path(); ctx.arc_negative(dx, dy, 17, 0, -PI2); ctx.set_source_rgb(*hexc("#E09A3E")); ctx.fill_preserve(); ctx.set_source_rgb(*hexc("#A8611F")); ctx.set_line_width(5); ctx.stroke()
    ctx.restore()


def bunuelos(ctx, x, y, s):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); plato(ctx, 0, 6, 140)
    for dx, dy, r in ((-74, -34, 42), (0, -36, 46), (76, -34, 42), (-36, -92, 40), (38, -92, 40)): ctx.arc(dx, dy, r, 0, PI2); ctx.set_source_rgb(*hexc("#D98A35")); ctx.fill(); ctx.arc(dx - 11, dy - 14, r * .35, 0, PI2); ctx.set_source_rgba(1, .9, .6, .7); ctx.fill()
    ctx.restore()


def arbol(ctx, x, y, s, t):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    for i, (w, yy) in enumerate(((190, 0), (150, -120), (105, -230))): poly(ctx, [(-w, yy), (0, yy - 190), (w, yy)]); ctx.set_source_rgb(*hexc(("#1F6B52", "#267E60", "#2F936F")[i])); ctx.fill()
    ctx.set_source_rgb(*hexc("#5A3420")); ctx.rectangle(-22, 0, 44, 54); ctx.fill(); ctx.restore()
    for i, (dx, dy) in enumerate(((-110, -24), (-20, -40), (84, -20), (-66, -140), (40, -150), (-30, -250), (30, -262))): c = (GOLD, ROSE, CRM)[i % 3]; ctx.arc(x + dx * s, y + dy * s, 13 * s, 0, PI2); ctx.set_source_rgb(*c); ctx.fill(); glow(ctx, x + dx * s, y + dy * s, 70 * s, c, .5 + .3 * math.sin(t * 3 + i))
    estrella(ctx, x, y - 430 * s, 38 * s, 1)


def estrella(ctx, x, y, r, a, n=8):
    ctx.new_path()
    for k in range(n * 2): an = k * math.pi / n - math.pi / 2; q = r if k % 4 == 0 else (r * .62 if k % 2 == 0 else r * .28); (ctx.move_to if k == 0 else ctx.line_to)(x + q * math.cos(an), y + q * math.sin(an))
    ctx.close_path(); ctx.set_source_rgba(*GOLD, a); ctx.fill(); glow(ctx, x, y, r * 4.5, GOLD, .7 * a)


def scene(ctx, sc, p, t, w, T):
    q = lambda word, d=.45, off=-.1: ease((t - w(word) - off) / d)
    q0 = lambda s, d=.45: ease((t - s) / d)
    if sc == "hook":
        n = ease((t - .8) / max(2, w("sol") - .4)); sky(ctx, n * .95, T); sy = lerp(830, 1330, n); ctx.arc(540, sy, 120, 0, PI2); ctx.set_source_rgb(*mix(GOLD, AMB, n)); ctx.fill(); glow(ctx, 540, sy, 560, AMB, .7 * (1 - .6 * n)); pueblo(ctx, ease((n - .45) / .55), T)
        hoja(ctx, 320, 620, "24", ease((t + .3) / .3), q("veinticuatro", .3) > .5); hoja(ctx, 760, 620, "25", ease((t + .3) / .3)); big(ctx, 540, 890, "¿POR QUÉ LA NOCHE", 74, WHITE, q0(-.2, .3)); big(ctx, 540, 980, "DEL 24?", 104, GOLD, q0(-.2, .3))
    elif sc == "day":
        sky(ctx, 1, T); hills(ctx, 1500); j = q("tradición", .8); ring(ctx, 540, 960, 270, lerp(24, 18, j), 1, T, ease((t - .4) / 2) if j < .01 else ease((t - w("tradición") - .8) / 2.2) if j > .99 else 0.001)
        big(ctx, 540, 985, "24 H", 90, CRM, 1); label(ctx, 540, 550, "HOY: EMPIEZA A MEDIANOCHE", 46, a=q("medianoche.", .35) * (1 - q("tradición", .3))); label(ctx, 540, 550, "EMPIEZA AL ATARDECER", 46, ROSE, a=q("cae", .35, -.3)); label(ctx, 540, 1430, "TRADICIÓN JUDÍA", 46, a=q("judía,", .35))
        label(ctx, 540, 770, "medianoche", 32, H2, a=q0(.4)); label(ctx, 540, 1140, "mediodía", 32, H2, a=q0(.5))
    elif sc == "dusk":
        n = ease(p * 1.05); sky(ctx, n, T); pueblo(ctx, ease((n - .4) / .5), T); d = q("anochecer", .8)
        x0, x1, y = 90, 990, 700; ctx.set_line_cap(0)
        for k in range(90): f = k / 90; hr = f * 48; day = max(0, math.sin(((hr % 24) - 6) / 12 * math.pi)); ctx.set_source_rgb(*mix(DEEP, AMB, day ** .6)); ctx.rectangle(x0 + f * 900, y - 45, 11, 90); ctx.fill()
        ctx.set_source_rgba(*GOLD, d); ctx.set_line_width(16); rrect(ctx, x0 + 900 * 18 / 48, y - 58, 900 * 24 / 48 * max(.02, d), 116, 16); ctx.stroke()
        if d > .05: glow(ctx, x0 + 900 * 18 / 48, y, 240, GOLD, .7 * d)
        big(ctx, x0 + 200, y + 130, "24", 80, CRM); big(ctx, x0 + 680, y + 130, "25", 80, GOLD); label(ctx, 540, 530, "LA FIESTA YA EMPIEZA", 50, ROSE, a=q("celebración", .35))
    elif sc == "misa":
        sky(ctx, 1, T); ctx.arc(860, 600, 80, 0, PI2); ctx.set_source_rgb(*CRM); ctx.fill(); glow(ctx, 860, 600, 300, CRM, .35); hills(ctx, 1150); church(ctx, 520, 1440, 1.35, 1, T, q0(.2)); ctx.set_source_rgb(*hexc("#04051a")); ctx.rectangle(0, 1436, W, 600); ctx.fill()
        for i in range(6): x = (i * 190 + t * 34) % 1300 - 100; persona(ctx, x, 1560 + (i % 2) * 40, .9, hexc("#1C2158"), i % 2, lamp=i % 3 == 0, skirt=i % 3 == 1, arm=.1)
        label(ctx, 540, 560, "VIGILIA", 54, a=q("vigilia.", .3) * (1 - q("misa", .3))); gallo(ctx, 540, 640, 1.35, q("gallo,", .4), T); label(ctx, 540, 790, "MISA DE GALLO", 54, ROSE, a=q("gallo,", .35))
    elif sc == "street":
        sky(ctx, .92, T); hills(ctx, 1100)
        for i, x in enumerate((-20, 200, 430, 660, 880)): casa(ctx, x, 1400, 205, (330, 410, 300, 390, 340)[i], .75, i)
        ctx.set_source_rgb(*hexc("#04051a")); ctx.rectangle(0, 1396, W, 600); ctx.fill(); garland(ctx, 880, T); k = q("calle,", .5, -.5)
        for i in range(8): b = abs(math.sin(T * 5 + i * 1.3)) * 46 * k; x = 80 + i * 135 + 14 * math.sin(T * 3 + i); persona(ctx, x, 1590 - b + (i % 2) * 60, 1.12, mix(hexc("#2B2F77"), PLUM, (i % 3) / 2), i % 2, lamp=i % 3 == 1, arm=.6 + .7 * math.sin(T * 6 + i), skirt=i % 3 == 2)
        label(ctx, 540, 560, "¿SIEMPRE EN FAMILIA?", 52, a=q0(.1) * (1 - q("siglos,", .3))); label(ctx, 540, 560, "HACE SIGLOS", 50, a=q("siglos,", .35)); label(ctx, 540, 660, "FIESTA DE CALLE", 58, ROSE, a=q("calle,", .35))
    elif sc == "home":
        sky(ctx, 1, T); k = ease((t - .1) / 1.1); z = lerp(.82, 1, k); ctx.save(); ctx.translate(540, 1150); ctx.scale(z, z); ctx.translate(-540, -1150)
        ctx.set_source_rgb(*H3); poly(ctx, [(20, 860), (540, 600), (1060, 860)]); ctx.fill(); ctx.rectangle(70, 850, 940, 760); ctx.fill(); ctx.set_source_rgb(*hexc("#6B2F3F")); ctx.rectangle(110, 890, 860, 680); ctx.fill(); glow(ctx, 540, 1200, 620, AMB, .6); ctx.set_source_rgb(*hexc("#3A1828")); ctx.rectangle(110, 1500, 860, 70); ctx.fill()
        arbol(ctx, 300, 1450, 1.0, T); g = q("regalos", .4)
        for x, c, s in ((440, ROSE, 1), (530, hexc("#5AD1C8"), .8)):
            if g > .01: ctx.set_source_rgba(*c, g); ctx.rectangle(x - 40 * s, 1500 - 74 * s * g, 80 * s, 74 * s * g); ctx.fill(); ctx.set_source_rgba(*GOLD, g); ctx.rectangle(x - 6, 1500 - 74 * s * g, 12, 74 * s * g); ctx.fill()
        for i, (x, s, sk) in enumerate(((640, 1.3, 0), (760, 1.22, 1), (880, .72, 0), (590, .66, 1))):
            a = 1 if i < 2 else q("niños,", .4); ctx.save(); ctx.translate(0, (1 - a) * 60); persona(ctx, x, 1505, s * a + .001, (H3, H2, hexc("#1C2158"), hexc("#1C2158"))[i], 0, arm=.3 + .2 * math.sin(T * 2 + i), skirt=bool(sk)); ctx.restore()
        ctx.restore(); label(ctx, 540, 560, "SIGLO XIX", 64, a=q("siglo", .35)); label(ctx, 540, 1690, "DE LA CALLE A LA CASA", 50, ROSE, a=q("casa,", .35))
    elif sc == "ecu":
        sky(ctx, 1, T); hills(ctx, 1500); garland(ctx, 480, T); f = q("pavo,", .5, -.3)
        for i, (x, wd, nm) in enumerate(((200, "novena,", "NOVENA"), (540, "misa", "MISA"), (880, "cena", "CENA"))):
            on = q(wd, .5); y = 640; ctx.new_path(); ctx.move_to(x - 140, y + 400); ctx.line_to(x - 140, y + 140); ctx.arc(x, y + 140, 140, math.pi, 0); ctx.line_to(x + 140, y + 400); ctx.close_path(); ctx.set_source_rgb(*mix(DEEP, AMB, on * .9)); ctx.fill_preserve(); ctx.set_source_rgb(*H3); ctx.set_line_width(16); ctx.stroke(); glow(ctx, x, y + 220, 300, AMB, .5 * on)
            if i == 0:
                ctx.set_source_rgb(*hexc("#B3243F")); ctx.rectangle(x - 20, y + 210, 40, 150); ctx.fill(); ctx.new_path(); ctx.move_to(x - 18, y + 204); ctx.curve_to(x - 26, y + 160, x, y + 150, x + 3 * math.sin(T * 9), y + 110); ctx.curve_to(x + 10, y + 150, x + 26, y + 164, x + 18, y + 204); ctx.close_path(); ctx.set_source_rgb(*mix(DUSK, CRM, on)); ctx.fill()
            elif i == 1: church(ctx, x, y + 385, .42, on, T, on)
            else: pavo(ctx, x - 14, y + 330, .72)
            label(ctx, x, y + 470, nm, 40, a=on)
        for x, wd, fn, nm in ((200, "pavo,", pavo, "PAVO"), (540, "pristiños", pristinos, "PRISTIÑOS"), (880, "buñuelos", bunuelos, "BUÑUELOS")):
            a = q(wd, .4)
            if a > .01: glow(ctx, x, 1390, 260, AMB, .45 * a); fn(ctx, x, 1440 + (1 - a) * 90, a * (1 if fn is not pavo else .92)); label(ctx, x, 1530, nm, 38, ROSE, a=a)
    elif sc == "starts":
        sky(ctx, 1, T); k = ease(p); pueblo(ctx, 1, T); estrella(ctx, 540, 830, lerp(60, 120, q("comienza.", .6, -.4)), 1); big(ctx, 540, 560, "NOCHEBUENA", 118, GOLD, q("nochebuena", .35)); label(ctx, 540, 1090, "AQUÍ COMIENZA LA NAVIDAD", 50, ROSE, a=q("navidad", .4))
    elif sc in ("call", "cta"):
        g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *hexc("#2A1038")); g.add_color_stop_rgb(1, *hexc("#5C2138")); ctx.set_source(g); ctx.paint(); garland(ctx, 520, T); mesa(ctx, 1400, 1, T, sc == "cta", sc == "call")
        if sc == "call":
            a = q("llámalo.", .4, -.3); sh = 8 * math.sin(T * 40) * a
            if a > .01:
                ctx.save(); ctx.translate(540 + sh, 1050); ctx.scale(a, a); rrect(ctx, -62, -118, 124, 232, 24); ctx.set_source_rgb(*INK); ctx.fill(); rrect(ctx, -50, -104, 100, 204, 14); ctx.set_source_rgb(*hexc("#37D67A")); ctx.fill(); ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(17); ctx.set_line_cap(1); ctx.new_path(); ctx.arc(18, -18, 44, 1.75, 3.0); ctx.stroke(); ctx.arc(-26, -10, 13, 0, PI2); ctx.arc(10, 27, 13, 0, PI2); ctx.fill(); ctx.restore(); glow(ctx, 540, 1050, 330, hexc("#37D67A"), .45 * a)
            label(ctx, 540, 740, "¿FALTA ALGUIEN?", 58, a=q("falta", .35)); label(ctx, 540, 850, "LLÁMALO", 64, ROSE, a=q("llámalo.", .35))
        else: big(ctx, 540, 720, "¿QUÉ NO PUEDE", 92, WHITE, q0(.1)); big(ctx, 540, 830, "FALTAR EN TU CENA?", 84, GOLD, q0(.3))


GR = np.clip(np.random.default_rng(2).normal(6, 4, (H, W)), 0, 16).astype(np.uint8); GR = cv2.merge([GR, GR, GR, np.zeros_like(GR)])
N.POST = lambda fr, tt: cv2.add(cv2.subtract(fr, GR), np.roll(GR, 511, 1) // 3)
N.scene = scene
if __name__ == "__main__": N.main()
