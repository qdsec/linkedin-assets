#!/usr/bin/env python3
"""¿Qué hay dentro de tu teléfono? Despiece 3D de estudio: perspectiva real, luz, sombras y piezas que se separan.
Mapa del globo: Natural Earth 110m (dominio público), en estilos/tierra-110m.json."""
import sys, math, os, json
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, cairocffi as cairo
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/telefono.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "open", "mems", "tilt", "comb", "grid", "touch", "motor", "sat", "close", "cta"]
N.MUSIC_SEED = 90; N.MOOD = "tecno"; N.HITS = [("open", "máquina"), ("comb", "abajo")]
N.ENERGY = dict(hook=2, open=3, mems=1, tilt=1, comb=2, grid=2, touch=1, motor=3, sat=2, close=2, cta=3)
INK, ORG, TEAL, SIL, SIL2, BAT, PCB, CHIP, LILA, PAPEL, SKYB, SKIN = map(hexc, ("#1A2036", "#FF5B2E", "#12A594", "#D5DBE6", "#AEB8C9", "#FFC53D", "#0F6B57", "#232A44", "#7C6CF2", "#FFFFFF", "#3E9BFF", "#E3A57C"))
BGS = dict(hook=("#FBF3E6", "#F1D9BD"), open=("#EFF4F8", "#CBD9E6"), mems=("#F3F0FC", "#CFC8EE"), tilt=("#F3F0FC", "#CFC8EE"), comb=("#FFF3EC", "#F6CDB8"), grid=("#EAF7F4", "#B9E0D8"), touch=("#EAF7F4", "#B9E0D8"), motor=("#FFF6DE", "#F6D991"), sat=("#26345F", "#0D1430"), close=("#EFF4F8", "#CBD9E6"), cta=("#FBF3E6", "#F1D9BD"))
LIGHT = np.array([-.42, .72, .56]); LIGHT = LIGHT / np.linalg.norm(LIGHT); HALF = LIGHT + np.array([0, 0, 1]); HALF = HALF / np.linalg.norm(HALF)
rad = math.radians
def mix(a, b, f): f = max(0, min(1, f)); return tuple(x + (y - x) * f for x, y in zip(a, b))
def Rx(d): c, s = math.cos(rad(d)), math.sin(rad(d)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(d): c, s = math.cos(rad(d)), math.sin(rad(d)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(d): c, s = math.cos(rad(d)), math.sin(rad(d)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class V:
    """Vista 3D: x derecha, y arriba, z hacia la cámara. Las piezas convexas se dibujan solo por sus caras visibles."""
    D = 2600.
    def __init__(s, ctx, R=np.eye(3), t=(0, 0, 0), k=1.0, c=(540, 1050)): s.x, s.R, s.t, s.k, s.c = ctx, R, np.array(t, float), k, c
    def sub(s, R=np.eye(3), t=(0, 0, 0), k=1.0): return V(s.x, s.R @ R, s.w(t), s.k * k, s.c)
    def w(s, p): return (np.asarray(p, float) @ s.R.T) * s.k + s.t
    def p(s, p):
        q = s.w(p); f = s.D / (s.D - q[..., 2]); return np.stack([s.c[0] + q[..., 0] * f, s.c[1] - q[..., 1] * f], -1)
    def z(s, p): return float(s.w(p)[2])
    def shade(s, col, n, gl=.22):
        n = s.R @ n; d = max(0, float(n @ LIGHT)); h = max(0, float(n @ HALF)) ** 24
        k = .60 + .48 * d; return tuple(min(1, c * k + gl * h) for c in col)
    def path(s, P, close=True):
        s.x.new_path()
        for q in s.p(np.asarray(P, float)): s.x.line_to(*q)
        if close: s.x.close_path()
    def face(s, P, n, col, a=1.0, gl=.22, seam=True):
        P = np.asarray(P, float); W3 = s.w(P); m = W3.mean(0); nw = s.R @ n
        if float(nw @ (np.array([0, 0, s.D]) - m)) <= 0: return False
        c = s.shade(col, n, gl); s.path(P); s.x.set_source_rgba(*c, a)
        if a >= .99 and seam: s.x.fill_preserve(); s.x.set_line_width(1.1); s.x.set_line_join(1); s.x.stroke()
        else: s.x.fill()
        return True
    def prism(s, O, z0, z1, col, a=1.0, side=None, rim=.45, gl=.22):
        """Contorno 2D (antihorario) extruido en z."""
        O = np.asarray(O, float); n = len(O); side = side or col; A = np.c_[O, np.full(n, z0)]; B = np.c_[O, np.full(n, z1)]
        s.face(A[::-1], np.array([0, 0, -1.]), col, a, gl)
        for i in range(n):
            j = (i + 1) % n; e = O[j] - O[i]; L = math.hypot(*e)
            if L > 1e-6: s.face([A[i], A[j], B[j], B[i]], np.array([e[1] / L, -e[0] / L, 0]), side, a, gl)
        if s.face(B, np.array([0, 0, 1.]), col, a, gl) and rim: s.path(B); s.x.set_source_rgba(1, 1, 1, rim * a); s.x.set_line_width(max(1.2, .28 * s.k)); s.x.stroke()
    def flat(s, O, z, col, a=1.0):
        s.path(np.c_[np.asarray(O, float), np.full(len(O), z)]); s.x.set_source_rgba(*col, a); s.x.fill()
    def line(s, P, col, w, a=1.0, close=False, cap=1):
        s.path(P, close); s.x.set_source_rgba(*col, a); s.x.set_line_width(w * s.k); s.x.set_line_cap(cap); s.x.set_line_join(1); s.x.stroke()
    def vis(s): return (s.R @ np.array([0, 0, 1.]))[2] > 0


def rr(x, y, w, h, r, n=6):
    out = []
    for cx, cy, a0 in ((x + w / 2 - r, y + h / 2 - r, 0), (x - w / 2 + r, y + h / 2 - r, 90), (x - w / 2 + r, y - h / 2 + r, 180), (x + w / 2 - r, y - h / 2 + r, 270)):
        for i in range(n + 1): a = rad(a0 + 90 * i / n); out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out
def bx(x, y, w, h): return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
def disc(x, y, r, n=30): return [(x + r * math.cos(i / n * PI2), y + r * math.sin(i / n * PI2)) for i in range(n)]


def bg(ctx, sc, T):
    a, b = map(hexc, BGS[sc]); g = cairo.RadialGradient(540, 930, 60, 540, 1000, 1250); g.add_color_stop_rgb(0, *a); g.add_color_stop_rgb(.45, *mix(a, b, .28)); g.add_color_stop_rgb(1, *b); ctx.set_source(g); ctx.paint()


def suelo(ctx, x, y, rx, ry, a=.34):
    ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry); g = cairo.RadialGradient(0, 0, 0, 0, 0, 1); g.add_color_stop_rgba(0, *INK, a); g.add_color_stop_rgba(.55, *INK, a * .45); g.add_color_stop_rgba(1, *INK, 0); ctx.set_source(g); ctx.rectangle(-1, -1, 2, 2); ctx.fill(); ctx.restore()


def halo(ctx, x, y, r, col=ORG, a=.5):
    if a <= .01: return
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *col, a); g.add_color_stop_rgba(.4, *col, a * .4); g.add_color_stop_rgba(1, *col, 0); ctx.set_source(g); ctx.rectangle(x - r, y - r, 2 * r, 2 * r); ctx.fill()


def tag(ctx, x, y, t, a=1.0, to=None, size=40, bg=INK, fg=WHITE, num=None):
    """Etiqueta con línea guía hasta la pieza."""
    if a <= .01: return
    if to is not None:
        ctx.set_line_cap(1); X, Y = lerp(x, to[0], a), lerp(y, to[1], a)
        for lw, c in ((9, WHITE), (4.5, bg)): ctx.new_path(); ctx.move_to(x, y); ctx.line_to(X, Y); ctx.set_source_rgba(*c, a); ctx.set_line_width(lw); ctx.stroke()
        for r, c in ((13, WHITE), (8.5, bg)): ctx.new_path(); ctx.arc(X, Y, r, 0, PI2); ctx.set_source_rgba(*c, a); ctx.fill()
    label(ctx, x, y, t, size, bg, fg, a)


# ---------- el teléfono (unidades = milímetros)
PW, PH = 72., 150.
Z = dict(back=0., body=1.2, screen=6.4, grid=7.6, glass=8.2)
def pantalla(v, z, ang=0.0, a=1.0, app=False):
    """Paisaje propio que se mantiene derecho; ang = giro del contenido."""
    O = rr(0, 0, PW - 5, PH - 5, 8); c = v.x; M = Rz(ang)[:2, :2]; q = lambda P: np.asarray(P, float) @ M.T
    c.save(); v.path(np.c_[np.asarray(O), np.full(len(O), z)]); c.clip()
    if app:
        for i in range(12): v.flat([(-40, -80 + i * 14), (40, -80 + i * 14), (40, -65 + i * 14), (-40, -65 + i * 14)], z, mix(hexc("#FF8A5C"), LILA, i / 11), a)
        cols = (WHITE, BAT, hexc("#7FE3D4"), hexc("#FFB3C7"), hexc("#BFD9FF"))
        for r in range(5):
            for k in range(4): v.flat(rr(-24 + k * 16, 48 - r * 19, 11, 11, 3, 3), z, cols[(r * 3 + k) % 5], .92 * a)
        v.flat(rr(0, -58, 58, 17, 6, 3), z, WHITE, .35 * a)
    else:
        for i in range(16): v.flat(q([(-90, 80 - i * 7), (-90, 72.5 - i * 7), (90, 72.5 - i * 7), (90, 80 - i * 7)]), z, mix(hexc("#3E9BFF"), hexc("#FFD9A0"), i / 13))
        v.flat(q(disc(13, 20, 10)), z, hexc("#FFF3C4")); v.flat(q([(-70, -30), (-22, 14), (22, -30)]), z, hexc("#6C5CE0")); v.flat(q([(-32, 4.8), (-22, 14), (-11.5, 3.5), (-19, 0), (-24, 4)]), z, WHITE); v.flat(q([(-16, -30), (22, 2), (80, -36)]), z, hexc("#4A3FB0"))
        v.flat(q([(-90, -25), (90, -25), (90, -90), (-90, -90)]), z, TEAL)
        for x, y in ((-24, -29), (-13, -32), (14, -30), (25, -33)): v.flat(q([(x - 4.5, y), (x + 4.5, y), (x, y + 13)]), z, hexc("#0A5A50"))
    c.restore()


ACC = (17., 20.)          # sitio del acelerómetro en la placa
MOT = (-20., -62.)
def capa(v, name, z, t=0, ang=0.0, hi=0.0, app=True, foco=0.0):
    c = v.x; B = lambda *q: rr(*q)
    if name == "back":
        v.prism(rr(0, 0, PW, PH, 11), z - 1.2, z + 1.0, ORG, side=hexc("#D8431B"))
        v.line(np.c_[disc(0, -8, 15), np.full(30, z + 1.05)], WHITE, .9, .5, True); v.line(np.c_[disc(0, -8, 10.5), np.full(30, z + 1.05)], WHITE, .9, .5, True)
        v.flat(rr(-17, 54, 26, 26, 7), z + 1.05, hexc("#B93613"))
    elif name == "body":
        v.prism(rr(0, 0, PW, PH, 11), z, z + 4.6, SIL, side=SIL2); v.flat(rr(0, 0, PW - 5, PH - 5, 8.5), z + 4.65, hexc("#4A536D"))
        bz = z + 4.7
        v.prism(rr(0, 41, 62, 60, 4), bz, bz + 1.0, PCB, rim=.25)
        g = hexc("#E2B84C")
        for P in ([(6, 20), (6, 30), (-4, 36)], [(17, 24), (17, 32), (10, 38)], [(28, 20), (24, 34), (24, 46)], [(-26, 30), (-14, 30), (-8, 36)], [(-28, 20), (-10, 20), (0, 28)]): v.line([(a, b, bz + 1.05) for a, b in P], g, .55, .9)
        items = [(B(-17, 55, 24, 24, 5), 2.2, hexc("#39425E")), (B(9, 46, 20, 18, 2), 1.4, CHIP), (B(24, 60, 10, 16, 1.5), 1.2, CHIP), (B(-20, 27, 14, 9, 1.5), 1.2, CHIP), (B(-4, 17, 10, 6, 1.2), 1.0, SIL2)]
        for O, h, cc in items: v.prism(O, bz + 1, bz + 1 + h, cc, rim=.3)
        for x, y in ((-23, 61), (-11, 61), (-17, 49)): v.prism(disc(x, y, 4.6, 20), bz + 3.2, bz + 4.4, INK, rim=.5); v.flat(disc(x, y, 2.6, 16), bz + 4.45, hexc("#3C63C9")); v.flat(disc(x - 1, y + 1, .9, 10), bz + 4.5, WHITE, .9)
        if hi > .02: X, Y = v.p(np.array([ACC[0], ACC[1], bz + 2])); halo(c, X, Y, 26 * v.k * (1 + .12 * math.sin(t * 7)), ORG, .85 * hi)
        v.prism(rr(*ACC, 4.2 if foco else 3, 4.2 if foco else 3, .5, 2), bz + 1, bz + 2.2, mix(CHIP, ORG, hi), rim=.8)
        v.prism(rr(8, -31, 46, 76, 4), bz, bz + 3, BAT, side=hexc("#D99A17")); v.flat([(11, -8), (-3, -34), (7, -34), (3, -54), (19, -27), (9, -27)], bz + 3.05, INK)
        v.prism(rr(-26, -16, 13, 46, 2), bz, bz + 1, PCB, rim=.2)
        v.prism(rr(-25, -58, 13, 20, 2.5), bz, bz + 2.6, SIL, side=SIL2); v.flat(rr(-25, -58, 8, 3, 1, 2), bz + 2.65, SIL2)
    elif name == "screen":
        v.prism(rr(0, 0, PW - 2, PH - 2, 10), z, z + 1.0, hexc("#151A2C"), rim=.35); pantalla(v, z + 1.02, ang, app=app)
    elif name == "grid": rejilla(v, z, t, hi)
    elif name == "glass":
        O = rr(0, 0, PW - 1, PH - 1, 10.5); al = lerp(.0, .26, foco)
        if al > .01: v.prism(O, z, z + .9, hexc("#CFE8FF"), al, rim=0)
        P = np.c_[np.asarray(O), np.full(len(O), z + .9)]; v.path(P); c.save(); c.clip()
        for x0, w in ((-34, 16), (-12, 6)): v.path([(x0, -75, z + .9), (x0 + w, -75, z + .9), (x0 + w + 44, 75, z + .9), (x0 + 44, 75, z + .9)]); c.set_source_rgba(1, 1, 1, .13 + .16 * foco); c.fill()
        c.restore(); v.line(P, WHITE, .5, .55 + .4 * foco, True)


def rejilla(v, z, t, hi=1.0, nx=7, ny=13, touch=None, a=1.0):
    X = [-30 + i * 60 / (nx - 1) for i in range(nx)]; Y = [-68 + j * 136 / (ny - 1) for j in range(ny)]
    v.flat(rr(0, 0, PW - 3, PH - 3, 9), z, hexc("#BFEFE7"), .34 * a); v.line(np.c_[np.asarray(rr(0, 0, PW - 3, PH - 3, 9)), np.full(28, z)], TEAL, .6, .8 * a, True)
    for x in X: v.line([(x, -72, z), (x, 72, z)], TEAL, .75, .85 * a)
    for y in Y: v.line([(-33.5, y, z), (33.5, y, z)], ORG, .75, .85 * a)
    if hi > .02:
        for i in range(10):
            ph = (t * .55 + i * .37) % 1
            if i % 2: y = Y[(i * 5) % ny]; q = (-33 + 66 * ph, y)
            else: x = X[(i * 3) % nx]; q = (x, -72 + 144 * ph)
            U = v.p(np.array([*q, z])); halo(v.x, U[0], U[1], 5 * v.k, BAT, .9 * hi * math.sin(ph * math.pi)); v.x.new_path(); v.x.arc(U[0], U[1], 1.1 * v.k, 0, PI2); v.x.set_source_rgba(1, 1, 1, hi * math.sin(ph * math.pi)); v.x.fill()


def telefono(v, e=0.0, t=0, lift=30., ang=0.0, hi=0.0, app=True, skip=(), body=None):
    """e = 0 armado, 1 separado en capas."""
    off = dict(back=-56., body=-28., screen=-28. + lift, grid=-4. + lift, glass=18. + lift)
    for n in ("back", "body", "screen", "grid", "glass"):
        if n in skip or (n == "grid" and e < .04): continue
        z = Z[n] + off[n] * e - 4
        if e > .05: capa_sombra(v, z, e)
        capa(v, n, z, t, ang, hi if n in ("body", "grid") else 0, app, 1.0 if n == "glass" and e > .3 else ease(e))
    return {n: Z[n] + off[n] * e - 4 for n in off}


def capa_sombra(v, z, e):
    for k in range(4): v.flat(rr(0, 0, PW + 3 - k * 3, PH + 3 - k * 3, 11), z - 9, INK, .035 * e)


# ---------- acelerómetro por dentro (unidades propias)
NF = 11
def mems(v, d, t=0, lab=0.0):
    """Placa base, bloque con dientes y resortes; d = desplazamiento en x (muy exagerado)."""
    c = v.x; v.prism(rr(0, 0, 208, 132, 9), -12, 0, hexc("#39446E"), side=hexc("#28304F"), rim=.25)
    for i in range(4): v.line([(-96, -48 + i * 32, .2), (96, -48 + i * 32, .2)], hexc("#4C5A8C"), .7, .7)
    sh = np.array([(-58 + d, -22), (58 + d, -22), (58 + d, 22), (-58 + d, 22)]) + (4, -5); v.flat(sh, .3, INK, .4)
    A, B = hexc("#C9D2F4"), hexc("#8D9AD0"); F1, F2 = ORG, TEAL; Q = []
    def add(y, fn): Q.append((v.z((0, y, 8)), fn))
    step = 116 / NF
    for s in (1, -1):
        add(s * 56, lambda s=s: v.prism(bx(0, s * 56, 124, 9), 0, 14, F1 if s > 0 else F2, side=mix(F1 if s > 0 else F2, INK, .3)))
        for i in range(NF + 1):
            x = -58 + i * step; add(s * 40, lambda x=x, s=s: v.prism(bx(x, s * 38.5, 3.2, 27), 3, 13, F1 if s > 0 else F2, side=mix(F1 if s > 0 else F2, INK, .3), rim=.25))
        for i in range(NF): x = -58 + (i + .5) * step + d; add(s * 34, lambda x=x, s=s: v.prism(bx(x, s * 34, 3.2, 26), 3, 13, A, side=B, rim=.4))
    def masa():
        v.prism(bx(d, 0, 116, 44), 3, 13, A, side=B, rim=.8)
        for i in range(8):
            for j in range(3): x = -49 + i * 14 + d; y = -12 + j * 12; v.flat(bx(x, y, 5.5, 5.5), 13.05, hexc("#5E6AA5")); v.flat(bx(x + .7, y - .7, 4, 4), 13.06, hexc("#39446E"))
    add(0, masa)
    def res(s):
        x0, x1 = s * 58 + d, s * 92; n = 6; P = [(x0, 0, 9)]
        for k in range(n): x = lerp(x0, x1, (k + .8) / (n + .6)); y = 17 if k % 2 == 0 else -17; P += [(x, P[-1][1], 9), (x, y, 9)]
        P += [(x1, P[-1][1], 9), (x1, 0, 9)] if False else [(x1, P[-1][1], 9)]
        v.line([(a, b, 4) for a, b, _ in P], mix(B, INK, .45), 3.2); v.line(P, B, 3.4); v.line([(a, b, 10) for a, b, _ in P], hexc("#EEF2FF"), 1.7)
        v.prism(rr(s * 95, 0, 11, 52, 2), 0, 14, hexc("#F2F4FF"), side=B)
    add(-1, lambda: res(1)); add(-1, lambda: res(-1))
    for _, f in sorted(Q, key=lambda q: q[0]): f()


def grano(ctx, x, y, L, a=1.0, ang=-.25):
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(L / 2 * a, L / 2 * a)
    def P(): ctx.new_path(); ctx.move_to(-1, .04); ctx.curve_to(-.8, -.30, .5, -.36, .98, -.08); ctx.curve_to(1.03, .02, .9, .16, .7, .2); ctx.curve_to(.1, .34, -.7, .3, -1, .04); ctx.close_path()
    ctx.save(); ctx.translate(.03, .09); P(); ctx.set_source_rgba(*INK, .18); ctx.fill(); ctx.restore()
    P(); g = cairo.LinearGradient(0, -.34, 0, .32); g.add_color_stop_rgb(0, 1, 1, .97); g.add_color_stop_rgb(1, *hexc("#DCC9A0")); ctx.set_source(g); ctx.fill_preserve(); ctx.set_source_rgba(*hexc("#B79E6A"), .8); ctx.set_line_width(.022); ctx.stroke()
    for yy in (-.1, .06): ctx.new_path(); ctx.move_to(-.72, yy + .06); ctx.curve_to(-.2, yy - .06, .3, yy - .07, .74, yy); ctx.set_source_rgba(*hexc("#CDB887"), .8); ctx.set_line_width(.02); ctx.stroke()
    ctx.restore()


def dedo(ctx, x, y, s, a=1.0, guante=0.0):
    """Punta del dedo en (x, y), entrando desde arriba a la derecha."""
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(.98); ctx.scale(s, s); W2 = lerp(62, 80, guante)
    def P(): ctx.new_path(); ctx.move_to(-W2, -1100); ctx.line_to(-W2, -80); ctx.curve_to(-W2, -14, -34, 0, 0, 0); ctx.curve_to(34, 0, W2, -14, W2, -80); ctx.line_to(W2 + 12, -1100); ctx.close_path()
    c1, c2 = mix(hexc("#F2BE98"), hexc("#5B6BE8"), guante), mix(hexc("#C07F55"), hexc("#3542A8"), guante); g = cairo.LinearGradient(-W2, 0, W2, 0); g.add_color_stop_rgb(0, *mix(c1, WHITE, .2)); g.add_color_stop_rgb(.45, *c1); g.add_color_stop_rgb(1, *c2); P(); ctx.set_source(g); ctx.fill()
    if guante < .5:
        ctx.new_path(); ctx.move_to(-30, -52); ctx.curve_to(-32, -20, 26, -20, 24, -52); ctx.line_to(26, -112); ctx.curve_to(22, -134, -28, -134, -32, -112); ctx.close_path(); ctx.set_source_rgb(*hexc("#FCE3D3")); ctx.fill_preserve(); ctx.set_source_rgba(*c2, .6); ctx.set_line_width(3); ctx.stroke()
        ctx.set_source_rgba(*c2, .75); ctx.set_line_width(4); ctx.set_line_cap(1)
        for yy, b in ((-200, 24), (-214, 30), (-228, 24)): ctx.new_path(); ctx.move_to(-b, yy); ctx.curve_to(-8, yy + 7, 8, yy + 7, b, yy); ctx.stroke()
    else:
        P(); ctx.save(); ctx.clip(); ctx.set_source_rgba(1, 1, 1, .28); ctx.set_line_width(5)
        for r in range(74):
            for k in range(9): xx = -88 + k * 22 + (r % 2) * 11; yy = -1090 + r * 15; ctx.move_to(xx - 8, yy - 7); ctx.line_to(xx, yy); ctx.line_to(xx + 8, yy - 7)
        ctx.stroke(); ctx.restore()
    ctx.restore()


# ---------- motores de vibración
def giratorio(v, th):
    v.prism(disc(0, 0, 40, 40), -120, 0, SIL, side=hexc("#B9C3D6")); v.flat(disc(0, 0, 30, 30), .1, SIL2); v.prism(disc(0, 0, 7, 16), 0, 62, hexc("#EEF2F8"))
    O = [(6 * math.cos(a), 6 * math.sin(a)) for a in (th + math.pi, th + 1.5 * math.pi)]; H_ = [(62 * math.cos(th + rad(-90 + i * 9)), 62 * math.sin(th + rad(-90 + i * 9))) for i in range(21)]
    v.flat([(p[0] * 1.02, p[1] * 1.02) for p in H_], .3, INK, .28)
    v.prism(H_, 18, 56, ORG, side=hexc("#D8431B")); v.prism(disc(0, 0, 11, 18), 56, 66, hexc("#EEF2F8"))


def lineal(v, d):
    v.prism(rr(0, 0, 250, 112, 14), -34, -22, hexc("#8794AE"), side=hexc("#66728C")); Q = []
    v.prism(bx(0, 52, 250, 8), -22, 26, SIL, side=SIL2)
    for s in (-1, 1): v.prism(bx(s * 121, 0, 8, 96), -22, 26, SIL, side=SIL2)
    v.flat(bx(d + 6, -4, 122, 76), -21.8, INK, .3)
    for s in (-1, 1):
        x0, x1 = s * 58 + d, s * 117; n = 40; P = [(lerp(x0, x1, i / n), 17 * math.cos(i / n * PI2 * 5), 17 * math.sin(i / n * PI2 * 5)) for i in range(n + 1)]
        v.line(P, hexc("#4A5570"), 6.5); v.line(P, hexc("#EEF2F8"), 3)
    v.prism(rr(d, 0, 116, 72, 8), -18, 22, ORG, side=hexc("#D8431B"))
    v.prism(bx(0, -52, 250, 8), -22, -6, SIL, side=SIL2)


# ---------- globo y satélites
_M = np.zeros((1024, 2048), np.uint8)
for _P in json.load(open(ROOT + "/estilos/tierra-110m.json")):
    if np.ptp([q[0] for q in _P]) > 300 and np.ptp([q[1] for q in _P]) < 6: continue      # islas partidas por el antimeridiano
    cv2.fillPoly(_M, [np.array([((lo + 180) / 360 * 2047, (90 - la) / 180 * 1023) for lo, la in _P]).round().astype(np.int32)], 255)
_M[:860, :4] = 0; _M[:860, -4:] = 0; _M[int(172 / 180 * 1023):] = 255; _M = cv2.morphologyEx(_M, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))     # polo sur completo y sin líneas del antimeridiano
def globo(ctx, cx, cy, R, lat0, lon0):
    """Proyección ortográfica real, con océano, tierra y sombra."""
    halo(ctx, cx, cy, R * 1.5, SKYB, .55); n = int(2 * R); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); x = (xx + .5 - R) / R; y = (R - yy - .5) / R; r2 = x * x + y * y; z = np.sqrt(np.clip(1 - r2, 0, 1)); f0 = rad(lat0)
    la = np.arcsin(np.clip(y * math.cos(f0) + z * math.sin(f0), -1, 1)); lo = np.arctan2(x, z * math.cos(f0) - y * math.sin(f0)) + rad(lon0); u = ((np.degrees(lo) + 180) % 360) / 360 * 2047; w_ = (90 - np.degrees(la)) / 180 * 1023
    m = (cv2.GaussianBlur(cv2.remap(_M, u.astype(np.float32), w_.astype(np.float32), cv2.INTER_LINEAR), (0, 0), .8) / 255.)[..., None]; sea, land, ice = (np.array(hexc(c)[::-1]) for c in ("#2C86E0", "#57C98A", "#F4F8FF")); land = np.where((np.degrees(la) < -62)[..., None], ice, land)
    c = (sea * (1 - m) + land * m) * np.clip(.42 + .75 * (x * -.35 + y * .5 + z * .75), .3, 1.12)[..., None]; al = np.clip((1 - np.sqrt(r2)) * R, 0, 1)[..., None]
    px = np.zeros((n, n, 4), np.uint8); px[..., :3] = np.clip(c * al, 0, 1) * 255; px[..., 3] = al[..., 0] * 255; sf = cairo.ImageSurface.create_for_data(bytearray(px.tobytes()), cairo.FORMAT_ARGB32, n, n, n * 4); ctx.set_source_surface(sf, cx - R, cy - R); ctx.paint()
