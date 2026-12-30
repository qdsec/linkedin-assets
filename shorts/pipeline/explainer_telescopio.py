#!/usr/bin/env python3
"""¿Cómo funciona un telescopio? Luz y espacio: cielo profundo, rayos de luz que suman (trazado óptico real) y resplandor.
Cielo, galaxia, planetas, Luna y ojo se calculan aquí: no hay imágenes de terceros."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, cairocffi as cairo
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/telescopio.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "pupil", "faint", "path", "side", "power", "galileo", "elt", "old", "sun", "cta"]
N.MUSIC_SEED = 131; N.MOOD = "epico"; N.HITS = [("pupil", "ochocientas"), ("elt", "cien")]
N.ENERGY = dict(hook=2, pupil=2, faint=3, path=1, side=2, power=1, galileo=2, elt=3, old=2, sun=0, cta=2)
NEG, AZ, ORO, AMB, CIAN, ROJO, BLA, GRIS, VIO = map(hexc, ("#04060F", "#0B1433", "#FFD36B", "#FF9A3C", "#7FE3FF", "#FF4B3E", "#FFFFFF", "#B9C6E4", "#8E7BFF"))
rad = math.radians; mix = lambda a, b, f: tuple(lerp(x, y, max(0, min(1, f))) for x, y in zip(a, b)); cl = lambda v: max(0., min(1., v))


# ---------- imágenes calculadas
def ruido(h, w, sem, oct=5, base=3, per=False):
    g = np.random.default_rng(sem); o = np.zeros((h, w), np.float32); a = 1.
    for k in range(oct):
        n = base * 2 ** k; m = g.normal(0, 1, (max(2, int(n * h / w)) + 2, n + 2)).astype(np.float32)
        if per: m[:, -1] = m[:, 0]
        o += a * cv2.resize(m, (w, h), interpolation=cv2.INTER_CUBIC); a *= .55
    return o / o.std()
def sup(bgr, al=None):
    """bgr 0..1 y alfa -> superficie de cairo (premultiplicada)."""
    h, w = bgr.shape[:2]; al = np.ones((h, w), np.float32) if al is None else al; p = np.zeros((h, w, 4), np.uint8); p[..., :3] = np.clip(np.clip(bgr, 0, 1) * al[..., None], 0, 1) * 255; p[..., 3] = al * 255
    return cairo.ImageSurface.create_for_data(bytearray(p.tobytes()), cairo.FORMAT_ARGB32, w, h, w * 4)
def poner(ctx, s, x, y, k=1.0, a=1.0, rot=0.0, suma=False):
    if a <= .01: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(k, k); ctx.set_source_surface(s, -s.get_width() / 2, -s.get_height() / 2); ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
    if suma: ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.paint_with_alpha(a); ctx.restore()
bgr = lambda h: np.array(hexc(h)[::-1], np.float32)


def salpica(im, n, sem, r0, r1, bri, pos=None):
    """Estrellas puntuales con tamaños y colores reales (azules, blancas, naranjas)."""
    g = np.random.default_rng(sem); h, w = im.shape[:2]; C = [bgr(c) for c in ("#BFD4FF", "#FFFFFF", "#FFF1D6", "#FFC98F")]
    for i in range(n):
        x, y = pos(g) if pos else (g.random() * w, g.random() * h); r = r0 + (r1 - r0) * g.random() ** 5; b = bri * (.25 + .75 * g.random() ** 2); c = C[g.integers(0, 4)] * b
        if 4 < x < w - 4 and 4 < y < h - 4: cv2.circle(im, (int(x * 16), int(y * 16)), int(max(.6, r) * 16), tuple(float(v) for v in c), -1, cv2.LINE_AA, 4)
    return im
def cielo(via=True):
    h, w = 2200, 1300; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); f = (yy / h)[..., None]; im = bgr("#050818") * (1 - f) + bgr("#14245A") * f ** 1.6
    n1 = ruido(h, w, 5); n2 = ruido(h, w, 9, 6, 5)
    if via:
        d = ((xx - 650) * math.cos(.5) + (yy - 900) * math.sin(.5) * .75) / 300 + .22 * n1; b = np.exp(-d * d); pol = np.clip(1 - .9 * np.exp(-(d * 3.2 + .3 * n2) ** 2) * np.clip(.75 + .35 * n2, 0, 1), 0, 1)
        im = im + (b * pol)[..., None] * (bgr("#5B5FC0") * .42 + bgr("#C48FB0") * .26 * np.clip(.5 + .5 * n2, 0, 1)[..., None]) * np.clip(.8 + .22 * n1, .2, 1.5)[..., None]
        g = np.random.default_rng(3); st = np.zeros_like(im); salpica(st, 9000, 4, .5, 1.1, .8, None); im += st * np.clip(b * pol * 1.3, .08, 1)[..., None]
    else: im = im + (.05 * np.clip(n1, 0, 3))[..., None] * bgr("#4C5FC0")
    im = salpica(np.ascontiguousarray(im.astype(np.float32)), 620, 11, .6, 3.4, 1.0); return sup(im)
SKY1, SKY0 = cielo(), cielo(False)


def esfera(n, tex, luz=(-.45, .5, .74), amb=.02):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); R = n / 2 - 1; X = (xx + .5 - n / 2) / R; Y = (n / 2 - yy - .5) / R; r2 = X * X + Y * Y; Z = np.sqrt(np.clip(1 - r2, 0, 1)); L = np.array(luz) / np.linalg.norm(luz)
    s = np.clip(X * L[0] + Y * L[1] + Z * L[2], 0, 1) ** .8 + amb; lon = np.arctan2(X, Z); lat = np.arcsin(np.clip(Y, -1, 1)); return sup(tex(lon, lat, X, Y) * s[..., None], np.clip((1 - np.sqrt(r2)) * R, 0, 1))
def _bandas(cols, k, nz, am):
    pal = np.array([bgr(c) for c in cols], np.float32)
    def tex(lon, lat, X, Y):
        h, w = lon.shape; n = ruido(h, w, nz, 5, 4); v = (lat / math.pi + .5) * k + am * np.interp(lat, [-1.5, 0, 1.5], [.4, 1, .4]) * cv2.GaussianBlur(n, (0, 0), 1.5) * .3; i = np.floor(v).astype(int) % len(pal); f = (v - np.floor(v))[..., None]; f = f * f * (3 - 2 * f); c = pal[i] * (1 - f) + pal[(i + 1) % len(pal)] * f
        return c * (1 + .05 * cv2.blur(n, (31, 3)))[..., None]
    return tex
def _jup(lon, lat, X, Y):
    c = _bandas(("#E9DCC4", "#B9825A", "#F2E8D6", "#C99468", "#F6EEDF", "#A86E4B", "#EADBC0"), 10, 21, .55)(lon, lat, X, Y); e = ((lon - .35) / .24) ** 2 + ((lat + .38) / .13) ** 2; m = np.clip(1.4 - e, 0, 1)[..., None]; return c * (1 - m) + bgr("#C4552F") * m
JUP = esfera(620, _jup); SATB = esfera(420, _bandas(("#EAD7A6", "#D9BE85", "#F3E6C2", "#CDAE78", "#EFDDB0"), 8, 33, .18), (-.5, .4, .77))
def _luna(lon, lat, X, Y):
    n = X.shape[0]; h = ruido(n, n, 44, 5, 3); m = 1 / (1 + np.exp(-(h - .35) * 4)); c = .80 - .30 * m + .05 * ruido(n, n, 45, 5, 14); g = np.random.default_rng(12)
    for i in range(150):
        a, q = g.random() * PI2, math.sqrt(g.random()) * .96; cx, cy = q * math.cos(a), q * math.sin(a); r = .012 + .085 * g.random() ** 5; d = np.hypot((X - cx) / max(.35, math.sqrt(1 - q * q)) if abs(cx) > abs(cy) else X - cx, Y - cy) / r; c += np.exp(-((d - 1) / .22) ** 2) * .16 * np.where((X - cx) + (cy - Y) > 0, 1, -.7) * 1.0 - .08 * (d < .9)
    for cx, cy in ((-.12, -.68), (-.35, .16)):
        d = np.hypot(X - cx, Y - cy); an = np.arctan2(Y - cy, X - cx); c += .12 * np.exp(-d * 4.2) * np.clip(np.sin(an * 11 + 2 * np.sin(an * 5)), 0, 1)
    return np.clip(c, .1, 1.1)[..., None] * bgr("#F3F1EA")
LUN = esfera(640, _luna, (-.55, .35, .76))
def _gal(n=1000):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); x = (xx - n / 2) / (n * .46); y = (yy - n / 2) / (n * .46) / .30; r = np.hypot(x, y); th = np.arctan2(y, x); nz = ruido(n, n, 61, 6, 4); arm = .5 + .5 * np.cos(2 * (th - 3.1 * np.log(r + .06)) + .5 * nz); dust = np.clip(.5 + .5 * np.cos(2 * (th - 3.1 * np.log(r + .06)) + 1.5 + .6 * nz), 0, 1) ** 3
    disc = np.exp(-r * 2.7) * np.clip((1.05 - r) * 5, 0, 1); yb = (yy - n / 2) / (n * .46) / .62; core = np.exp(-(np.hypot(x, yb) / .085) ** .9) * 1.5
    im = (disc * (.35 + 1.25 * arm) * (1 - .75 * dust * (r > .1)) * np.clip(1 + .22 * nz, .3, 2))[..., None] * (bgr("#8FB4FF") * np.clip(r * 1.7, 0, 1)[..., None] + bgr("#FFD9B0") * np.clip(1.15 - r * 1.7, 0, 1)[..., None]) * 1.6 + core[..., None] * bgr("#FFE6BF")
    g = np.random.default_rng(8); st = np.zeros((n, n, 3), np.float32); salpica(st, 5000, 9, .5, 1.6, 1.); im += st * np.clip(disc * arm * 2.4, 0, .9)[..., None]
    for cx, cy, s in ((.62, .42, .02), (.36, .60, .035)): im += (.8 * np.exp(-np.hypot(xx / n - cx, (yy / n - cy) * 1.4) / s * 1.6))[..., None] * bgr("#FFE9CC")
    lu = im.max(2, keepdims=True) + 1e-6; im = im / lu * (1 - np.exp(-lu * 1.25)); im = np.clip(im.mean(2, keepdims=True) + (im - im.mean(2, keepdims=True)) * 1.7, 0, 1); return sup(im * .92, np.clip(im.max(2) * 1.3, 0, 1))
GAL = _gal()
def _cumulo(n=1000):
    """Campo de estrellas débiles y un cúmulo: lo que aparece con el telescopio."""
    g = np.random.default_rng(70); im = np.zeros((n, n, 3), np.float32); im += (.10 * np.clip(ruido(n, n, 71), -.5, 3) + .05)[..., None] * bgr("#5A62C8"); salpica(im, 1900, 72, .8, 3.0, 1.2); f = lambda q: (n * .5 + q.normal(0, 1) * n * .11 * (1 + abs(q.normal(0, .7))), n * .46 + q.normal(0, 1) * n * .11 * (1 + abs(q.normal(0, .7))))
    salpica(im, 1900, 73, 1.0, 4.6, 1.5, f); X, Y = np.meshgrid(np.arange(n), np.arange(n)); im += (.32 * np.exp(-np.hypot(X - n * .5, Y - n * .46) / (n * .1)))[..., None] * bgr("#FFE2B8"); return sup(im)
CUM = _cumulo()
_ip = ruido(200, 1440, 81, 6, 40, True); _it = np.clip(.62 + .22 * _ip * np.linspace(.6, 1, 200)[:, None], .1, 1.3)[..., None] * np.stack([np.interp(np.linspace(0, 1, 200), [0, .25, .8, 1], v) for v in ((.06, .10, .10, .03), (.34, .42, .26, .07), (.72, .70, .42, .12))], -1)[:, None, :]; _it = _it.astype(np.float32)
_ir = {}
def iris(R, rp):
    """Iris con fibras radiales; la pupila tiene radio rp (en píxeles)."""
    n = int(2 * R)
    if n not in _ir: yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); _ir[n] = (np.hypot(xx - R, yy - R), ((np.arctan2(yy - R, xx - R) / PI2) % 1) * 1439)
    r, th = _ir[n]; u = (r - rp) / (R - rp); im = cv2.remap(_it, th.astype(np.float32), np.clip(u * 199, 0, 199).astype(np.float32), cv2.INTER_LINEAR); im = im * np.clip((r - rp) / 5, 0, 1)[..., None]; return sup(im, np.clip(R - r, 0, 1))


# ---------- luz
def glow(ctx, x, y, r, col=ORO, a=.5):
    if a <= .005: return
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); g = cairo.RadialGradient(x, y, 0, x, y, r)
    for o, k in ((0, 1), (.18, .55), (.45, .17), (1, 0)): g.add_color_stop_rgba(o, *col, min(1, a) * k)
    ctx.set_source(g); ctx.rectangle(x - r, y - r, 2 * r, 2 * r); ctx.fill(); ctx.restore()
def tramo(P, f0, f1):
    """Parte de una polilínea entre las fracciones f0 y f1 de su largo."""
    L = [math.dist(a, b) for a, b in zip(P, P[1:])]; tot = sum(L); a0, a1 = f0 * tot, f1 * tot; out = []; s = 0
    for (p, q_), l in zip(zip(P, P[1:]), L):
        if s + l > a0 and s < a1 and l > 0:
            u, v = max(0, (a0 - s) / l), min(1, (a1 - s) / l); A = (lerp(p[0], q_[0], u), lerp(p[1], q_[1], u)); B = (lerp(p[0], q_[0], v), lerp(p[1], q_[1], v)); out += ([A] if not out else []) + [B]
        s += l
    return out
def rayo(ctx, P, a=1.0, prog=1.0, col=ORO, lw=1.0):
    if a <= .01 or prog <= .003: return
    P = tramo(P, 0, prog) if prog < .999 else P
    if len(P) < 2: return
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(1); ctx.set_line_join(1)
    for w_, k in ((17, .09), (8, .2), (3, .85)):
        ctx.new_path(); [ctx.line_to(*p) for p in P]; ctx.set_source_rgba(*(mix(col, BLA, .35) if w_ == 3 else col), k * a); ctx.set_line_width(w_ * lw); ctx.stroke()
    ctx.restore()
def foton(ctx, P, f, a=1.0, r=7, col=ORO):
    if not 0 < f < 1 or a <= .01: return
    q_ = tramo(P, max(0, f - .035), f)
    if len(q_) < 2: return
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(1); ctx.set_line_join(1); ctx.new_path(); [ctx.line_to(*p) for p in q_]; ctx.set_source_rgba(1, .95, .8, .8 * a); ctx.set_line_width(r); ctx.stroke(); ctx.restore(); glow(ctx, *q_[-1], r * 5, col, .8 * a)
def fondo(ctx, s, T, dx=0, dy=0, k=1.0, a=1.0): ctx.set_source_rgb(*NEG); ctx.paint(); poner(ctx, s, 540 + dx + 14 * math.sin(T * .09), 960 + dy + 10 * math.cos(T * .11), k * 1.0, a)


# ---------- texto (se dibuja después del resplandor, siempre nítido)
def txt(ctx, x, y, t, size=80, col=BLA, a=1.0, mx=970, face="Montserrat Black", sp=0):
    if a <= .01: return
    font(ctx, size, face); w = ctx.text_extents(t)[4]
    if w > mx: size *= mx / w; font(ctx, size, face); w = ctx.text_extents(t)[4]
    ctx.save(); ctx.translate(x, y - size * .35); s = .9 + .1 * a; ctx.scale(s, s); ctx.translate(0, size * .35); ctx.move_to(-w / 2, 0); ctx.text_path(t); ctx.set_line_join(1)
    for lw, k in ((.34, .16), (.22, .24), (.11, .5)): ctx.set_source_rgba(.01, .02, .08, k * a); ctx.set_line_width(size * lw); ctx.stroke_preserve()
    if col is ORO: g = cairo.LinearGradient(0, -size * .75, 0, 0); g.add_color_stop_rgba(0, 1, .93, .66, a); g.add_color_stop_rgba(1, 1, .68, .24, a); ctx.set_source(g)
    else: ctx.set_source_rgba(*col, a)
    ctx.fill(); ctx.restore()
def nota(ctx, x, y, t, size=42, col=BLA, a=1.0, mx=960): txt(ctx, x, y, t, size, col, a, mx, "Montserrat Bold")
def guia(ctx, x, y, X, Y, a=1.0, col=BLA):
    """Línea fina con un punto sobre la pieza."""
    if a <= .01: return
    X, Y = lerp(x, X, a), lerp(y, Y, a)
    for lw, c, k in ((8, NEG, .55), (3, col, 1)): ctx.new_path(); ctx.move_to(x, y); ctx.line_to(X, Y); ctx.set_source_rgba(*c, k * a); ctx.set_line_width(lw); ctx.stroke()
    ctx.new_path(); ctx.arc(X, Y, 9, 0, PI2); ctx.set_source_rgba(*col, a); ctx.fill()


# ---------- paisaje y figuras
def cerro(ctx, pts, c=hexc("#02030A"), borde=.35):
    smooth(ctx, pts); ctx.set_source_rgb(*c); ctx.fill_preserve(); ctx.set_source_rgba(*CIAN, .22 * borde); ctx.set_line_width(4); ctx.stroke()
def tubo(ctx, x, y, an, L, D, luz=0.0, c0="#1B2A5C", c1="#8FA6E6"):
    """Telescopio reflector por fuera; (x, y) = base del tubo, an = altura sobre el horizonte, apunta a la derecha."""
    ctx.save(); ctx.translate(x, y); ctx.rotate(-rad(an)); g = cairo.LinearGradient(0, -D / 2, 0, D / 2)
    for o, c in ((0, c0), (.22, c1), (.42, "#3A4F96"), (1, "#0A1130")): g.add_color_stop_rgb(o, *hexc(c))
    ctx.set_source(g); rrect(ctx, 0, -D / 2, L, D, 8); ctx.fill()
    for u, w_ in ((-6 * D / 168, 34 * D / 168), (L * .33, 12 * D / 168), (L * .60, 12 * D / 168), (L - 26 * D / 168, 30 * D / 168)):
        g = cairo.LinearGradient(0, -D / 2, 0, D / 2); g.add_color_stop_rgb(0, .15, .17, .26); g.add_color_stop_rgb(.25, .92, .95, 1); g.add_color_stop_rgb(1, .08, .09, .16); ctx.set_source(g); rrect(ctx, u, -D / 2 - 6, w_, D + 12, 5); ctx.fill()
    z = D / 168; ctx.set_source_rgb(.62, .68, .84); ctx.rectangle(L * .80 - 17 * z, -D / 2 - 48 * z, 34 * z, 48 * z); ctx.fill(); ctx.set_source_rgb(.30, .34, .50); rrect(ctx, L * .80 - 23 * z, -D / 2 - 78 * z, 46 * z, 34 * z, 7 * z); ctx.fill()
    ctx.save(); ctx.translate(L + 4, 0); ctx.scale(.16, 1); ctx.arc(0, 0, D / 2, 0, PI2); ctx.restore(); ctx.set_source_rgb(*mix(hexc("#0A0F26"), hexc("#FFE9B8"), luz)); ctx.fill(); ctx.restore()
    X, Y = x + L * math.cos(rad(an)), y - L * math.sin(rad(an)); glow(ctx, X, Y, D * 1.7, ORO, .55 * luz)
def ocu(x, y, an, L, D): u, v = L * .80, -D / 2 - 78 * D / 168; c, s = math.cos(rad(an)), math.sin(rad(an)); return x + u * c + v * s, y - u * s + v * c      # posición del ocular
def base(ctx, x, y, s=1.0):
    """Caja de madera donde gira el tubo."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); g = cairo.LinearGradient(-100, 0, 110, 0); g.add_color_stop_rgb(0, .10, .10, .22); g.add_color_stop_rgb(.35, .30, .26, .36); g.add_color_stop_rgb(1, .05, .05, .12); ctx.set_source(g)
    poly(ctx, [(-105, 150), (-82, -40), (-38, -84), (38, -84), (82, -40), (105, 150)]); ctx.fill(); ctx.set_source_rgb(.72, .77, .92); ctx.arc(0, -22, 25, 0, PI2); ctx.fill(); ctx.set_source_rgb(.08, .09, .18); ctx.arc(0, -22, 11, 0, PI2); ctx.fill(); ctx.rectangle(-128, 146, 256, 20); ctx.fill(); ctx.restore()
