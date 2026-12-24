#!/usr/bin/env python3
"""¿Cómo paga una tarjeta sin batería? Mundo isométrico pop, un color por escena."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, cairocffi as cairo
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/tarjeta.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "coil", "off", "field", "wake", "code", "dist", "myth", "lost", "bip", "cta"]; N.MUSIC_SEED = 77; N.MOOD = "urbano"
N.ENERGY = dict(hook=2, coil=1, off=0, field=2, wake=3, code=2, dist=1, myth=1, lost=1, bip=3, cta=2); N.HITS = [("wake", "despierta")]
CORAL, TEAL, SLATE, VIOL, AMAR, AZUL, ROSA, INDI, NARA = map(hexc, ("#FF6B5E", "#10B3A3", "#7E93B0", "#6B4EF0", "#FFC23D", "#2286E6", "#FF7CA6", "#3A3F96", "#FF8B3E"))
INKC, PAP, COB, COB2 = map(hexc, ("#1B1D3A", "#FFF8EA", "#E08A3C", "#FFC27A")); BGS = dict(hook=CORAL, coil=TEAL, off=SLATE, field=VIOL, wake=AMAR, code=AZUL, dist=ROSA, myth=INDI, lost=NARA, bip=VIOL, cta=CORAL)
C30, S30 = math.cos(math.pi / 6), .5
def mix(a, b, f): f = max(0, min(1, f)); return tuple(x + (y - x) * f for x, y in zip(a, b))
def sh(c, k): return tuple(max(0, min(1, v * k)) for v in c)


class Iso:
    """Proyección isométrica: x hacia abajo-derecha, y hacia abajo-izquierda, z hacia arriba."""
    def __init__(s, ctx, cx, cy, k=1.0): s.c, s.cx, s.cy, s.k = ctx, cx, cy, k
    def p(s, x, y, z=0): return s.cx + (x - y) * C30 * s.k, s.cy + ((x + y) * S30 - z) * s.k
    def poly(s, pts, col, a=1.0):
        poly(s.c, [s.p(*q) for q in pts]); s.c.set_source_rgba(*col, a); s.c.fill()
    def rr(s, x, y, w, d, r, z, n=8):
        out = []
        for (cx, cy, a0) in ((x + w - r, y + d - r, 0), (x + r, y + d - r, 90), (x + r, y + r, 180), (x + w - r, y + r, 270)):
            for i in range(n + 1): a = math.radians(a0 + 90 * i / n); out.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        return out
    def plate(s, x, y, w, d, z, h, col, r=22, a=1.0, side=None):
        """Placa redondeada con canto."""
        side = side or sh(col, .68); n = int(max(2, h * s.k / 1.5))
        for i in range(n): s.poly(s.rr(x, y, w, d, r, z + h * i / n), side, a)
        s.poly(s.rr(x, y, w, d, r, z + h), col, a)
    def box(s, x, y, w, d, z, h, col, a=1.0):
        s.poly([(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)], sh(col, .78), a); s.poly([(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)], sh(col, .58), a); s.poly([(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)], col, a)
    def line(s, pts, col, w, a=1.0, close=False):
        s.c.new_path(); [(s.c.move_to if i == 0 else s.c.line_to)(*s.p(*q)) for i, q in enumerate(pts)]
        if close: s.c.close_path()
        s.c.set_line_join(1); s.c.set_line_cap(1); s.c.set_source_rgba(*col, a); s.c.set_line_width(w * s.k); s.c.stroke()
    def ring(s, x, y, z, r, col, w, a):
        s.line([(x + r * math.cos(i / 48 * PI2), y + r * math.sin(i / 48 * PI2), z) for i in range(49)], col, w, a)
    def dot(s, x, y, z, r, col, a=1.0): X, Y = s.p(x, y, z); s.c.new_path(); s.c.arc(X, Y, r * s.k, 0, PI2); s.c.set_source_rgba(*col, a); s.c.fill()
    def shadow(s, x, y, w, d, z=0, a=.22, r=24): s.poly(s.rr(x, y, w, d, r, z), INKC, a)


CW, CD = 430, 270          # tarjeta (proporción 85.6 x 54)
def coil_pts(x, y, z, turns=4):
    pts = []
    for t in range(turns):
        m = 18 + t * 13; q = [(x + m, y + m), (x + CW - m, y + m), (x + CW - m, y + CD - m), (x + m + 13, y + CD - m), (x + m + 13, y + m + 13)] if t < turns - 1 else [(x + m, y + m), (x + CW - m, y + m), (x + CW - m, y + CD - m), (x + 118, y + CD - m), (x + 118, y + 160)]
        pts += q
    return [(a, b, z) for a, b in pts]
def along(pts, f):
    L = [math.dist(a, b) for a, b in zip(pts, pts[1:])]; d = (f % 1) * sum(L)
    for (a, b), l in zip(zip(pts, pts[1:]), L):
        if d <= l: k = d / max(l, 1e-6); return tuple(u + (v - u) * k for u, v in zip(a, b))
        d -= l
    return pts[-1]


def chip(I, x, y, z, on=0.0, t=0, s=1.0):
    if on > .02:
        for k in range(3): I.poly(I.rr(x - 14 - k * 13, y - 14 - k * 13, 84 * s + 28 + k * 26, 66 * s + 28 + k * 26, 18 + k * 8, z), AMAR, on * (.32 - k * .09) * (.8 + .2 * math.sin(t * 9)))
    I.plate(x, y, 84 * s, 66 * s, z, 5, mix(hexc("#C9A24A"), hexc("#FFE46B"), on), 11)
    for q in ([(x + 28 * s, y, z + 5), (x + 28 * s, y + 66 * s, z + 5)], [(x + 56 * s, y, z + 5), (x + 56 * s, y + 66 * s, z + 5)], [(x, y + 33 * s, z + 5), (x + 84 * s, y + 33 * s, z + 5)]): I.line(q, hexc("#8A6A22"), 2.6)


def card(I, x, y, z, on=0.0, t=0, col=None, coil=0.0, a=1.0):
    col = col or hexc("#2D2F78"); I.plate(x, y, CW, CD, z, 9, col, 26, a, side=sh(col, .6))
    I.poly([q for q in I.rr(x + 215, y, CW - 215, CD, 26, z + 9)], mix(col, CORAL, .55), .55 * a)
    I.ring(x + 340, y + 78, z + 9, 34, PAP, 5, .75 * a); I.ring(x + 340, y + 78, z + 9, 18, PAP, 5, .75 * a)
    for i in range(4): I.poly(I.rr(x + 34 + i * 92, y + 196, 70, 17, 6, z + 9), PAP, .85 * a)
    I.poly(I.rr(x + 34, y + 230, 150, 11, 5, z + 9), PAP, .5 * a)
    if coil > .02:
        P = coil_pts(x, y, z + 10); I.line(P, COB2, 5, coil * a)
        for i in range(9): q = along(P, t * .28 + i / 9); I.dot(*q, 11, hexc("#FFF6B0"), coil); I.dot(*q, 21, AMAR, coil * .35)
    chip(I, x + 42, y + 100, z + 9, on, t)


def terminal(I, x, y, z, t, on=0.0, ok=0.0, col=None):
    col = col or hexc("#F4F1FF"); I.box(x, y, 300, 430, z, 74, col)
    I.plate(x + 24, y + 24, 252, 150, z + 74, 4, INKC, 14); g = mix(hexc("#3BD6C6"), hexc("#46E07C"), ok); I.poly(I.rr(x + 38, y + 38, 224, 122, 9, z + 78), mix(sh(g, .45), g, .35 + .65 * max(on, ok)))
    if ok > .3: I.line([(x + 110, y + 104, z + 79), (x + 140, y + 130, z + 79), (x + 200, y + 68, z + 79)], WHITE, 15, ok)
    else:
        for k in range(3): I.poly(I.rr(x + 62, y + 58 + k * 30, 150 - 40 * (k % 2), 13, 5, z + 79), WHITE, .35 + .5 * on)
    for r in range(4):
        for c in range(3): I.plate(x + 38 + c * 80, y + 200 + r * 54, 62, 38, z + 74, 8, (CORAL, AMAR, hexc("#46E07C"))[c] if r == 3 else hexc("#C8C6E6"), 9)


def field(I, x, y, z, t, a=1.0, R=330, n=5, col=PAP, up=250):
    for i in range(n):
        ph = (t * .42 + i / n) % 1; I.ring(x, y, z + ph * up, 90 + (R - 90) * math.sin(ph * math.pi * .62), col, 9, a * min(1, ph * 6) * (1 - ph))


def persona(I, x, y, col, t=0, h=150):
    I.shadow(x - 38, y - 38, 76, 76, 0, .25, 36); X, Y = I.p(x, y, 0); k = I.k; c = I.c
    for m, cc in ((1, sh(col, .75)), (.6, col)):
        c.new_path(); c.arc(X - (1 - m) * 14 * k, Y - h * .62 * k, 34 * k * m, math.pi, 0); c.line_to(X + 34 * k * m - (1 - m) * 14 * k, Y - 6 * k); c.curve_to(X + 20 * k * m, Y + 12 * k, X - 34 * k * m, Y + 12 * k, X - 34 * k * m - (1 - m) * 14 * k, Y - 6 * k); c.close_path(); c.set_source_rgb(*cc); c.fill()
    c.new_path(); c.arc(X, Y - h * k, 27 * k, 0, PI2); c.set_source_rgb(*hexc("#F3C6A0")); c.fill(); c.new_path(); c.arc(X, Y - h * k, 27 * k, math.pi, 0); c.close_path(); c.set_source_rgb(*sh(col, .45)); c.fill()


def scene(ctx, sc, p, t, w, T):
    q = lambda word, d=.4, off=-.1: ease((t - w(word) - off) / d)
    q0 = lambda s, d=.4: ease((t - s) / d)
    bg = BGS[sc]; ctx.set_source_rgb(*bg); ctx.paint(); bob = 12 * math.sin(T * 1.7)
    ctx.new_path(); ctx.arc(540, 1080, 470, 0, PI2); ctx.set_source_rgba(*mix(bg, WHITE, .22), 1); ctx.fill()
    if sc == "hook":
        I = Iso(ctx, 470, 1010, 1.3 - .08 * ease(p)); I.shadow(-215, -135, CW, CD, -190, .2); card(I, -215, -135, bob, 0, T)
        k = q("batería"); ctx.save(); ctx.translate(800, 720); ctx.scale(.7 + .3 * k, .7 + .3 * k)
        shadowed(ctx, lambda: rrect(ctx, -95, -55, 180, 110, 20), PAP, 1, 8); ctx.set_source_rgb(*PAP); rrect(ctx, 85, -24, 22, 48, 8); ctx.fill(); ctx.set_source_rgb(*bg); rrect(ctx, -80, -40, 150, 80, 12); ctx.fill()
        ctx.new_path(); ctx.set_source_rgba(*INKC, k); ctx.set_line_width(24); ctx.set_line_cap(1); ctx.move_to(-105, 85); ctx.line_to(-105 + 225 * k, 85 - 170 * k); ctx.stroke(); ctx.restore()
        big(ctx, 540, 1450, "SIN BATERÍA", 118, WHITE, ease((t + .3) / .3)); big(ctx, 540, 1580, "¿Y CÓMO PAGA?", 92, YEL, q("dónde"))
    elif sc == "coil":
        o = q("abrirla,", .9, -.3); I = Iso(ctx, 470, 1090, 1.26); c = hexc("#2D2F78"); I.shadow(-215, -135, CW, CD, -200, .2)
        I.plate(-215, -135, CW, CD, -150 * o, 9, sh(c, 1.25), 26); hi = q("cobre")
        I.plate(-215, -135, CW, CD, 10, 5, PAP, 26, o); P = coil_pts(-215, -135, 16); I.line(P, COB, 7 + 3 * hi, o)
        if hi > .1:
            for i in range(5): I.dot(*along(P, T * .13 + i / 5), 10, hexc("#FFF0C0"), hi)
        chip(I, -173, -35, 16, .75 * q("chip"), T); card(I, -215, -135, 230 * o, 0, T, a=1 - .12 * o)
        label(ctx, 800, 1360, "ANTENA|de cobre", 44, a=hi); label(ctx, 235, 1360, "CHIP", 50, CORAL, a=q("chip"))
    elif sc == "off":
        k = ease((t + .1) / 1.0); I = Iso(ctx, 500, 1130, 1.25); I.shadow(-250, -170, 520, 370, -20, .25); br = hexc("#8A5230"); I.box(-240, -160, 500, 300, 0, 26, sh(br, .85)); card(I, -205, -140, 34 + 200 * (1 - k), 0, T)
        I.box(-240, -40, 500, 200, 40, 26, br); I.line([(-222, -24, 67), (242, -24, 67), (242, 144, 67), (-222, 144, 67)], sh(br, 1.5), 4, close=True)
        for i in range(3): ph = (t * .45 + i / 3) % 1; big(ctx, 690 + 70 * ph + i * 14, 830 - 200 * ph, "z", 60 + 44 * ph, WHITE, min(1, ph * 4) * (1 - ph) * q("apagada."), INKC)
        big(ctx, 540, 1510, "APAGADA", 130, WHITE, q("apagada."))
    elif sc == "field":
        I = Iso(ctx, 540, 1060, 1.1); I.shadow(-130, -190, 330, 450, -10, .25); terminal(I, -150, -215, 0, T, .5 + .5 * math.sin(T * 3)); f = q("alrededor", .5); field(I, 0, -110, 90, T, f, 370, 6, YEL, 300)
        label(ctx, 540, 1500, "LA MAQUINITA", 50, a=q("maquinita") * (1 - q("campo", .3))); label(ctx, 540, 1500, "CAMPO MAGNÉTICO", 58, CORAL, a=q("campo")); label(ctx, 540, 1600, "(no se ve, aquí lo pintamos)", 32, a=q("invisible.", .4, .1))
    elif sc == "wake":
        ind = q("inducción,", .5, -.2)
        if ind < .5:
            a = q("acercas", .9, -.5); I = Iso(ctx, 540, 1130, 1.02); e = q("electricidad"); d = q("despierta.", .3); I.shadow(-130, -190, 330, 450, -10, .22); terminal(I, -150, -215, 0, T, 1); field(I, 0, -110, 90, T, .9, 340, 5, WHITE, 260)
            card(I, -190 + 260 * (1 - a), -255 - 260 * (1 - a), 250 + 6 * math.sin(T * 2), d, T, coil=e); label(ctx, 540, 1560, "ELECTRICIDAD EN EL COBRE", 48, a=e * (1 - q("chip", .25))); big(ctx, 540, 1580, "¡DESPIERTA!", 128, WHITE, d)
        else:
            I = Iso(ctx, 540, 1090, 1.2); I.shadow(-190, -190, 420, 420, -20, .22, 200); I.plate(-180, -180, 360, 360, 0, 34, PAP, 178); field(I, 0, 0, 40, T, .9, 250, 4, CORAL, 170); I.plate(-115, -215, 230, 430, 190, 20, INKC, 34); I.poly(I.rr(-98, -196, 196, 392, 22, 210), hexc("#46E07C"), .95)
            I.line([(18, -70, 212), (-34, 16, 212), (12, 16, 212), (-18, 84, 212)], WHITE, 18); big(ctx, 540, 590, "INDUCCIÓN", 128, WHITE, ind); label(ctx, 540, 1560, "COMO UN CARGADOR INALÁMBRICO", 44, a=q("cargador"))
    elif sc == "code":
        I = Iso(ctx, 540, 1190, .92); I.shadow(-130, -190, 330, 450, -10, .22); us = q("copia,", .4); terminal(I, -150, -215, 0, T, 1, ok=q("vez.", .3) * (1 - us)); card(I, -190, -255, 260, 1, T, coil=.8)
        for i in range(8):
            ph = (t * .8 + i / 8) % 1; dn = i % 2; I.dot(-60 + (i % 4) * 34, -120, 90 + (ph if dn else 1 - ph) * 160, 10, WHITE if dn else YEL, (1 - q("código", .3)) * math.sin(ph * math.pi))
        k = q("código"); num = "7F3A 91C2" if t > w("código") + .9 else " ".join("".join("0123456789ABCDEF"[int(abs(math.sin(int(T * 14) * 7.1 + j * 3.3 + g)) * 15.99)] for j in range(4)) for g in (0, 9))
        if k > .01:
            ctx.save(); ctx.translate(540, 600); ctx.scale(.8 + .2 * k, .8 + .2 * k); shadowed(ctx, lambda: rrect(ctx, -330, -105, 660, 210, 30), PAP, k, 14); font(ctx, 34); e = ctx.text_extents("CÓDIGO DE SEGURIDAD"); ctx.set_source_rgba(*AZUL, k); ctx.move_to(-e[4] / 2, -48); ctx.show_text("CÓDIGO DE SEGURIDAD")
            font(ctx, 96); e = ctx.text_extents("7F3A 91C2"); ctx.set_source_rgba(*INKC, k * (1 - .75 * us)); ctx.move_to(-e[4] / 2, 62); ctx.show_text(num); ctx.new_path()
            if us > .01:
                ctx.rotate(-.12); ctx.set_source_rgba(*CORAL, us); ctx.set_line_width(12); rrect(ctx, -190, -62, 380, 124, 18); ctx.stroke(); font(ctx, 76); e = ctx.text_extents("USADO"); ctx.move_to(-e[4] / 2, 28); ctx.show_text("USADO"); ctx.new_path()
            ctx.restore()
        label(ctx, 540, 1650, "SIRVE UNA SOLA VEZ", 58, CORAL, a=q("sola"))
    elif sc == "dist":
        f = q("alejas,", 1.0, -.2); g = 1 - f; I = Iso(ctx, 540, 1200, .95); I.shadow(-130, -190, 330, 450, -10, .22); terminal(I, -150, -215, 0, T, .4 + .6 * g); field(I, 0, -110, 90, T, .9, 330, 5, WHITE, 230); z = 230 + 330 * f; card(I, -190, -255, z, g, T, coil=.9 * g)
        a = q("centímetros.") * (1 - f); X = 930
        if a > .01:
            y0, y1 = I.p(0, -110, 80)[1], I.p(0, -110, z)[1]; ctx.new_path(); ctx.set_source_rgba(*INKC, a); ctx.set_line_width(12); ctx.move_to(X, y0); ctx.line_to(X, y1); [(ctx.move_to(X - 28, y), ctx.line_to(X + 28, y)) for y in (y0, y1)]; ctx.stroke()
        label(ctx, 540, 1650, "POCOS CENTÍMETROS", 54, a=a); big(ctx, 540, 1670, "SE APAGA", 110, WHITE, q("apagar.", .35))
    elif sc == "myth":
        I = Iso(ctx, 540, 1060, 1.12); I.box(-300, -300, 600, 600, -26, 26, hexc("#5C63C9"))
        for i in range(5): I.poly([(-300 + i * 120 + 20, -40, 1), (-300 + i * 120 + 90, -40, 1), (-300 + i * 120 + 90, -20, 1), (-300 + i * 120 + 20, -20, 1)], WHITE, .8)
        bz = q("reino", .4); a = 1 - bz
        for i, (x, y, c) in enumerate([(-190, -200, TEAL), (60, -210, ROSA), (210, -130, AMAR), (-210, 110, CORAL), (40, 80, hexc("#46E07C")), (190, 200, NARA)]): persona(I, x + 10 * math.sin(T * 1.2 + i), y, c)
        h = q("aparato", .4) * a
        if h > .01: X, Y = I.p(105, 95, 70); ctx.save(); ctx.translate(X, Y); ctx.scale(h, h); terminal(Iso(ctx, 0, 0, .26), -150, -215, 0, T, 1); ctx.restore(); field(I, 100, 90, 60, T, h, 130, 4, CORAL, 90)
        big(ctx, 540, 560, "¿TE PUEDEN COBRAR", 74, WHITE, q0(.1) * a); big(ctx, 540, 650, "EN LA CALLE?", 94, YEL, q0(.25) * a); label(ctx, 540, 1560, "EN TEORÍA, SÍ", 58, CORAL, a=q("teoría,") * a)
        label(ctx, 540, 560, "REINO UNIDO, 2026", 48, a=bz); n = q("ningún", .35)
        if n > .01: ctx.save(); ctx.translate(540, 1010); ctx.scale(1.25 - .25 * n, 1.25 - .25 * n); shadowed(ctx, lambda: rrect(ctx, -330, -215, 660, 430, 40), PAP, n, 16); font(ctx, 270); e = ctx.text_extents("0"); ctx.set_source_rgba(*CORAL, n); ctx.move_to(-e[4] / 2, 62); ctx.show_text("0"); font(ctx, 52); e = ctx.text_extents("CASOS REGISTRADOS"); ctx.set_source_rgba(*INKC, n); ctx.move_to(-e[4] / 2, 158); ctx.show_text("CASOS REGISTRADOS"); ctx.restore()
        label(ctx, 540, 1560, "Fuente: UK Finance, vía Which? (feb. 2026)", 32, a=n)
    elif sc == "lost":
        I = Iso(ctx, 540, 1080, 1.15); I.box(-300, -280, 600, 560, -26, 26, hexc("#F7B267")); b = q("bloquéala", .4); I.shadow(-200, -120, CW, CD, 0, .22); card(I, -215, -135, 6, 0, T, col=mix(hexc("#2D2F78"), hexc("#8C8FA8"), b))
        if b < .9: big(ctx, 800, 800 + bob, "?", 210, WHITE, q("perderla.") * (1 - b))
        if b > .01:
            X, Y = I.p(0, 0, 90); ctx.save(); ctx.translate(X, Y); ctx.scale(b, b); ctx.set_source_rgb(*INKC); ctx.set_line_width(34); ctx.new_path(); ctx.arc(0, -60, 72, math.pi, 0); ctx.stroke(); shadowed(ctx, lambda: rrect(ctx, -118, -62, 236, 190, 28), YEL, 1, 12); ctx.set_source_rgb(*INKC); ctx.new_path(); ctx.arc(0, 20, 26, 0, PI2); ctx.fill(); ctx.rectangle(-11, 26, 22, 58); ctx.fill(); ctx.restore()
        label(ctx, 540, 560, "CUIDADO CON PERDERLA", 54, a=q("cuidar")); big(ctx, 540, 1570, "BLOQUÉALA", 124, WHITE, b)
    elif sc == "bip":
        b = q("bip,", .25); I = Iso(ctx, 540, 1130, 1.02); I.shadow(-130, -190, 330, 450, -10, .25); terminal(I, -150, -215, 0, T, 1, ok=b); field(I, 0, -110, 90, T, .9, 340, 5, YEL, 250); fl = q("encenderse", .3); card(I, -190, -255, 240 + 6 * math.sin(T * 2), max(.2, fl), T, coil=.3 + .7 * fl)
        big(ctx, 540, 640, "¡BIP!", 200, YEL, b); label(ctx, 540, 1600, "ENCENDIDA POR UN INSTANTE", 48, CORAL, a=q("instante."))
    elif sc == "cta":
        I = Iso(ctx, 330, 960, .82); I.shadow(-215, -135, CW, CD, -150, .2); card(I, -215, -135, bob, .8, T, coil=.6); J = Iso(ctx, 740, 1230, .95); J.shadow(-150, -100, 300, 200, -10, .2)
        for i in range(5): J.plate(-150, -90, 300, 180, i * 20, 14, hexc("#58C98B") if i % 2 == 0 else hexc("#7BDCA6"), 10)
        J.ring(0, 0, 95, 48, PAP, 9, .95)
        for i in range(4): J.plate(120, 110, 80, 80, i * 20, 16, AMAR, 40)
        big(ctx, 540, 590, "¿TARJETA", 128, WHITE, q0(.05)); big(ctx, 540, 730, "O EFECTIVO?", 116, YEL, q0(.25)); label(ctx, 540, 1580, "Cuéntame en los comentarios", 42, a=q0(.5))


# trama de puntos: más densa hacia abajo
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, v = (xx + yy) / 1.4142, (xx - yy) / 1.4142; d_ = np.hypot((u % 26) - 13, (v % 26) - 13); r_ = np.clip((yy / H - .45) * 12, 0, 6.2)
DOT = (np.clip(r_ - d_ + .5, 0, 1) * 17).astype(np.uint8); DOT = cv2.merge([DOT, DOT, DOT, np.zeros_like(DOT)])
N.POST = lambda fr, tt: cv2.subtract(fr, DOT)
N.scene = scene
if __name__ == "__main__": N.main()