def sobre(cx, cy, R, lat, lon, lat0, lon0):
    lo, la, f0 = rad(lon - lon0), rad(lat), rad(lat0); return cx + R * math.cos(la) * math.sin(lo), cy - R * (math.cos(f0) * math.sin(la) - math.sin(f0) * math.cos(la) * math.cos(lo))


def satelite(ctx, x, y, an, s, T):
    v = V(ctx, Rz(an) @ Rx(-38) @ Ry(18 + 6 * math.sin(T + x)), k=s, c=(x, y))
    for q in (-1, 1):
        v.prism(bx(q * 44, 0, 50, 26), -1.5, 1.5, hexc("#3C63E8"), side=hexc("#24409E"), rim=.8)
        for i in range(1, 5): v.line([(q * 44 - 25 + i * 10, -13, 1.6), (q * 44 - 25 + i * 10, 13, 1.6)], hexc("#A9C2FF"), .9, .9)
        v.line([(q * 44 - 25, 0, 1.6), (q * 44 + 25, 0, 1.6)], hexc("#A9C2FF"), .9, .9)
    v.prism(bx(0, 0, 38, 3), -1.5, 1.5, SIL2); v.prism(bx(0, 0, 26, 32), -14, 12, BAT, side=hexc("#C98A12"))
    for i, (a, b) in enumerate(((-6, -7), (6, -7), (-6, 6), (6, 6))): v.prism(disc(a, b, 4.2, 12), 12, 18, SIL)