def gente(ctx, x, y, s, inc=0.0, a=1.0):
    """Persona con chompa y gorro que se inclina hacia el ocular (a la derecha). Alto: 500·s."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.set_line_cap(1); ctx.set_line_join(1); B = 10 + inc * .5; hx, hy = 30 + inc * .9, -452
    def tr(P, lw, c): ctx.new_path(); [ctx.line_to(*p) for p in P]; ctx.set_line_width(lw); ctx.set_source_rgba(*hexc(c), a); ctx.stroke()
    def zap(X): rrect(ctx, X - 24, -26, 78, 28, 12); ctx.set_source_rgba(*hexc("#E8E3D8"), a); ctx.fill()
    tr([(40, -20), (30, -125), (6, -236)], 50, "#26305F"); zap(42); tr([(-28, -20), (-22, -125), (-6, -236)], 52, "#34417C"); zap(-28)
    tr([(B + 18, -374), (B + 74, -318), (B + 128, -352)], 32, "#9E3B2C")
    tr([(B + 14, -392), (hx - 8, hy + 30)], 32, "#B97A56")
    ctx.new_path(); ctx.move_to(-38, -222); ctx.curve_to(-46, -300, B - 58, -350, B - 44, -392); ctx.curve_to(B - 20, -420, B + 40, -420, B + 52, -384); ctx.curve_to(B + 50, -330, 44, -290, 42, -222); ctx.close_path()
    g = cairo.LinearGradient(-40, 0, 80, 0); g.add_color_stop_rgba(0, *hexc("#8E3226"), a); g.add_color_stop_rgba(.75, *hexc("#D9573F"), a); g.add_color_stop_rgba(1, *hexc("#FF8A63"), a); ctx.set_source(g); ctx.fill()
    ctx.new_path(); ctx.arc(hx, hy, 42, 0, PI2); ctx.set_source_rgba(*hexc("#CF8F68"), a); ctx.fill(); ctx.new_path(); ctx.arc(hx + 42, hy + 8, 9, 0, PI2); ctx.fill()
    ctx.new_path(); ctx.arc(hx - 8, hy + 2, 42, 1.75, 4.5); ctx.line_to(hx - 6, hy - 6); ctx.close_path(); ctx.set_source_rgba(*hexc("#2A1A1C"), a); ctx.fill()
    ctx.new_path(); ctx.arc(hx - 2, hy - 10, 46, math.pi * 1.02, math.pi * 1.98); ctx.close_path(); ctx.set_source_rgba(*hexc("#F2C14E"), a); ctx.fill(); rrect(ctx, hx - 50, hy - 24, 98, 20, 9); ctx.set_source_rgba(*hexc("#D79A2B"), a); ctx.fill(); ctx.new_path(); ctx.arc(hx - 4, hy - 60, 12, 0, PI2); ctx.set_source_rgba(*hexc("#FFF1D0"), a); ctx.fill()
    ctx.new_path(); ctx.arc(hx - 16, hy + 8, 8, 0, PI2); ctx.set_source_rgba(*hexc("#B97A56"), a); ctx.fill(); ctx.new_path(); ctx.arc(hx + 24, hy + 4, 4.5, 0, PI2); ctx.set_source_rgba(*hexc("#1A1420"), a); ctx.fill()
    tr([(B - 2, -368), (B + 34, -292), (B + 108, -318)], 34, "#C24A35"); ctx.new_path(); ctx.arc(B + 124, -324, 16, 0, PI2); ctx.set_source_rgba(*hexc("#CF8F68"), a); ctx.fill(); ctx.restore()
CERRO = [(-10, 1500), (220, 1545), (480, 1560), (760, 1548), (1090, 1480)]


# ---------- óptica: espejo parabólico (foco F), espejo plano a 45° (S) y ocular
F_, S_, HA, HT, LE, OJO = 900., 640., 165., 188., 352., 470.
class Cam:
    def __init__(s, k, loc, scr, an=-20): s.k, s.l, s.s, s.a = k, loc, scr, rad(an)
    def __call__(s, x, y): X, Y = (x - s.l[0]) * s.k, -(y - s.l[1]) * s.k; c, n = math.cos(s.a), math.sin(s.a); return s.s[0] + X * c - Y * n, s.s[1] + X * n + Y * c
    def aplica(s, ctx): ctx.translate(*s.s); ctx.rotate(s.a); ctx.scale(s.k, -s.k); ctx.translate(-s.l[0], -s.l[1])
XR = (-158, -128, -98, -68, 68, 98, 128, 158)
def camino(x0, modo, arriba=1500):
    y0 = x0 * x0 / (4 * F_); P = [(x0, arriba), (x0, y0)]
    if modo == 0: return P + [(0, F_)]
    u = (S_ + x0 - y0) / ((F_ - y0) + x0); X, Y = x0 * (1 - u), y0 + (F_ - y0) * u; P.append((X, Y))          # corte con el espejo plano y = S + x
    fx, fy = F_ - S_, S_; m = (fy - Y) / (fx - X); yl = fy + m * (LE - fx); return P + [(LE, yl), (OJO, yl)]       # pasa por el foco lateral y sale paralelo del ocular
def corte(ctx, C, sec=0.0, oc=0.0, luz=0.0):
    ctx.save(); C.aplica(ctx); g = cairo.LinearGradient(-HT, 0, HT, 0)
    for o, a in ((0, .30), (.25, .10), (.8, .05), (1, .24)): g.add_color_stop_rgba(o, .42, .55, 1, a)
    ctx.set_source(g); ctx.rectangle(-HT, -30, 2 * HT, 1010); ctx.fill()
    for x, y0, y1 in ((-HT - 12, -34, 980), (HT, -34, S_ - 44 * (oc > .01)), (HT, S_ + 44 * (oc > .01), 980)):       # paredes, con hueco para el ocular
        g = cairo.LinearGradient(x, 0, x + 12, 0); g.add_color_stop_rgb(0, .92, .95, 1); g.add_color_stop_rgb(1, .45, .53, .82); ctx.set_source(g); ctx.rectangle(x, y0, 12, y1 - y0); ctx.fill()
    ctx.set_source_rgb(*ORO); [(rrect(ctx, x, 968, 28, 26, 5), ctx.fill()) for x in (-HT - 20, HT - 8)]
    def esp(): ctx.new_path(); [ctx.line_to(x, x * x / (4 * F_)) for x in range(-176, 177, 8)]; ctx.line_to(176, -34); ctx.line_to(-176, -34); ctx.close_path()
    esp(); g = cairo.LinearGradient(0, -34, 0, 10); g.add_color_stop_rgb(0, .18, .42, .70); g.add_color_stop_rgb(1, .72, .95, 1); ctx.set_source(g); ctx.fill(); ctx.new_path(); [ctx.line_to(x, x * x / (4 * F_)) for x in range(-176, 177, 8)]; ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(6); ctx.stroke()
    if oc > .01:
        d = 130 * (1 - oc); ctx.set_source_rgba(.60, .67, .86, oc); ctx.rectangle(HT + 6 + d, S_ - 40, 108, 9); ctx.rectangle(HT + 6 + d, S_ + 31, 108, 9); ctx.fill(); ctx.set_source_rgba(.20, .24, .42, oc); ctx.rectangle(LE - 48 + d, S_ - 56, 72, 16); ctx.rectangle(LE - 48 + d, S_ + 40, 72, 16); ctx.fill()
        ctx.new_path(); ctx.arc(LE - 62 + d, S_, 74, -.56, .56); ctx.arc(LE + 62 + d, S_, 74, math.pi - .56, math.pi + .56); ctx.close_path(); ctx.set_source_rgba(.6, .92, 1, .75 * oc); ctx.fill_preserve(); ctx.set_source_rgba(1, 1, 1, oc); ctx.set_line_width(3); ctx.stroke()
    if sec > .01:
        ctx.save(); ctx.translate(-240 * (1 - sec) * .4, 240 * (1 - sec)); ctx.set_source_rgba(.5, .58, .8, sec); ctx.set_line_width(5); ctx.move_to(-8, S_ + 10); ctx.line_to(-8, S_ + 90); ctx.move_to(-HT, S_ + 90); ctx.line_to(HT, S_ + 90); ctx.stroke()
        poly(ctx, [(-64, S_ - 64), (64, S_ + 64), (50, S_ + 78), (-78, S_ - 50)]); ctx.set_source_rgba(.28, .52, .80, sec); ctx.fill(); ctx.move_to(-64, S_ - 64); ctx.line_to(64, S_ + 64); ctx.set_source_rgba(1, 1, 1, sec); ctx.set_line_width(7); ctx.stroke(); ctx.restore()
    ctx.restore()
def ojo_perfil(ctx, C, a):
    """Ojo de perfil que mira hacia el ocular."""
    if a <= .01: return
    ctx.save(); C.aplica(ctx); ctx.translate(OJO + 78 + 50 * (1 - a), S_); g = cairo.RadialGradient(-20, 22, 4, 0, 0, 76); g.add_color_stop_rgba(0, 1, 1, 1, a); g.add_color_stop_rgba(.7, .82, .87, .97, a); g.add_color_stop_rgba(1, .42, .50, .72, a); ctx.set_source(g); ctx.arc(0, 0, 70, 0, PI2); ctx.fill()
    ctx.save(); ctx.arc(0, 0, 70, 0, PI2); ctx.clip(); ctx.translate(-66, 0); ctx.scale(.42, 1); ctx.arc(0, 0, 40, 0, PI2); ctx.set_source_rgba(.52, .30, .10, a); ctx.fill(); ctx.arc(0, 0, 20, 0, PI2); ctx.set_source_rgba(.02, .02, .05, a); ctx.fill(); ctx.restore()
    ctx.new_path(); ctx.arc(-52, 0, 36, math.pi * .62, math.pi * 1.38); ctx.set_source_rgba(.75, .93, 1, .8 * a); ctx.set_line_width(4); ctx.stroke(); ctx.restore()


def saturno(ctx, x, y, k, a=1.0, bl=0.0):
    """Saturno con anillos, en una superficie propia para poder desenfocarlo."""
    n = 760; s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n); c = cairo.Context(s); c.translate(n / 2, n / 2); c.rotate(-.38); q_ = k * .62
    def anillos(atras):
        c.save(); c.rectangle(-n, -n if atras else 0, 2 * n, n); c.clip(); c.scale(1, .34)
        for r0, r1, col, al in ((150, 178, "#8D7A5C", .65), (180, 226, "#E9D6AC", .98), (234, 270, "#C9B184", .9)): c.new_path(); c.arc(0, 0, (r0 + r1) / 2 * q_, 0, PI2); c.set_line_width((r1 - r0) * q_); c.set_source_rgba(*hexc(col), al); c.stroke()
        c.restore()
    anillos(True); poner(c, SATB, 0, 0, .58 * q_); anillos(False); s.flush(); im = np.ndarray((n, n, 4), np.uint8, s.get_data())
    if bl > .4: im[:] = cv2.GaussianBlur(im, (0, 0), bl)
    s.mark_dirty(); poner(ctx, s, x, y, 1, a)


# ---------- 798 hexágonos del espejo de 39 m, a escala
PM = 800 / 39.; HA_ = .729 * PM
def _hex():
    P = []
    for i in range(-22, 23):
        for j in range(-26, 27): x, y = 1.5 * HA_ * i, math.sqrt(3) * HA_ * (j + (i % 2) / 2); P.append((math.hypot(x, y), x, y))
    return sorted(p for p in P if p[0] > 5.45 * PM)[:798]
HEX = _hex(); assert len(HEX) == 798
def espejote(ctx, x, y, T, g=1.0):
    for r, hx, hy in HEX:
        if r > g * 420: continue
        k = .5 + .5 * math.sin(hx * .011 + hy * .016 - T * 2.2); sh = .5 - hy / 900 + .10 * math.sin(hx * 7.1 + hy * 3.3); c = mix(hexc("#2A4C9E"), hexc("#BFE9FF"), sh); c = mix(c, hexc("#FFE3A0"), .65 * k ** 6)
        ctx.new_path(); [ctx.line_to(x + hx + (HA_ - 1.1) * math.cos(a_), y + hy + (HA_ - 1.1) * math.sin(a_)) for a_ in [i * math.pi / 3 for i in range(6)]]; ctx.close_path(); ctx.set_source_rgb(*c); ctx.fill()


RG = np.random.default_rng(17); LLU = [(RG.random(), RG.random(), RG.random()) for _ in range(90)]
def lluvia_luz(ctx, x, y, R, T, a, n=60, alto=620, hueco=0):
    """Partículas de luz que caen sobre un disco."""
    if a <= .01: return
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD); ctx.set_line_cap(1)
    for u, v, s in LLU[:n]:
        an = u * PI2; r = max(hueco, R * .94 * math.sqrt(v)); X, Y = x + r * math.cos(an), y + r * math.sin(an); f = (T * (.55 + .3 * s) + s * 7) % 1; k = (1 - f) ** 1.3; dx, dy = 260 * k, -alto * k
        ctx.set_source_rgba(*ORO, a * min(1, f * 4) * .75); ctx.set_line_width(4.5); ctx.move_to(X + dx, Y + dy); ctx.line_to(X + dx * .86, Y + dy * .86); ctx.stroke()
        if f > .86: q_ = (f - .86) / .14; ctx.set_source_rgba(1, .9, .6, a * .9 * (1 - q_)); ctx.set_line_width(3); ctx.new_path(); ctx.arc(X, Y, 4 + 14 * q_, 0, PI2); ctx.stroke()
    ctx.restore()


def ojo(ctx, x, y, s, rp, cierra=0.0):
    """Ojo de cerca: iris de 12 mm y pupila rp (mm de diámetro)."""
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); g = cairo.RadialGradient(0, 0, 120, 0, 0, 640); g.add_color_stop_rgba(0, .36, .22, .20, 1); g.add_color_stop_rgba(.6, .16, .10, .16, .9); g.add_color_stop_rgba(1, .03, .04, .10, 0); ctx.set_source(g); ctx.arc(0, 0, 640, 0, PI2); ctx.fill()
    def alm(): ctx.new_path(); ctx.move_to(-440, 40); ctx.curve_to(-270, -250, 190, -290, 440, -10); ctx.curve_to(250, 220, -210, 260, -440, 40); ctx.close_path()
    ctx.save(); alm(); ctx.clip(); g = cairo.RadialGradient(0, 0, 160, 0, 0, 440); g.add_color_stop_rgb(0, .93, .93, .97); g.add_color_stop_rgb(1, .50, .48, .62); ctx.set_source(g); ctx.paint(); R = 220; PX_ = R / 6; ctx.save(); poner(ctx, iris(R, rp / 2 * PX_), 0, -10); ctx.restore()
    for dx, dy, r, a in ((-66, -92, 26, .95), (-26, -120, 9, .8), (70, 74, 12, .35)): ctx.new_path(); ctx.arc(dx, dy, r, 0, PI2); ctx.set_source_rgba(.92, .97, 1, a); ctx.fill()
    g = cairo.LinearGradient(0, -250, 0, -40); g.add_color_stop_rgba(0, .02, .02, .08, .85); g.add_color_stop_rgba(1, .02, .02, .08, 0); ctx.set_source(g); ctx.paint(); ctx.restore()
    alm(); ctx.set_source_rgb(.05, .03, .08); ctx.set_line_width(13); ctx.stroke(); ctx.set_line_cap(1)
    for i in range(25):
        u = i / 24; v = 1 - u; X = -440 * v ** 3 + 3 * -270 * v * v * u + 3 * 190 * v * u * u + 440 * u ** 3; Y = 40 * v ** 3 + 3 * -250 * v * v * u + 3 * -290 * v * u * u - 10 * u ** 3; an = -math.pi / 2 + (u - .5) * 1.7; L = 62 + 26 * math.sin(u * math.pi); ctx.new_path(); ctx.move_to(X, Y); ctx.curve_to(X + L * .4 * math.cos(an), Y + L * .4 * math.sin(an), X + L * .8 * math.cos(an), Y + L * .8 * math.sin(an), X + L * math.cos(an + .25 * (u - .5)), Y + L * math.sin(an) - 14); ctx.set_line_width(7); ctx.stroke()
    ctx.new_path(); ctx.move_to(-430, -90); ctx.curve_to(-250, -345, 210, -375, 430, -130); ctx.set_source_rgba(.05, .03, .08, .55); ctx.set_line_width(9); ctx.stroke(); ctx.restore()


def ocular(ctx, x, y, R, dentro):
    """Vista por el ocular: círculo con borde oscuro."""
    ctx.save(); ctx.new_path(); ctx.arc(x, y, R, 0, PI2); ctx.clip(); ctx.set_source_rgb(.012, .02, .055); ctx.paint(); dentro(); g = cairo.RadialGradient(x, y, R * .72, x, y, R); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, .02, .85); ctx.set_source(g); ctx.paint(); ctx.restore()
    for r, w_, c, a in ((R + 9, 22, hexc("#10162F"), 1), (R + 20, 4, CIAN, .8)): ctx.new_path(); ctx.arc(x, y, r, 0, PI2); ctx.set_source_rgba(*c, a); ctx.set_line_width(w_); ctx.stroke()


G_ = dict(x=430, y=1452, an=58, L=640, D=168)          # telescopio del gancho y del cierre
def apunta(ctx, T, luz, ang=None, haz=1.0):
    x, y, an, L, D = (G_[k] for k in ("x", "y", "an", "L", "D")); c, s = math.cos(rad(an)), math.sin(rad(an)); ex, ey = x + L * c, y - L * s
    for i in range(7):
        o = (i / 6 - .5) * D * .86; X, Y = ex + o * s, ey + o * c; P = [(X + 1100 * c, Y - 1100 * s), (X, Y)]; rayo(ctx, P, haz * (.75 + .25 * math.sin(T * 5 + i))); [foton(ctx, P, (T * .55 + i * .37 + j * .5) % 1, haz) for j in (0, 1)]
    tubo(ctx, x, y, an, L, D, luz); base(ctx, x + 105, y - 45, 1.0)


def scene(ctx, sc, p, t, w, T):
    q = lambda word, d=.45, off=-.1: ease((t - w(word) - off) / d); q0 = lambda s, d=.45: ease((t - s) / d)
    if sc == "hook":            # completo desde el cuadro 0
        k = q("junta", .7, -.4); fondo(ctx, SKY1, T, 30 * p, 0, 1.02 + .04 * p); cerro(ctx, [(-10, 1400), (300, 1330), (620, 1420), (1090, 1300)], hexc("#070C22"), .5); cerro(ctx, CERRO)
        apunta(ctx, T, .45 + .55 * k, haz=.55 + .75 * k); ex, ey = ocu(**{a: G_[a] for a in ("x", "y", "an", "L", "D")}); gente(ctx, ex - 152, 1558, 1.19, 62); glow(ctx, ex, ey, 130, ORO, .7 * k)
        a = 1 - ease((t - w("junta") + .75) / .35); z = lerp(.42, 1.05, ease(t / (w("acerca") + .2)))
        if a > .01: ctx.save(); ctx.translate(842, 1330); ctx.scale(a, a); ocular(ctx, 0, 0, 165, lambda: poner(ctx, LUN, 20 * z, 30 * z, z)); ctx.restore()
    elif sc == "pupil":
        m = q("espejo", .7, -.35); fondo(ctx, SKY0, T, 0, 0, 1.0, 1)
        if m < .99: rp = lerp(3, 7, ease((t - w("abre") + .15) / 1.1)); ojo(ctx, 540, 1060, lerp(1.08, .1, m), rp) if m < .5 else None
        if m > .01:
            R = 370 * m; x, y = 540, 1130; glow(ctx, x, y, R * 1.7, CIAN, .22 * m); g = cairo.LinearGradient(x - R, y - R, x + R, y + R)
            for o, c in ((0, "#E9FBFF"), (.3, "#6FA9DE"), (.55, "#1E3C82"), (.8, "#4E86C8"), (1, "#C9F1FF")): g.add_color_stop_rgb(o, *hexc(c))
            ctx.new_path(); ctx.arc(x, y, R, 0, PI2); ctx.set_source(g); ctx.fill_preserve(); ctx.save(); ctx.clip(); poner(ctx, CUM, x, y, 1.0, .35, 0, True); ctx.restore(); ctx.new_path(); ctx.arc(x, y, R, 0, PI2); ctx.set_source_rgb(.93, .98, 1); ctx.set_line_width(9); ctx.stroke()
            lluvia_luz(ctx, x, y, R, T, m, 80); X, Y = 215, 1600; ctx.new_path(); ctx.arc(X, Y, 13, 0, PI2); ctx.set_source_rgb(0, 0, 0); ctx.fill_preserve(); ctx.set_source_rgba(*ORO, m); ctx.set_line_width(5); ctx.stroke(); glow(ctx, X, Y, 70, ORO, .35 * m)
    elif sc == "faint":
        fondo(ctx, SKY0, T, 0, 0, 1.0, .75); cerro(ctx, [(-10, 1640), (300, 1600), (700, 1650), (1090, 1590)]); g = q("aparecen", .9, -.35); b = ease((t - w("aparecen")) / 2.6)
        if g > .01: ocular(ctx, 540, 1080, 420 * g, lambda: (poner(ctx, CUM, 540, 1080, .95 + .10 * p, .25 + .75 * b, .1 * p, True), [glow(ctx, 540 + 330 * math.cos(i * 2.4) * math.sqrt(i / 14), 1080 + 330 * math.sin(i * 2.4) * math.sqrt(i / 14), 34, BLA, .6 * b * max(0, math.sin(T * 2.2 + i * 1.9))) for i in range(14)]))
    elif sc in ("path", "side"):
        fondo(ctx, SKY1, T, -60, 60, 1.05, .55); an = -20
        if sc == "path": z = ease((t - w("entra")) / 3.2); C = Cam(1.0, (0, 0), (655, 1590), an); se = oc = 0
        else: z = ease((t - w("lado") - .15) / 1.0); C = Cam(lerp(1.0, 1.5, z), (lerp(0, 250, z), lerp(0, 560, z)), (lerp(655, 540, z), lerp(1590, 1130, z)), an); se = q("espejito", .6, -.35); oc = q("lente", .6, -.4)
        d = ease((t - w("desvía") + .25) / .5) if sc == "side" else 0
        for i, x0 in enumerate(XR):
            if sc == "path": P = [C(*u) for u in camino(x0, 0)]; pr = ease((t - w("entra") + .1) / (w("rebotan") + .9 - w("entra"))) if t > w("entra") - .1 else 0; rayo(ctx, P, 1, pr)
            else:
                P0, P1 = [C(*u) for u in camino(x0, 0, 1500)], [C(*u) for u in camino(x0, 1, 1500)]; P1b = P1[:-2] + [C(F_ - S_, S_)] if oc < .5 else P1; rayo(ctx, P0, 1 - d); rayo(ctx, P1b, d); P = P0 if d < .5 else P1b; pr = 1
            if pr > .98: [foton(ctx, P, (T * .42 + j / 3 + i * .11) % 1, .9) for j in range(3)]
        corte(ctx, C, se, oc)
        if sc == "path": f = C(0, F_); k = q("punto", .4, -.5); glow(ctx, *f, 60 + 150 * k + 12 * math.sin(T * 6), ORO, .9 * ease((t - w("rebotan") - .5) / .5))
        else: f0, f1 = C(0, F_), C(F_ - S_, S_); f = f0 if d < .5 else f1; glow(ctx, *f, 95 + 10 * math.sin(T * 6), ORO, .85); ojo_perfil(ctx, C, q("lente", .6, .2))
    elif sc == "power":
        fondo(ctx, SKY0, T, 0, 0, 1.0, .45); k = ease((t - w("aumento") + .15) / 3.4); ocular(ctx, 540, 1040, 400, lambda: (poner(ctx, CUM, 540, 1040, 1 + 1.5 * k, .22 * (1 - k)), saturno(ctx, 540 + 5 * k * math.sin(T * 9), 1040 + 5 * k * math.cos(T * 11), lerp(.62, 1.95, k), lerp(1.0, .36, k), 7.5 * k)))
        x0, x1, y = 190, 890, 1590; ctx.set_line_cap(1); ctx.set_source_rgba(.5, .6, .9, .4); ctx.set_line_width(14); ctx.move_to(x0, y); ctx.line_to(x1, y); ctx.stroke(); X = lerp(x0 + 40, x1, k); g = cairo.LinearGradient(x0, 0, x1, 0); g.add_color_stop_rgb(0, *ORO); g.add_color_stop_rgb(1, *ROJO); ctx.set_source(g); ctx.move_to(x0, y); ctx.line_to(X, y); ctx.stroke(); ctx.new_path(); ctx.arc(X, y, 25, 0, PI2); ctx.set_source_rgb(1, 1, 1); ctx.fill()
    elif sc == "galileo":
        fondo(ctx, SKY1, T, 60, -40, 1.05, .8); jx, jy = 540, 900; glow(ctx, jx, jy, 330, hexc("#E8B98A"), .25); poner(ctx, JUP, jx, jy, .37)
        for i, (d, r, c, v) in enumerate(LUNAS): a = ease((t - w("cuatro") + .1 - i * .22) / .35); mx = jx + d; my = jy + d * -.16; ctx.new_path(); ctx.arc(mx, my, r * a, 0, PI2); ctx.set_source_rgba(*hexc(c), a); ctx.fill(); glow(ctx, mx, my, 62, hexc(c), .6 * a)
        cerro(ctx, [(-10, 1620), (300, 1590), (700, 1630), (1090, 1570)]); bx_, by_, an = 330, 1470, 40; L = 560; c, s = math.cos(rad(an)), math.sin(rad(an)); X, Y = bx_ + L * c, by_ - L * s
        for i in range(3): o = (i - 1) * 15; P = [(jx + 60 + i * 20, jy + 120), (X + o * s, Y + o * c)]; rayo(ctx, P, .5); foton(ctx, P, (T * .7 + i / 3) % 1, .8, 5)
        px, py = bx_ + 250 * c, by_ - 250 * s; ctx.set_source_rgb(*hexc("#5A3A1E")); ctx.set_line_width(20); ctx.set_line_cap(1); [(ctx.move_to(px, py), ctx.line_to(px + dx, 1612), ctx.stroke()) for dx in (-120, 105, 10)]
        ctx.save(); ctx.translate(bx_, by_); ctx.rotate(-rad(an))
        for u, l, d, c0, c1 in ((0, 330, 46, "#8A3B22", "#D98A54"), (300, 260, 58, "#6A3218", "#C47A45")):
            g = cairo.LinearGradient(0, -d / 2, 0, d / 2); g.add_color_stop_rgb(0, *hexc(c0)); g.add_color_stop_rgb(.3, *hexc(c1)); g.add_color_stop_rgb(1, .16, .07, .04); ctx.set_source(g); ctx.rectangle(u, -d / 2, l, d); ctx.fill()
        for u, d in ((-12, 52), (296, 66), (330, 64), (548, 68)): g = cairo.LinearGradient(0, -d / 2, 0, d / 2); g.add_color_stop_rgb(0, .65, .42, .10); g.add_color_stop_rgb(.3, 1, .88, .5); g.add_color_stop_rgb(1, .3, .17, .05); ctx.set_source(g); rrect(ctx, u, -d / 2, 18, d, 4); ctx.fill()
        ctx.restore()
    elif sc == "elt":
        fondo(ctx, SKY1, T, 40, -60, 1.05); cerro(ctx, [(-10, 1400), (200, 1330), (420, 1390), (700, 1310), (900, 1370), (1090, 1290)], hexc("#0A0E26"), .5); x, y = 540, 1090; g = q("treinta", 1.0, -.7); k = q("cien", .8, -.3); glow(ctx, x, y, 760, ORO, .10 + .22 * k)
        ctx.new_path(); ctx.arc(x, 1180, 505, math.pi, 0); ctx.line_to(1045, 1560); ctx.line_to(35, 1560); ctx.close_path(); gr = cairo.LinearGradient(35, 0, 1045, 0); [gr.add_color_stop_rgb(o, *hexc(c)) for o, c in ((0, "#39477A"), (.12, "#1B2550"), (.5, "#070B1E"), (.88, "#1B2550"), (1, "#39477A"))]; ctx.set_source(gr); ctx.fill_preserve(); ctx.set_source_rgba(*CIAN, .55); ctx.set_line_width(5); ctx.stroke()
        ctx.set_source_rgb(.25, .32, .58); ctx.set_line_width(12); [(ctx.move_to(x + a, y + b), ctx.line_to(x + c_, 1560), ctx.stroke()) for a, b, c_ in ((-300, 270, -210), (300, 270, 210), (-120, 380, -210), (120, 380, 210), (-120, 380, 0), (120, 380, 0))]
        espejote(ctx, x, y, T, .12 + .88 * ease((t + .3) / 1.0)); lluvia_luz(ctx, x, y, 400, T, .35 + .65 * k, 90, 760, 150); ctx.set_source_rgb(*hexc("#02030A")); ctx.rectangle(0, 1556, W, 400); ctx.fill(); s = 1.7 * PM / 500; gente(ctx, 962, 1556, s * 1.0, 0); glow(ctx, 962, 1540, 60, ORO, .55)
    elif sc == "old":
        fondo(ctx, SKY0, T, 0, 0, 1.05, .8); poner(ctx, GAL, 540, 880, 1.12 + .10 * p, 1, -.55 + .05 * p, True); cerro(ctx, [(-10, 1640), (260, 1600), (540, 1618), (800, 1605), (1090, 1650)]); P = [(540, 880), (352, 1478)]
        g = ease((t - w("andrómeda") + .2) / max(1., w("años") - w("andrómeda") + .3)); rayo(ctx, P, .55, g); foton(ctx, P, min(.995, g), 1, 13); tubo(ctx, 296, 1598, 62, 135, 38, .8 * (g > .97), "#1B2A5C", "#8FA6E6"); base(ctx, 318, 1585, .22); gente(ctx, 243, 1612, .27, 50)
        if g > .97: glow(ctx, 352, 1478, 150, ORO, .7)
    elif sc == "sun":
        fondo(ctx, SKY0, T, 0, 0, 1.0, .25); x, y, r = 770, 760, 150
        for R, c, a in ((1100, "#FF6A1A", .5), (460, "#FFA02C", .7), (250, "#FFD27A", .8)): glow(ctx, x, y, R * (1 + .02 * math.sin(T * 4)), hexc(c), a)
        g = cairo.RadialGradient(x, y, 20, x, y, r); g.add_color_stop_rgb(0, 1, .90, .58); g.add_color_stop_rgb(.7, 1, .76, .30); g.add_color_stop_rgb(1, 1, .50, .10); ctx.new_path(); ctx.arc(x, y, r, 0, PI2); ctx.set_source(g); ctx.fill(); cerro(ctx, [(-10, 1620), (300, 1590), (700, 1625), (1090, 1580)], hexc("#0A0408"), .1); bx_, by_, an, L, D = 250, 1500, 52, 520, 140; c, s = math.cos(rad(an)), math.sin(rad(an)); ex, ey = bx_ + L * c, by_ - L * s
        for i in range(5): o = (i / 4 - .5) * D * .8; P = [(x - 60 + o * .4, y + 90 + o * .3), (ex + o * s, ey + o * c)]; rayo(ctx, P, 1, 1, AMB, 1.5); foton(ctx, P, (T * 1.1 + i * .21) % 1, 1, 9, AMB)
        tubo(ctx, bx_, by_, an, L, D, 1.0); base(ctx, bx_ + 95, by_ - 35, .95); qx, qy = ocu(bx_, by_, an, L, D); k = q("daña", .4, -.15); u = (.6 + .4 * math.sin(T * 14)); rayo(ctx, [(qx, qy), (qx - 150 * s, qy - 150 * c)], 1, 1, ROJO, 2.2); glow(ctx, qx - 60 * s, qy - 60 * c, 170 + 240 * k * u, ROJO, .75)
        a = q("nunca", .35, -.1)
        if a > .01:
            X, Y, R = 800, 1300, 170 * (1.35 - .35 * a); ctx.new_path(); ctx.arc(X, Y, R, 0, PI2); ctx.set_source_rgba(.03, .02, .05, .82 * a); ctx.fill(); ctx.save(); ctx.translate(X, Y + 5); ctx.scale(R / 178, R / 178); ctx.new_path(); ctx.move_to(-108, 0); ctx.curve_to(-55, -78, 55, -78, 108, 0); ctx.curve_to(55, 78, -55, 78, -108, 0); ctx.close_path(); ctx.set_source_rgba(1, 1, 1, a); ctx.fill(); ctx.arc(0, 0, 45, 0, PI2); ctx.set_source_rgba(.45, .25, .10, a); ctx.fill(); ctx.arc(0, 0, 21, 0, PI2); ctx.set_source_rgba(0, 0, 0, a); ctx.fill(); ctx.restore()
            ctx.set_source_rgba(*ROJO, a); ctx.set_line_width(30); ctx.new_path(); ctx.arc(X, Y, R, 0, PI2); ctx.stroke(); ctx.move_to(X - R * .7, Y - R * .7); ctx.line_to(X + R * .7, Y + R * .7); ctx.stroke()
    elif sc == "cta":
        fondo(ctx, SKY1, T, -30 * p, 0, 1.06 - .04 * p); cerro(ctx, [(-10, 1500), (300, 1450), (620, 1510), (1090, 1430)], hexc("#070C22"), .5); cerro(ctx, [(-10, 1620), (300, 1600), (700, 1640), (1090, 1590)])
        tubo(ctx, 500, 1580, 64, 250, 66, .7); base(ctx, 540, 1562, .40); ex, ey = ocu(500, 1580, 64, 250, 66); gente(ctx, ex - 82, 1622, .52, 60)
        for i, (x, y, wd) in enumerate(CT):
            a = ease((t - w("telescopio") - i * .3) / .45); b = 5 * math.sin(T * 1.6 + i * 2)
            if a > .01: ctx.save(); ctx.translate(x, y + b); ctx.scale(a, a); ocular(ctx, 0, 0, 142, (lambda: poner(ctx, LUN, 0, 0, .36), lambda: saturno(ctx, 0, 0, .70), lambda: poner(ctx, GAL, 0, 0, .42, 1, -.55, True))[i]); ctx.restore()


LUNAS = ((-215, 11, "#FFE08A", "ÍO"), (290, 10, "#E8F1FF", "EUROPA"), (-385, 14, "#CFC4B4", "GANÍMEDES"), (430, 13, "#A9A6A0", "CALISTO")); CT = ((205, 925, "LUNA"), (540, 1010, "SATURNO"), (875, 925, "ANDRÓMEDA"))
mil = lambda v: f"{int(v):,}".replace(",", ".")


def over(ctx, sc, t, w, T):
    q = lambda word, d=.35, off=-.1: ease((t - w(word) - off) / d); q0 = lambda s, d=.35: ease((t - s) / d)
    if sc == "hook":
        k = ease((t - w("junta") + .4) / .22); txt(ctx, 540, 522, "NO GANA EL QUE", 104, BLA, 1 - k); txt(ctx, 540, 676, "MÁS ACERCA", 140, ORO, 1 - k); txt(ctx, 540, 515, "GANA EL QUE JUNTA", 92, BLA, ease((t - w("junta") + .25) / .22)); txt(ctx, 540, 702, "MÁS LUZ", 170, ORO, ease((t - w("junta") - .02) / .25))
        a = 1 - ease((t - w("junta") + .75) / .35); txt(ctx, 842, 1572, "×" + str(int(lerp(120, 300, ease(t / (w("acerca") + .2))) // 10 * 10)), 74, BLA, a)
    elif sc == "pupil":
        m = q("espejo", .4, -.35); a = q("siete") * (1 - m); txt(ctx, 540, 560, "TU OJO DE NOCHE", 88, BLA, q0(.35) * (1 - m))
        if a > .01: y = 1052; h = 139; ctx.set_source_rgba(*ORO, a); ctx.set_line_width(6); ctx.move_to(540 - h, y); ctx.line_to(540 + h, y); [(ctx.move_to(540 + d * h, y - 24), ctx.line_to(540 + d * h, y + 24)) for d in (-1, 1)]; ctx.stroke(); txt(ctx, 540, 1470, "7 mm", 170, ORO, a); nota(ctx, 540, 1540, "de pupila, aproximadamente", 44, BLA, a)
        k = q("veinte", .4, -.2); txt(ctx, 540, 545, "ESPEJO DE 20 cm", 96, BLA, k); guia(ctx, 330, 1600, 238, 1600, k, ORO); nota(ctx, 510, 1615, "tu pupila, a escala", 42, ORO, k); b = q("ochocientas", .4, -.15)
        if b > .01: txt(ctx, 540, 1150, "×" + str(int(lerp(1, 800, ease((t - w("ochocientas") + .1) / .7)))), 230, ORO, b); txt(ctx, 540, 1245, "MÁS LUZ", 88, BLA, b)
    elif sc == "faint": g = q("aparecen", .4, -.1); txt(ctx, 540, 545, "CON TELESCOPIO", 92, BLA, g); txt(ctx, 540, 1625, "SIEMPRE ESTUVIERON AHÍ", 74, ORO, q("siempre"))
    elif sc == "path":
        C = Cam(1.0, (0, 0), (655, 1590), -20); txt(ctx, 540, 545, "ASÍ JUNTA LA LUZ", 92, BLA, q0(.4)); a = q("espejo", .4, -.1); guia(ctx, 330, 1560, *C(-150, 6), a, CIAN); txt(ctx, 225, 1555, "ESPEJO", 56, CIAN, a); txt(ctx, 225, 1615, "CURVO", 56, CIAN, a); b = q("punto", .4, -.45); f = C(0, F_); guia(ctx, 660, 800, f[0] + 14, f[1] + 4, b, ORO); txt(ctx, 815, 795, "UN MISMO", 56, ORO, b); txt(ctx, 815, 855, "PUNTO", 56, ORO, b)
    elif sc == "side":
        z = ease((t - w("lado") - .15) / 1.0); C = Cam(lerp(1.0, 1.5, z), (lerp(0, 250, z), lerp(0, 560, z)), (lerp(655, 540, z), lerp(1590, 1130, z)), -20); a = q("espejito", .4); s = C(-50, S_ - 50); guia(ctx, 235, lerp(1310, 1420, z), *s, a, CIAN); txt(ctx, 220, lerp(1375, 1485, z), "ESPEJITO", 58, CIAN, a)
        b = q("lente", .4, .1); l = C(LE, S_ - 40); guia(ctx, 760, 1290, *l, b, BLA); txt(ctx, 765, 1350, "LENTE: AGRANDA", 54, BLA, b, 520); e = C(OJO + 78, S_ + 78); txt(ctx, 850, 700, "TU OJO", 60, ORO, q("ojo", .4, -.3)); txt(ctx, 540, 545, "LA SACA POR UN LADO", 86, BLA, q0(.4))
    elif sc == "power":
        k = ease((t - w("aumento") + .15) / 3.4); txt(ctx, 540, 545, "¿MÁS AUMENTO?", 110, BLA, q0(.2) * (1 - q("imagen", .3, -.3))); txt(ctx, 540, 545, "MISMA LUZ, MÁS REPARTIDA", 84, ORO, q("imagen", .35, 0)); txt(ctx, lerp(230, 850, k), 1545, "×" + str(int(lerp(50, 600, k) // 10 * 10)), 70, BLA, q0(.3)); b = q("oscura", .35); txt(ctx, 540, 1690, "MÁS OSCURA Y BORROSA", 66, ROJO, b)
    elif sc == "galileo":
        txt(ctx, 540, 545, "GALILEO, 1610", 108, BLA, q0(.3)); a = q("veinte"); txt(ctx, 790, 1400, "×20", 170, ORO, a); nota(ctx, 790, 1465, "y nada más", 48, BLA, a)
        for i, (d, r, c, n) in enumerate(LUNAS): nota(ctx, min(975, max(130, 540 + d)), 900 - .16 * d + (62 if i in (0, 1) else -40), n, 34, BLA, ease((t - w("cuatro") - i * .22) / .35))
        txt(ctx, 540, 1690, "4 LUNAS DE JÚPITER", 76, ORO, q("lunas"))
    elif sc == "elt":
        k = q("juntará", .3, -.2); txt(ctx, 540, 545, "CHILE, EN CONSTRUCCIÓN", 72, BLA, q0(.3) * (1 - k)); a = q("treinta", .4, -.1); txt(ctx, 540, 645, "ESPEJO DE 39 m", 92, ORO, a * (1 - k)); txt(ctx, 540, 545, "100.000.000", 142, ORO, q("cien")); txt(ctx, 540, 625, "DE VECES MÁS LUZ QUE TU OJO", 56, BLA, q("millones")); nota(ctx, 962, 1622, "tú", 46, ORO, q0(.7)); nota(ctx, 400, 1632, "espejo de 798 piezas, a escala", 42, BLA, q("espejo"))
    elif sc == "old":
        g = ease((t - w("andrómeda") + .2) / max(1., w("años") - w("andrómeda") + .3)); txt(ctx, 540, 545, "ESA LUZ ES VIEJA", 100, BLA, q0(.3)); a = q("andrómeda"); nota(ctx, 800, 1150, "galaxia Andrómeda", 44, CIAN, a); b = q("dos", .4, -.5)
        if t > w("dos") - .7: txt(ctx, 690, 1420, mil(2500000 * g // 10000 * 10000), 116, ORO, b, 700); txt(ctx, 690, 1505, "AÑOS DE VIAJE", 66, BLA, b)
    elif sc == "sun":
        k = q("daña", .3, -.2); txt(ctx, 540, 535, "NUNCA AL SOL", 118, BLA, q("nunca") * (1 - k)); txt(ctx, 540, 535, "DAÑO AL INSTANTE", 100, ROJO, q("daña", .35, .1)); a = q("filtro"); txt(ctx, 745, 1560, "SIN FILTRO SOLAR", 54, BLA, a, 620); nota(ctx, 540, 1690, "El filtro va delante del tubo, no en el ocular", 40, ORO, q("solar", .4, .1))
    elif sc == "cta":
        txt(ctx, 540, 560, "¿QUÉ MIRARÍAS", 118, BLA, q0(.3)); txt(ctx, 540, 700, "PRIMERO?", 150, ORO, q0(.5))
        for i, (x, y, n) in enumerate(CT): txt(ctx, x, y + 222 + 5 * math.sin(T * 1.6 + i * 2), n, 48, BLA, ease((t - w("telescopio") - i * .3 - .1) / .4), 320)


# ---------- resplandor, viñeta y grano fino
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32); _v = np.clip(1.06 - .42 * (((_xx / W - .5) * 1.5) ** 2 + ((_yy / H - .5) * 1.55) ** 2), 0, 1); VIN = cv2.merge([(_v * 255).astype(np.uint8)] * 3)
_gg = np.random.default_rng(6); GRA = [_gg.integers(0, 9, (H, W, 3), dtype=np.uint8) for _ in range(3)]
def post(fr, T):
    f = fr[:, :, :3].copy(); s = cv2.resize(f, (W // 6, H // 6), interpolation=cv2.INTER_AREA).astype(np.float32); m = np.clip((s.max(2, keepdims=True) - 105) / 150, 0, 1); s = s * m; b = .55 * cv2.GaussianBlur(s, (0, 0), 3) + .55 * cv2.GaussianBlur(s, (0, 0), 11)
    f = cv2.add(f, cv2.resize(np.clip(b * .62, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)); f = cv2.multiply(f, VIN, scale=1 / 255); f = cv2.subtract(cv2.add(f, GRA[int(T * 15) % 3]), 4)
    return np.dstack([f, np.zeros((H, W), np.uint8)]).copy()
N.scene, N.OVER, N.POST = scene, over, post
if __name__ == "__main__": N.main()