RS = np.random.default_rng(12); STAR = [(RS.random() * W, RS.random() * H, RS.random() * 2 + 1, RS.random() * 6) for _ in range(120)]


def bolsillo(ctx, y, front=True):
    """Bolsillo de jean; front = la tela que tapa el teléfono."""
    J1, J2, HI = hexc("#3F6BB5"), hexc("#2C4F8F"), hexc("#F2A23A")
    if not front: ctx.rectangle(0, y - 90, W, H); g = cairo.LinearGradient(0, y - 90, 0, H); g.add_color_stop_rgb(0, *J2); g.add_color_stop_rgb(1, *mix(J2, INK, .35)); ctx.set_source(g); ctx.fill(); ctx.rectangle(0, y - 90, W, 14); ctx.set_source_rgba(*mix(J1, WHITE, .25), 1); ctx.fill(); return
    P = lambda i=0: poly(ctx, [(180 + i, y + i * .8), (900 - i, y + i * .8), (900 - i, 1650), (540, 1760 - i * 1.2), (180 + i, 1650)])
    for k in (3, 2, 1): ctx.save(); ctx.translate(0, 8 * k); P(); ctx.set_source_rgba(*INK, .12); ctx.fill(); ctx.restore()
    P(); g = cairo.LinearGradient(180, y, 900, 1760); g.add_color_stop_rgb(0, *mix(J1, WHITE, .12)); g.add_color_stop_rgb(1, *J1); ctx.set_source(g); ctx.fill_preserve(); ctx.save(); ctx.clip(); ctx.set_source_rgba(1, 1, 1, .07); ctx.set_line_width(3)
    for i in range(-60, 110): ctx.move_to(i * 14, y - 20); ctx.line_to(i * 14 - 320, 1780)
    ctx.stroke(); ctx.restore(); ctx.set_dash([22, 13]); ctx.set_source_rgb(*HI); ctx.set_line_width(6)
    for i in (20, 40): P(i); ctx.stroke()
    ctx.set_dash([])
    for x in (206, 874): ctx.new_path(); ctx.arc(x, y + 24, 14, 0, PI2); ctx.set_source_rgb(*hexc("#D98A2B")); ctx.fill_preserve(); ctx.set_source_rgb(*hexc("#8A4F12")); ctx.set_line_width(4); ctx.stroke()


def osc(ctx, x, y, w, h, f, t, a=1.0):
    """Pantalla con la señal eléctrica que sigue al movimiento."""
    if a <= .01: return
    ctx.save(); ctx.translate(0, (1 - a) * 60); shadowed(ctx, lambda: rrect(ctx, x, y, w, h, 26), INK, a, 10); ctx.set_source_rgba(1, 1, 1, .1 * a); ctx.set_line_width(2)
    for i in range(1, 10): ctx.move_to(x + i * w / 10, y + 16); ctx.line_to(x + i * w / 10, y + h - 16)
    for i in range(1, 4): ctx.move_to(x + 16, y + i * h / 4); ctx.line_to(x + w - 16, y + i * h / 4)
    ctx.stroke()
    for lw, al in ((18, .22), (8, 1)):
        ctx.new_path(); n = 90
        for i in range(n + 1): u = i / n; ctx.line_to(x + 26 + u * (w - 52), y + h / 2 - f(t - (1 - u) * 2.2) * (h / 2 - 30))
        ctx.set_source_rgba(*BAT, al * a); ctx.set_line_width(lw); ctx.set_line_join(1); ctx.stroke()
    ctx.new_path(); ctx.arc(x + w - 26, y + h / 2 - f(t) * (h / 2 - 30), 13, 0, PI2); ctx.set_source_rgba(1, 1, 1, a); ctx.fill(); ctx.restore()


def scene(ctx, sc, p, t, w, T):
    q = lambda word, d=.45, off=-.1: ease((t - w(word) - off) / d)
    q0 = lambda s, d=.45: ease((t - s) / d)
    bg(ctx, sc, T); bob = 8 * math.sin(T * 1.6)
    if sc == "hook":
        g = q("gira", .9, .0); g2 = ease((t - w("pantalla") - .25) / .5); s = q("dónde", .45, -.1)
        suelo(ctx, 540, 1530, lerp(330, 470, g), 62); v = V(ctx, Ry(-26 + 20 * ease(p) + 4 * math.sin(T)) @ Rx(-7) @ Rz(-90 * g), k=lerp(4.9, 5.7, g), c=(540, 1000 + bob)); telefono(v, 0, T, ang=90 * g2, app=False)
        ctx.set_line_cap(1)
        if s > .01: arrow(ctx, 540, 1290, 210 * s, math.pi / 2, ORG, s, 44); big(ctx, 540, 1640, "¿DÓNDE ESTÁ EL SUELO?", 70, WHITE, s)
        a = q0(-.2, .3) * (1 - q("cómo", .3)); big(ctx, 540, 1640, "GIRA TU TELÉFONO", 84, WHITE, a)
    elif sc == "open":
        z = q("chip", .8, -.7); e = ease((t - .1) / 1.5) * (1 - 0 * z); m = q("máquina", .5); yaw = -34 + 14 * p
        if z < .99:
            suelo(ctx, 540, 1590, 430, 70, .3 * (1 - z)); k = 3.55 * (1 + 2.2 * z); cy0 = 1060 + 85 * m; v0 = V(ctx, Rx(-60) @ Rz(yaw), k=3.55, c=(540, cy0)); f = v0.p(np.array([*ACC, Z["body"] - 28 - 4 + 6])); base = np.array([540, 1060.])
            c = (lerp(540, 540 - (f[0] - 540) * 3.2, z), lerp(cy0, 1000 - (f[1] - cy0) * 3.2, z)); v = V(ctx, Rx(-60) @ Rz(yaw), k=k, c=c)
            ctx.push_group(); zs = telefono(v, e, T, lift=30 + 58 * m, hi=m); ctx.pop_group_to_source(); ctx.paint_with_alpha(1 - ease((z - .45) / .5))
            la = ease((t - 1.0) / .4) * (1 - q("máquina", .3)); P = lambda x, y, n, dz=0: v.p(np.array([x, y, zs[n] + dz]))
            tag(ctx, 210, 560, "VIDRIO", la, P(-34, 62, "glass"), 38); tag(ctx, 860, 690, "PANTALLA", la, P(34, 50, "screen", 1), 38); tag(ctx, 215, 1440, "BATERÍA", la, P(-8, -50, "body", 8), 38); tag(ctx, 850, 1500, "TAPA", la, P(34, -40, "back"), 38)
            if m > .01: tag(ctx, 830, 1500, "SE MUEVE", m * (1 - z), P(*ACC, "body", 7), 50, ORG)
        if z > .5:
            a = ease((z - .5) / .5); suelo(ctx, 540, 1330, 420, 60, .28 * a); r = q("pequeño", .5, -.3); mm = 86.
            v = V(ctx, Rx(-52) @ Rz(-30 + 10 * p), k=mm / 10 * a + .01, c=(lerp(540, 300, r), 1110 + bob)); v.prism(rr(0, 0, 20, 20, 1.6), 0, 9.5, CHIP, side=hexc("#141930"), rim=.6); v.flat(disc(-7, 7, 1.1, 14), 9.55, WHITE, .8)
            for i in range(4):
                for u, y in ((-6 + i * 4, -9.9),): v.line([(u, y, .4), (u, y, 3)], BAT, 1.6)
                v.line([(9.9, -6 + i * 4, .4), (9.9, -6 + i * 4, 3)], BAT, 1.6)
            v.flat(rr(1, -1, 9, 9, 1.2, 3), 9.55, ORG, .95)
            grano(ctx, 735, 1120 + bob, mm * 6.3, r); tag(ctx, 280, 1400, "CHIP: 2 mm", r, None, 44, ORG); tag(ctx, 745, 1400, "ARROZ: 6 mm", r, None, 44); big(ctx, 540, 700, "CABE AQUÍ", 104, WHITE, q("cabe", .4, .2))
    elif sc == "mems":
        k = ease((t + .1) / .9); b = q("bloque", .4); s = q("resortes", .4); d = 6.5 * math.sin(T * 3.1) * (.35 + .65 * s); suelo(ctx, 540, 1460, 500, 90, .3); v = V(ctx, Rx(-50) @ Rz(-20 + 16 * p), k=lerp(1.5, 4.35, k), c=(540, 1080)); mems(v, d, T)
        big(ctx, 540, 580, "ACELERÓMETRO", 104, WHITE, q("acelerómetro", .4, -.2)); tag(ctx, 540, 1510, "BLOQUE DE SILICIO", b, v.p(np.array([d, -8, 13])), 46)
        for i, sg in enumerate((-1, 1)): tag(ctx, 540 + sg * 340, 760, "RESORTE", s, v.p(np.array([sg * 76, 8, 10])), 42, ORG)
        label(ctx, 540, 1625, "el movimiento está exagerado", 32, SIL, INK, q0(1.2))
    elif sc == "tilt":
        k = q("inclinas", .8, -.2) - q("mueve", .7, .2) * 0; an = -20 * k; h = q("mil", .5, -.5); d = 8.6 * k + .8 * math.sin(T * 9) * k * (1 - ease((t - w("jala") - 1) / 1)); v = V(ctx, Rz(an * .8) @ Rx(-48) @ Rz(-6), k=3.5, c=(540, lerp(1120, 945, h))); suelo(ctx, 540, lerp(1500, 1230, h), 460, 70, .26); mems(v, d, T)
        g = q("gravedad", .4) * (1 - h)
        if g > .01: arrow(ctx, 540, 1400, 200 * g, math.pi / 2, ORG, g, 46); label(ctx, 800, 1500, "GRAVEDAD", 52, ORG, WHITE, g)
        V2 = V(ctx, Rz(an) @ Ry(-24) @ Rx(-6), k=2.0, c=(200, 660)); ctx.push_group(); telefono(V2, 0, T, app=True); ctx.pop_group_to_source(); ctx.paint_with_alpha(1 - h)
        label(ctx, 670, 640, "INCLINAS EL TELÉFONO", 42, INK, WHITE, q("inclinas", .35) * (1 - h))
        if h > .01:
            big(ctx, 540, 545, "¡MÁS DE 1.000 VECES", 76, WHITE, h); big(ctx, 540, 640, "MENOS QUE UN CABELLO!", 66, YEL, h); y0 = 1400; ctx.save(); ctx.translate(0, (1 - h) * 200)
            def hair(): rrect(ctx, 90, y0 - 100, 900, 200, 24)
            shadowed(ctx, hair, hexc("#5A3A28"), 1, 10); g_ = cairo.LinearGradient(0, y0 - 100, 0, y0 + 100)
            for o, c_ in ((0, "#8A5D3F"), (.3, "#B98560"), (.6, "#6B4530"), (1, "#3B2418")): g_.add_color_stop_rgb(o, *hexc(c_))
            hair(); ctx.set_source(g_); ctx.fill_preserve(); ctx.save(); ctx.clip(); ctx.set_source_rgba(*INK, .28); ctx.set_line_width(4)
            for i in range(14): x = 80 + i * 74; ctx.new_path(); ctx.move_to(x, y0 - 105); ctx.curve_to(x + 40, y0 - 40, x - 14, y0 + 30, x + 30, y0 + 105); ctx.stroke()
            ctx.restore(); ctx.restore(); m_ = q("grosor", .5, .0); label(ctx, 540, y0, "GROSOR DE UN CABELLO", 46, INK, WHITE, h)
            ctx.set_source_rgba(*ORG, m_); ctx.rectangle(90, y0 + 150, 900 * m_, 3); ctx.fill(); label(ctx, 540, y0 + 208, "ESTO SE MUEVE (Y ES AÚN MENOS)", 40, ORG, WHITE, m_)
    elif sc == "comb":
        ab = q("abajo", .4, -.95); osf = lambda u: math.sin(max(0, u - w("cambia") + .5) * 2.6) * ease((u - w("cambia") + .5) / .5); f = osf(t); d = 5.2 * f; v = V(ctx, Rx(-42) @ Rz(-5 + 5 * p), k=6.2, c=(540, 985)); A, B = hexc("#C9D2F4"), hexc("#8D9AD0"); st = 24.
        fade = 1 - ab
        if fade > .01:
            ctx.push_group(); suelo(ctx, 540, 1290, 520, 80, .26); Q = []
            v.prism(bx(0, 46, 150, 20), 0, 14, ORG, side=hexc("#C9431C"))
            for i in range(7): x = -72 + i * st; v.prism(bx(x, 10, 6.5, 54), 0, 14, ORG, side=hexc("#C9431C"), rim=.3) if abs(x) <= 73 else None
            for i in range(6):          # hueco que se angosta o se abre
                x = -60 + i * st + d; near = f
                for sg in (-1, 1): gx = -60 + i * st + sg * 12; m = (x + gx) / 2; wd = abs(gx - x) - 6.5; hot = max(0, sg * f); v.flat(bx(m, 6, max(.5, wd), 38), 13.5, BAT, .85 * hot)
            for i in range(6): v.prism(bx(-60 + i * st + d, 0, 6.5, 54), 0, 14, A, side=B, rim=.5)
            v.prism(bx(d, -38, 136, 24), 0, 14, A, side=B, rim=.8); ctx.pop_group_to_source(); ctx.paint_with_alpha(fade)
            tag(ctx, 230, 520, "FIJO", q("peines") * fade, v.p(np.array([-48, 46, 14])), 46, ORG); tag(ctx, 800, 520, "SE MUEVE", q("dientes,") * fade, v.p(np.array([12 + d, 12, 14])), 46)
            osc(ctx, 150, 1350, 780, 220, lambda u: osf(u), t, q("señal", .4, -.5) * fade); label(ctx, 540, 1640, "SEÑAL ELÉCTRICA", 48, INK, WHITE, q("señal") * fade)
        if ab > .01:
            suelo(ctx, 540, 1560, 360, 60, .3 * ab); rz = 24 * math.sin((T) * 1.5); V2 = V(ctx, Rz(rz) @ Ry(-20) @ Rx(-6), k=3.8 * ab + .01, c=(540, 860)); telefono(V2, 0, T, ang=-rz, app=False); arrow(ctx, 540, 1235, 250 * ab, math.pi / 2, ORG, ab, 52); big(ctx, 540, 1640, "ABAJO", 130, YEL, ab)
    elif sc == "grid":
        l = ease((t - w("debajo") + .3) / .9); r = q("rejilla", .5, -.2); c = q("cargada", .5); suelo(ctx, 540, 1560, 430, 70, .3); v = V(ctx, Rx(-58) @ Rz(-32 + 12 * p), k=4.5, c=(540, 1180))
        capa(v, "body", -26); capa(v, "screen", -20, T, app=True); z1 = lerp(-18, 22, l)
        capa_sombra(v, z1 + 6, l); rejilla(v, z1, T, .25 + .75 * c, a=max(.02, r) if l < .99 else r * .85 + .15); capa(v, "glass", lerp(-17, 74, l), foco=l)
        tag(ctx, 240, 590, "VIDRIO", l, v.p(np.array([-30, 66, lerp(-17, 74, l)])), 44); tag(ctx, 740, 1590, "REJILLA TRANSPARENTE", r, v.p(np.array([34, -30, z1])), 40, TEAL)
    elif sc == "touch":
        gu = q("guante", .4, -.35); dn = ease((t - .2) / .7); up = ease((t - w("guante") + .75) / .35); lift = (1 - dn) + 1.1 * math.sin(math.pi * max(0, min(1, up * .5 + gu * .5))) ; v = V(ctx, Rx(-57) @ Rz(-14 + 6 * p), k=5.4, c=(510, 1210)); suelo(ctx, 520, 1600, 470, 70, .28)
        capa(v, "screen", -14, T, app=True); al = q("campo", .4, -.4) * (1 - ease((t - w("guante") + .75) / .3)); zg = 0.; rejilla(v, zg, T, .7); tx, ty = 0., 22.67; X, Y = v.p(np.array([tx, ty, zg]));
        if al > .01:
            for r_ in range(3): ph = (T * .7 + r_ / 3) % 1; v.line(np.c_[disc(tx, ty, 6 + 22 * ph, 40), np.full(40, zg + .2)], ORG, 1.3, al * (1 - ph), True)
            for i in range(-1, 2):
                for j in range(-1, 2): U = v.p(np.array([tx + i * 10, ty + j * 11.33, zg])); k_ = 1 if i == j == 0 else .5; halo(ctx, U[0], U[1], 60 * k_ + 14, ORG, .95 * al * k_)
        capa(v, "glass", 9, foco=1); S_ = v.p(np.array([tx, ty, 10])); hv = 150 * lift
        if al > .01:            # líneas del campo desviadas hacia el dedo
            for i in range(-2, 3):
                if i: U = v.p(np.array([tx + i * 9, ty - 2, zg])); ctx.new_path(); ctx.move_to(*U); ctx.curve_to(U[0], U[1] - 60, S_[0] + i * 14, S_[1] - 10, S_[0] + i * 9, S_[1] - 26); ctx.set_source_rgba(*BAT, al); ctx.set_line_width(6); ctx.set_line_cap(1); ctx.stroke()
        suelo(ctx, S_[0] + 8 + hv * .3, S_[1] + 6, 80, 26, .4 * (1 - .5 * min(1, lift))); dedo(ctx, S_[0] + hv * .5, S_[1] - hv, 1.28, 1, gu)
        label(ctx, 280, 600, "NO HAY|QUE PRESIONAR", 40, INK, WHITE, q("presionarla", .35) * (1 - q("altera", .3))); label(ctx, 300, 600, "TU DEDO ALTERA|EL CAMPO ELÉCTRICO", 38, INK, WHITE, q("altera", .35, .15) * (1 - gu)); label(ctx, 280, 600, "GUANTE COMÚN:|CASI NUNCA", 44, INK, WHITE, gu)
        x_ = q("nunca", .3, -.1)
        if x_ > .01:
            ctx.set_line_cap(1)
            for lw, c_ in ((44, WHITE), (28, RED)): ctx.set_source_rgba(*c_, x_); ctx.set_line_width(lw); r_ = 58 * x_; ctx.new_path(); ctx.move_to(280 - r_, 800 - r_); ctx.line_to(280 + r_, 800 + r_); ctx.move_to(280 + r_, 800 - r_); ctx.line_to(280 - r_, 800 + r_); ctx.stroke()
    elif sc == "motor":
        m = ease((t - w("motorcito") + .5) / .6); u = q("peso", .4); sk = 9 * math.sin(T * 60) * (1 - m)
        if m < .99:
            ctx.push_group(); suelo(ctx, 540, 1530, 330, 60, .3); V2 = V(ctx, Rz(3.2 * math.sin(T * 52)) @ Ry(-22) @ Rx(-6), k=4.7, c=(540 + sk, 1020)); telefono(V2, 0, T)
            for s_ in (-1, 1):
                for i in range(3): ctx.new_path(); a0 = 0 if s_ > 0 else math.pi; ctx.arc(540 + s_ * 90, 1020, 190 + i * 62 + 8 * math.sin(T * 30), a0 - .5, a0 + .5); ctx.set_source_rgba(*ORG, .95 - .27 * i); ctx.set_line_width(17); ctx.set_line_cap(1); ctx.stroke()
            ctx.pop_group_to_source(); ctx.paint_with_alpha(1 - m); big(ctx, 540, 590, "¿Y LA VIBRACIÓN?", 88, WHITE, q0(-.1, .3) * (1 - m))
        if m > .01:
            ctx.push_group(); j = 5 * u; suelo(ctx, 540, 905, 330, 50, .3); suelo(ctx, 540, 1465, 420, 55, .3)
            th = T * lerp(4, 17, u); giratorio(V(ctx, Ry(-38) @ Rx(14), k=2.2, c=(500 + j * math.sin(T * 47), 735 + j * math.cos(T * 43))), -th)
            lineal(V(ctx, Rx(-40) @ Rz(-9), k=2.95, c=(540 + j * math.sin(T * 41), 1265)), 17 * math.sin(T * lerp(6, 24, u)))
            ctx.pop_group_to_source(); ctx.paint_with_alpha(m); label(ctx, 540, 985, "UNO GIRA", 46, INK, WHITE, m); label(ctx, 540, 1530, "OTRO VA Y VIENE", 46, INK, WHITE, m); label(ctx, 540, 1640, "ESE PESO ES LO QUE SIENTES", 46, ORG, WHITE, q("sientes", .35))
    elif sc == "sat":
        for x, y, r, f in STAR: ctx.new_path(); ctx.arc(x, y, r, 0, PI2); ctx.set_source_rgba(1, 1, 1, .4 + .4 * math.sin(T * 1.7 + f)); ctx.fill()
        cx, cy, R = 540, 1440, 172; la0, lo0 = -48, -80 + 3 * math.sin(T * .3); globo(ctx, cx, cy, R, la0, lo0); PX_, PY_ = sobre(cx, cy, R, -1, -80, la0, lo0); s = q("satélites", .7, -.5); m = q("mide", .4); c = q("calcula", .5, -.1); an = [128, 104, 79, 53]
        RO = R * 4.17; ctx.new_path(); ctx.arc(cx, cy, RO, rad(-160), rad(-20)); ctx.set_source_rgba(1, 1, 1, .3 * s); ctx.set_line_width(4); ctx.set_dash([10, 16]); ctx.stroke(); ctx.set_dash([])
        for i, a in enumerate(an):
            a_ = rad(a + 2.2 * math.sin(T * .5)); X, Y = cx + RO * math.cos(a_), cy - RO * math.sin(a_); X = max(130, min(950, X)); on = max(0, min(1, s * 1.8 - i * .22)); col = (ORG, BAT, hexc("#46D6C4"), hexc("#FF8FB3"))[i]
            if on <= .01: continue
            ctx.set_line_cap(1); ctx.new_path(); ctx.move_to(X, Y + 30); ctx.line_to(PX_, PY_ - 60); ctx.set_source_rgba(*col, on * (.35 + .6 * m)); ctx.set_line_width(4 + 4 * m); ctx.stroke()
            for k in range(3): ph = (T * .6 + k / 3 + i * .13) % 1; ctx.new_path(); ctx.arc(lerp(X, PX_, ph), lerp(Y + 30, PY_ - 60, ph), 10, 0, PI2); ctx.set_source_rgba(1, 1, 1, on * math.sin(ph * math.pi)); ctx.fill()
            satelite(ctx, X, Y, (90 - a) * -.6, 1.3 * on + .01, T)
        k_ = q("veinte", .4) * (1 - m); label(ctx, 540, 560, "A UNOS 20.000 KM", 58, ORG, WHITE, k_); label(ctx, 540, 560, "MIDE CADA DISTANCIA", 50, ORG, WHITE, m * (1 - c))
        for r_ in range(2): ph = (T * .8 + r_ / 2) % 1; ctx.new_path(); ctx.arc(PX_, PY_, 12 + 60 * ph, 0, PI2); ctx.set_source_rgba(*BAT, c * (1 - ph)); ctx.set_line_width(7); ctx.stroke()
        telefono(V(ctx, Ry(-24) @ Rx(-8), k=.78, c=(PX_, PY_ - 62)), 0, T); big(ctx, 540, 590, "¡AQUÍ ESTÁS!", 100, YEL, c)
    elif sc == "close":
        c = ease((t + .1) / 1.35); tr = q("cabe", .8, -.15); dn = ease((t - w("bolsillo") + .45) / .8); y = lerp(1080, 1130, tr) + 330 * dn; b = tr
        if b > .01: ctx.save(); ctx.translate(0, (1 - b) * 900); bolsillo(ctx, 1330, False); ctx.restore()
        else: suelo(ctx, 540, 1590, 430, 70, .3)
        rx = lerp(-60, -6, ease((c - .55) / .45) * .4 + .6 * tr); v = V(ctx, Rx(rx) @ Rz(lerp(-28, 0, ease(tr + c * .3))) @ Ry(-14 * tr), k=lerp(3.7, 3.9, tr), c=(540, y - 90 * tr)); telefono(v, 1 - c, T)
        if b > .01: ctx.save(); ctx.translate(0, (1 - b) * 900); bolsillo(ctx, 1330, True); ctx.restore()
        big(ctx, 540, 590, "TODO ESO...", 96, WHITE, q0(.1, .3) * (1 - q("cabe", .22, -.4))); big(ctx, 540, 590, "EN TU BOLSILLO", 100, YEL, q("cabe", .35, -.05))
    elif sc == "cta":
        e = ease((t + .3) / .8); suelo(ctx, 540, 1590, 430, 70, .3); v = V(ctx, Rx(-60) @ Rz(-30 + 8 * p), k=3.35, c=(540, 1180)); zs = telefono(v, e, T, lift=88, hi=1); P = lambda x, y, n, dz=0: v.p(np.array([x, y, zs[n] + dz]))
        big(ctx, 540, 545, "¿CUÁL NO CONOCÍAS?", 74, WHITE, q0(.1, .35))
        for i, (x, y, tx, to, wd) in enumerate(((215, 690, "1. REJILLA", P(-32, 40, "grid"), TEAL), (815, 1530, "2. ACELERÓMETRO", P(*ACC, "body", 7), ORG), (200, 1530, "3. MOTOR", P(-25, -58, "body", 8), LILA), (890, 860, "4. GPS", P(24, 60, "body", 8), SKYB))): tag(ctx, x, y, tx, ease((t - .35 - i * .22) / .35), to, 38, wd)


VY, VX = np.mgrid[0:H, 0:W].astype(np.float32); vig = np.clip(1.0 - .20 * np.clip(np.hypot((VX - 540) / 900, (VY - 930) / 1300) - .55, 0, 1), 0, 1); VIG = cv2.merge([(vig * 255).astype(np.uint8)] * 4)
GRN = np.clip(np.random.default_rng(6).normal(3, 2.2, (H, W)), 0, 9).astype(np.uint8); GRN = cv2.merge([GRN, GRN, GRN, np.zeros_like(GRN)])
N.POST = lambda fr, tt: cv2.subtract(cv2.multiply(fr, VIG, scale=1 / 255), GRN)
N.scene = scene
if __name__ == "__main__": N.main()
