#!/usr/bin/env python3
"""¿Cuándo estamos más cerca del Sol? (perihelio). Tiza de colores en pizarra: trazos que se dibujan solos, polvo de tiza y borrador.
Letras: Cabin Sketch y Patrick Hand (licencia OFL, en estilos/fuentes). Mapa: Natural Earth 110m (dominio público)."""
import sys, math, os, json, shutil, subprocess
sys.path.insert(0, os.path.dirname(__file__))
_R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); _F = os.path.expanduser("~/.fonts")
for _f in ("CabinSketch-Bold.ttf", "PatrickHand-Regular.ttf"):
    if not os.path.exists(f"{_F}/{_f}"): os.makedirs(_F, exist_ok=True); shutil.copy(f"{_R}/estilos/fuentes/{_f}", _F); subprocess.run(["fc-cache", "-f", _F])
import numpy as np, cv2, cairocffi as cairo
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/perihelio.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "night", "orbit", "dist", "ask", "tilt", "lamp", "north", "ecu", "speed", "cta"]
N.MUSIC_SEED = 127; N.MOOD = "vals"; N.HITS = [("night", "perihelio"), ("tilt", "inclinación")]
N.ENERGY = dict(hook=2, night=1, orbit=2, dist=2, ask=0, tilt=3, lamp=1, north=2, ecu=2, speed=3, cta=2)
BLA, AMA, NAR, CEL, VER, ROS, GRI = map(hexc, ("#F6F3E8", "#FFD84D", "#FF9F55", "#7CCBFF", "#8EE08A", "#FF9DB5", "#9DB0A8"))
rad = math.radians; EJE = 23.4


# ---------- tiza
def ft(ctx, size, bold=True): ctx.select_font_face("Cabin Sketch" if bold else "Patrick Hand", 0, 1 if bold else 0); ctx.set_font_size(size)
def largo(ctx):
    L = 0; a = None; ini = None
    for k, q in ctx.copy_path_flat():
        if k == 0: a = ini = q
        elif k == 1: L += math.hypot(q[0] - a[0], q[1] - a[1]); a = q
        elif ini: L += math.hypot(ini[0] - a[0], ini[1] - a[1]); a = ini
    return L
def tiza(ctx, path, col=BLA, lw=9, a=1.0, prog=1.0, dash=None):
    """Trazo de tiza; prog 0..1 = cuánto se ha dibujado."""
    if a <= .01 or prog <= .005: return
    ctx.save(); ctx.set_line_cap(1); ctx.set_line_join(1); ctx.new_path(); path()
    if dash: ctx.set_dash(dash)
    elif prog < .995: L = largo(ctx); ctx.set_dash([L * prog, L * 2 + 10])
    ctx.set_source_rgba(*col, .28 * a); ctx.set_line_width(lw * 1.7); ctx.stroke_preserve(); ctx.set_source_rgba(*col, .95 * a); ctx.set_line_width(lw); ctx.stroke(); ctx.restore()
def borra(ctx, path): ctx.new_path(); path(); ctx.set_source_rgb(0, 0, 0); ctx.fill()
def raya(ctx, path, col, sp=17, ang=-.8, lw=8, a=.75, base=.22):
    """Relleno de tiza: mancha suave y rayas."""
    if a <= .01: return
    ctx.save(); ctx.new_path(); path(); ctx.clip_preserve(); x0, y0, x1, y1 = ctx.path_extents(); ctx.set_source_rgba(*col, base * min(1, a * 1.3)); ctx.fill()
    ctx.translate((x0 + x1) / 2, (y0 + y1) / 2); ctx.rotate(ang); R = math.hypot(x1 - x0, y1 - y0) / 2; ctx.set_line_width(lw); ctx.set_source_rgba(*col, a); n = int(R / sp) + 1
    for i in range(-n, n + 1): ctx.move_to(-R, i * sp + 3 * math.sin(i * 2.1)); ctx.line_to(R, i * sp + 3 * math.sin(i * 3.7))
    ctx.stroke(); ctx.restore()
def circ(ctx, x, y, r, r2=None):
    def p(): ctx.save(); ctx.translate(x, y); ctx.scale(1, (r2 or r) / r); ctx.new_sub_path(); ctx.arc(0, 0, r, -.4, PI2 - .4); ctx.close_path(); ctx.restore()
    return p
def seg(ctx, *P): return lambda: [(ctx.move_to if i == 0 else ctx.line_to)(*p) for i, p in enumerate(P)]
def tit(ctx, x, y, t, size=90, col=BLA, a=1.0, mx=960, bold=True, rot=0.0):
    """Letrero de tiza centrado en (x, y = línea base); a = aparición."""
    if a <= .01: return
    ft(ctx, size, bold); w = ctx.text_extents(t)[4]
    if w > mx: size *= mx / w; ft(ctx, size, bold); w = ctx.text_extents(t)[4]
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.rectangle(-w / 2 - 20, -size * 1.2, (w + 40) * min(1, a), size * 1.7); ctx.clip()       # se escribe de izquierda a derecha
    ctx.move_to(-w / 2, 0); ctx.text_path(t); ctx.set_source_rgb(*col); ctx.fill_preserve(); ctx.set_line_width(size * (.03 if bold else .06)); ctx.set_line_join(1); ctx.stroke(); ctx.restore()
def nota(ctx, x, y, t, size=54, col=BLA, a=1.0, mx=960): tit(ctx, x, y, t, size, col, a, mx, False)
def flecha(ctx, x, y, x2, y2, col=AMA, lw=10, a=1.0, prog=1.0, h=30):
    if a <= .01 or prog <= .01: return
    X, Y = lerp(x, x2, prog), lerp(y, y2, prog); an = math.atan2(y2 - y, x2 - x); tiza(ctx, seg(ctx, (x, y), (X, Y)), col, lw, a)
    tiza(ctx, seg(ctx, (X - h * math.cos(an - .55), Y - h * math.sin(an - .55)), (X, Y), (X - h * math.cos(an + .55), Y - h * math.sin(an + .55))), col, lw, a)


# ---------- dibujos
def sol(ctx, x, y, R, T, a=1.0, cara=False, prog=1.0):
    if a <= .01: return
    borra(ctx, circ(ctx, x, y, R)); raya(ctx, circ(ctx, x, y, R), AMA, R * .16, -.8, R * .085, .85 * a, .4); tiza(ctx, circ(ctx, x, y, R), AMA, max(6, R * .08), a, prog)
    for i in range(16):
        an = i * PI2 / 16 + T * .12; k = 1.55 if i % 2 else 1.8; k += .05 * math.sin(T * 3 + i)
        tiza(ctx, seg(ctx, (x + R * 1.24 * math.cos(an), y + R * 1.24 * math.sin(an)), (x + R * k * math.cos(an), y + R * k * math.sin(an))), NAR if i % 2 else AMA, max(5, R * .075), a, prog)
    if cara:
        for s in (-1, 1): borra(ctx, circ(ctx, x + s * R * .32, y - R * .12, R * .13))
        ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(R * .1); ctx.set_line_cap(1); ctx.new_path(); ctx.arc(x, y + R * .08, R * .42, .35, math.pi - .35); ctx.stroke()


_M = np.zeros((1024, 2048), np.uint8)
for _P in json.load(open(ROOT + "/estilos/tierra-110m.json")):
    if np.ptp([q[0] for q in _P]) > 300 and np.ptp([q[1] for q in _P]) < 6: continue
    cv2.fillPoly(_M, [np.array([((lo + 180) / 360 * 2047, (90 - la) / 180 * 1023) for lo, la in _P]).round().astype(np.int32)], 255)
_M[:860, :4] = 0; _M[:860, -4:] = 0; _M[int(172 / 180 * 1023):] = 255; _M = cv2.morphologyEx(_M, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
def tierra(ctx, cx, cy, R, lon0, roll=0.0, lat0=0.0, noche=0.0, prog=1.0):
    """Globo de tiza en proyección ortográfica real. roll = inclinación del eje (norte hacia la derecha); noche = sombra en la mitad derecha (Sol a la izquierda)."""
    n = int(2 * R); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); X = (xx + .5 - R) / R; Y = (R - yy - .5) / R; r2 = X * X + Y * Y; z = np.sqrt(np.clip(1 - r2, 0, 1)); c, s = math.cos(rad(roll)), math.sin(rad(roll))
    x, y = X * c - Y * s, X * s + Y * c; f0 = rad(lat0); la = np.arcsin(np.clip(y * math.cos(f0) + z * math.sin(f0), -1, 1)); lo = np.arctan2(x, z * math.cos(f0) - y * math.sin(f0)) + rad(lon0)
    u = ((np.degrees(lo) + 180) % 360) / 360 * 2047; w_ = (90 - np.degrees(la)) / 180 * 1023; m = cv2.GaussianBlur(cv2.remap(_M, u.astype(np.float32), w_.astype(np.float32), cv2.INTER_LINEAR), (0, 0), max(.8, R * .006)).astype(np.float32) / 255
    k = max(9., R * .055); h1 = np.clip(1.4 * np.sin((xx * .55 + yy) / k * 3.1) + .35, 0, 1); h2 = np.clip(1.5 * np.sin((xx - yy * .8) / k * 3.6) + .7, 0, 1); lnd = np.clip((m - .45) * 8, 0, 1); borde = np.clip(1 - np.abs(m - .5) * 3.2, 0, 1) * (R > 60)
    sea, land, wh = (np.array(q[::-1], np.float32) for q in (CEL, VER, BLA)); col = sea * (.16 + .34 * h1[..., None]) * (1 - lnd[..., None]) + land * (.34 + .5 * h2[..., None]) * lnd[..., None]; col = col * (1 - borde[..., None]) + wh * .95 * borde[..., None]
    if noche: col = col * (1 - noche * .8 * np.clip(X * 7 + .5, 0, 1))[..., None]
    al = np.clip((1 - np.sqrt(r2)) * R, 0, 1)[..., None]; px = np.zeros((n, n, 4), np.uint8); px[..., :3] = np.clip(col * al, 0, 1) * 255; px[..., 3] = al[..., 0] * 255
    sf = cairo.ImageSurface.create_for_data(bytearray(px.tobytes()), cairo.FORMAT_ARGB32, n, n, n * 4); ctx.set_source_surface(sf, cx - R, cy - R); ctx.paint(); tiza(ctx, circ(ctx, cx, cy, R), BLA, max(5, R * .03), 1, prog)
def en(cx, cy, R, lat, lon, lon0, roll=0.0, lat0=0.0):
    lo, la, f0 = rad(lon - lon0), rad(lat), rad(lat0); x = math.cos(la) * math.sin(lo); y = math.cos(f0) * math.sin(la) - math.sin(f0) * math.cos(la) * math.cos(lo); c, s = math.cos(rad(roll)), math.sin(rad(roll)); return cx + R * (x * c + y * s), cy - R * (-x * s + y * c)
def eje(ctx, cx, cy, R, roll, a=1.0, col=ROS, k=1.42):
    s, c = math.sin(rad(roll)), math.cos(rad(roll))
    for d in (1, -1): tiza(ctx, seg(ctx, (cx + d * R * 1.03 * s, cy - d * R * 1.03 * c), (cx + d * R * k * s, cy - d * R * k * c)), col, 12, a)
def copo(ctx, x, y, r, rot=0.0, a=1.0, lw=6):
    for i in range(6):
        an = rot + i * math.pi / 3; ux, uy = math.cos(an), math.sin(an); tiza(ctx, seg(ctx, (x, y), (x + r * ux, y + r * uy)), BLA, lw, a)
        for s in (-1, 1): tiza(ctx, seg(ctx, (x + r * .58 * ux, y + r * .58 * uy), (x + r * .58 * ux + r * .34 * math.cos(an + s * .8), y + r * .58 * uy + r * .34 * math.sin(an + s * .8))), BLA, lw * .8, a)
def persona(ctx, x, y, s, t=0, col=BLA, camina=0.0, mira=0.0):
    """Muñeco de tiza parado en (x, y)."""
    g = math.sin(t * 7) * camina; q = lambda a, b: (x + a * s, y + b * s); lw = 9 * min(1.2, s)
    tiza(ctx, circ(ctx, *q(3 * camina, -168), 27 * s), col, lw); tiza(ctx, seg(ctx, q(0, -140), q(0, -68)), col, lw)
    for d in (1, -1):
        tiza(ctx, seg(ctx, q(0, -68), q(d * (14 + 14 * abs(g)) * (1 if camina < .1 else g), -34), q(d * (22 if camina < .1 else 32 * g), 0)), col, lw)
        tiza(ctx, seg(ctx, q(0, -126), q(d * (30 if camina < .1 else -22 * g), -100 - 12 * mira), q(d * (40 if camina < .1 else -34 * g) , -76 - 74 * mira * (d > 0))), col, lw)


E_ = .42                    # excentricidad del dibujo (la real es 0,017): se avisa en pantalla
def elipse(ctx, cx, cy, A): return circ(ctx, cx, cy, A, A * math.sqrt(1 - E_ * E_))
def kep(M):
    """Anomalía excéntrica por Newton: la Tierra corre más cerca del Sol."""
    E = M
    for _ in range(8): E -= (E - E_ * math.sin(E) - M) / (1 - E_ * math.cos(E))
    return E
def orb(cx, cy, A, E): return cx - A * math.cos(E), cy + A * math.sqrt(1 - E_ * E_) * math.sin(E)      # E=0: perihelio (izquierda); gira en contra del reloj, vista desde el norte
def foco(cx, A): return cx - A * E_


def linterna(ctx, x, y, an, w):
    """Linterna con el vidrio centrado en (x, y), que alumbra en la dirección an."""
    ctx.save(); ctx.translate(x, y); ctx.rotate(an)
    for P, c in (([(0, -w / 2 - 14), (0, w / 2 + 14), (-62, w / 2 - 18), (-62, -w / 2 + 18)], CEL), ([(-62, -w / 2 + 26), (-62, w / 2 - 26), (-190, w / 2 - 26), (-190, -w / 2 + 26)], CEL)):
        f = lambda: (seg(ctx, *P)(), ctx.close_path()); borra(ctx, f); raya(ctx, f, c, 15, .9, 7, .5, .15); tiza(ctx, f, BLA, 9)
    tiza(ctx, seg(ctx, (-110, -10), (-140, -10)), ROS, 16); ctx.restore()
def haz(ctx, x, y, an, w, suelo, t, a, n=7):
    """Rayos paralelos desde el vidrio hasta la línea horizontal suelo; devuelve los extremos de la mancha."""
    ux, uy = math.cos(an), math.sin(an); out = []
    for i in range(n):
        o = (i / (n - 1) - .5) * w; X, Y = x - uy * o, y + ux * o; L = (suelo - Y) / uy; out.append(X + ux * L); tiza(ctx, seg(ctx, (X + ux * 12, Y + uy * 12), (X + ux * L * a, Y + uy * L * a)), AMA, 6, .85 * min(1, a * 3))
        if a > .98: ph = (t * .9 + i * .13) % 1; circ(ctx, X + ux * L * ph, Y + uy * L * ph, 9)(); ctx.set_source_rgba(1, 1, 1, .9); ctx.fill()
    return min(out), max(out)


RS = np.random.default_rng(4); EST = [(RS.random() * 960 + 60, RS.random() * 1150 + 450, RS.random() * 6) for _ in range(34)]
def estrellas(ctx, T, a=1.0):
    for x, y, p in EST: k = 7 + 3 * math.sin(T * 2 + p); tiza(ctx, lambda: (seg(ctx, (x - k, y), (x + k, y))(), seg(ctx, (x, y - k), (x, y + k))()), BLA, 3.5, .5 * a)


def scene(ctx, sc, p, t, w, T):
    q = lambda word, d=.45, off=-.1: ease((t - w(word) - off) / d); q0 = lambda s, d=.45: ease((t - s) / d); tt = math.floor(T * 8) / 8
    ctx.set_source_rgb(0, 0, 0); ctx.paint()
    if sc == "hook":        # todo dibujado desde el cuadro 0: título, Sol y la Tierra abrigada acercándose
        estrellas(ctx, T, .8); cx, cy, A = 540, 1160, 400; tiza(ctx, elipse(ctx, cx, cy, A), CEL, 7, .8); F = foco(cx, A)
        k = ease(t / (w("sol") + .1)); x, y = orb(cx, cy, A, lerp(math.pi * 1.12, PI2, k)); sol(ctx, F, cy, 92, T, 1, True); R = lerp(94, 78, k); x = max(x, 118)
        d = q("sol", .4, .1); tierra(ctx, x, y, R, -80 - T * 40, EJE)
        ctx.save(); ctx.translate(x, y); ctx.rotate(rad(EJE)); ctx.scale(R / 330, R / 330)
        def gorro(): ctx.move_to(-215, -262); ctx.curve_to(-200, -480, 200, -480, 215, -262); ctx.curve_to(100, -330, -100, -330, -215, -262); ctx.close_path()
        borra(ctx, gorro); raya(ctx, gorro, ROS, 46, 1.2, 24, .85, .35); tiza(ctx, gorro, BLA, 20); borra(ctx, circ(ctx, 0, -455, 58)); tiza(ctx, circ(ctx, 0, -455, 58), BLA, 26); ctx.restore()
        for i in range(14): ph = (T * .22 + i * .381) % 1; fx, fy = 90 + (i * 263) % 900 + 20 * math.sin(T + i), 760 + ph * 660; math.hypot(fx - F, fy - cy) > 190 and copo(ctx, fx, fy, 17 + 6 * (i % 3), T * .6 + i, .85 * min(1, ph * 6) * min(1, (1 - ph) * 6), 5)
        tit(ctx, 540, 530, "¿MÁS CERCA DEL SOL", 108, AMA, 1); tit(ctx, 540, 660, "Y ES INVIERNO?", 128, BLA, 1)
        X = lerp(-90, 180, ease((t - w("nadie") + .9) / 2.0))
        if t > w("nadie") - .9: persona(ctx, X, 1650, 1.0, T, BLA, 1.0)
        tit(ctx, X + 115, 1575, "¿?", 88, ROS, q("entera", .3)); tiza(ctx, seg(ctx, (50, 1662), (1030, 1662)), GRI, 7, .8)
    elif sc == "night":
        tit(ctx, 540, 545, "ENERO 2027", 118, AMA, q0(.1, .8)); L, C = 108, 124
        for i, d in enumerate("LMMJVSD"): nota(ctx, 168 + i * C, 650, d, 62, CEL, q0(.3 + i * .06, .2))
        tiza(ctx, seg(ctx, (100, 678), (980, 678)), CEL, 7, 1, q0(.4, .6))
        for d in range(1, 32): c, r = (d + 3) % 7, (d + 3) // 7; nota(ctx, 168 + c * C, 755 + r * L, str(d), 66, AMA if d == 2 else BLA, q0(.5 + d * .025, .15))
        o = ease((t - w("noche") - .55) / .6); c, r = 5, 0; tiza(ctx, circ(ctx, 168 + c * C, 735 + r * L, 58, 50), ROS, 11, 1, o)
        m = q("hora", .5); ctx.save()                                               # luna y hora
        if m > .01:
            mx, my = 235, 1330; f = lambda: (ctx.new_sub_path(), ctx.arc(mx, my, 44, .9, 5.0), ctx.arc_negative(mx + 30, my - 8, 44, 4.35, 1.55), ctx.close_path()); raya(ctx, f, AMA, 13, -.8, 7, .8 * m, .35); tiza(ctx, f, AMA, 7, m); nota(ctx, 610, 1352, "de noche, hora de Ecuador", 62, BLA, m)
        ctx.restore(); tit(ctx, 540, 1550, "PERIHELIO", 170, AMA, q("perihelio", .4, -.3))
    elif sc == "orbit":
        cx, cy, A = 540, 1030, 430; F = foco(cx, A); g = q("perfecto", .5, .1); k = ease((t - w("perfecto") - .3) / .9); tit(ctx, 540, 545, "NO ES UN CÍRCULO", 100, BLA, q("círculo", .6))
        tiza(ctx, circ(ctx, cx, cy, 390), GRI, 7, lerp(1, .55, k), q0(.2, 1.2) if k < .01 else 1, [22, 22] if k > .01 else None); tiza(ctx, elipse(ctx, cx, cy, A), CEL, 10, 1, k)
        x, y = orb(cx, cy, A, kep(T * .9)) if k > .5 else (cx - 390 * math.cos(t * 1.1 + 2.2), cy + 390 * math.sin(t * 1.1 + 2.2))
        c = q("centro", .4, -.4); s = q("sol", .8, -.1); X = lerp(cx, F, s); sol(ctx, X, cy, 78, T); tierra(ctx, x, y, 50, -T * 40, EJE)
        for d in (1, -1): tiza(ctx, seg(ctx, (cx - 24, cy - 24 * d), (cx + 24, cy + 24 * d)), ROS, 11, q("sol", .3, .5))
        nota(ctx, cx + 105, cy + 20, "centro", 58, ROS, c); nota(ctx, F, cy + 205, "el Sol va aquí", 58, AMA, c); nota(ctx, 540, 1560, "Dibujo exagerado:", 60, BLA, q0(1.4, .5)); nota(ctx, 540, 1632, "la órbita real es casi un círculo", 60, BLA, q0(1.8, .6))
    elif sc == "dist":
        x0, xe, xj = 150, 790, 960; e, j = q0(.1, .9), q("julio", .7, -.7)
        for y, X, g, n, km, c in ((630, xe, e, "ENERO", "147 millones de km", AMA), (880, xj, j, "JULIO", "152 millones de km", CEL)):
            if g <= .01: continue
            sol(ctx, x0 - 40, y, 44, T, min(1, g * 3)); xx = lerp(x0 + 50, X, g); tiza(ctx, seg(ctx, (x0 + 50, y), (xx - 46, y)), c, 9); borra(ctx, lambda: ctx.rectangle(420, y - 30, 34, 60)); [tiza(ctx, seg(ctx, (408 + i * 34, y + 26), (432 + i * 34, y - 26)), c, 7, min(1, g * 2)) for i in (0, 1) if xx > 480]
            tierra(ctx, xx, y, 42, -80, EJE); ft(ctx, 62); nota(ctx, 465, y - 66, f"{n}: {km}", 62, c, g)
        d = q("millones", .5) * j; tiza(ctx, seg(ctx, (xe, 690), (xe, 1010)), ROS, 7, j, 1, [14, 16]); tiza(ctx, seg(ctx, (xj, 940), (xj, 1010)), ROS, 7, j, 1, [14, 16]); flecha(ctx, xe + 85, 985, xe + 6, 985, ROS, 9, j, 1, 22); flecha(ctx, xe + 85, 985, xj - 6, 985, ROS, 9, j, 1, 22)
        tit(ctx, 540, 1110, "CASI 5 MILLONES DE KM", 84, ROS, ease((t - w("millones") - .1) / .6))
        g = ease((t - w("trece") + .5) / 1.9)
        if t > w("trece") - .7:
            xa, xb, y = 120, 975, 1420; st = (xb - xa) / 13; k = g * 13; tierra(ctx, xa - 20, y + 20, 46, -80, EJE)
            for i in range(13):
                f = max(0, min(1, k - i)); f and tiza(ctx, lambda: (ctx.new_sub_path(), ctx.arc(xa + 26 + (i + .5) * (st - 2), y, st / 2 - 3, math.pi, math.pi + math.pi * max(.02, f))), BLA, 8)
            mx = xa + 26 + k * (st - 2); my = y - 36 * abs(math.sin(k * math.pi)); borra(ctx, circ(ctx, mx, my, 25)); raya(ctx, circ(ctx, mx, my, 25), BLA, 10, -.8, 6, .7, .35); tiza(ctx, circ(ctx, mx, my, 25), BLA, 6)
            tit(ctx, 540, 1290, f"{max(1, min(13, int(k + .3)))} VECES", 116, AMA, 1); nota(ctx, 540, 1560, "la distancia de la Tierra a la Luna", 62, BLA, q("distancia", .6))
    elif sc == "ask":
        cx, cy, R = 540, 1080, 330; tierra(ctx, cx, cy, R, -42, 0, 38)
        def gorro(): ctx.move_to(cx - 205, cy - 282); ctx.curve_to(cx - 190, cy - 470, cx + 190, cy - 470, cx + 205, cy - 282); ctx.curve_to(cx + 90, cy - 340, cx - 90, cy - 340, cx - 205, cy - 282); ctx.close_path()
        g = q0(.15, .5); ctx.save(); ctx.translate(0, -160 * (1 - g)); borra(ctx, gorro); raya(ctx, gorro, ROS, 20, 1.2, 10, .8 * g, .3); tiza(ctx, gorro, BLA, 10, g); borra(ctx, circ(ctx, cx, cy - 452, 42)); raya(ctx, circ(ctx, cx, cy - 452, 42), BLA, 13, .4, 8, .8 * g, .3); tiza(ctx, circ(ctx, cx, cy - 452, 42), BLA, 8, g); ctx.restore()
        for wd, la, lo, lx, ly, n in (("europa", 48, 8, 800, 1500, "EUROPA"), ("estados", 40, -98, 270, 1500, "ESTADOS UNIDOS")):
            a = q(wd, .4); x, y = en(cx, cy, R, la, lo, -42, 0, 38); tiza(ctx, circ(ctx, x, y, 34), AMA, 11, a, a); tiza(ctx, seg(ctx, (x, y + 38), (lx, ly - 66)), AMA, 7, a, a); tit(ctx, lx, ly, n, 66, AMA, a, 440)
        for i in range(16): ph = (T * .1 + i * .381) % 1; copo(ctx, 80 + (i * 263) % 930 + 22 * math.sin(T + i), 640 + ph * 760, 17 + 7 * (i % 3), T * .5 + i, .9 * min(1, ph * 6) * min(1, (1 - ph) * 6), 5)
        tit(ctx, 540, 545, "¿INVIERNO EN ENERO?", 100, BLA, q("invierno", .6, -.3))
    elif sc == "tilt":
        k = ease((t - w("inclinación") + .1) / .9); r = EJE * k; cx, cy, R = 540, 1080, 285; z = 1 - k * .0
        d = q("distancia", .5); f = 1 - q("lo", .35, -.2); nota(ctx, 540, 530, "Por la distancia, en enero llega", 58, CEL, d * f if f < 1 else d); tit(ctx, 540, 630, "SOLO UN 7 % MÁS DE LUZ", 84, AMA, ease((t - w("distancia") - .3) / .6) if f == 1 else f)
        tit(ctx, 540, 560, "LA INCLINACIÓN", 120, AMA, q("inclinación", .5))
        tierra(ctx, cx, cy, R, -60 - T * 28, r); eje(ctx, cx, cy, R, r, 1)
        a = q("inclinación", .4, .5); tiza(ctx, seg(ctx, (cx, cy - R * 1.05), (cx, cy - R * 1.5)), BLA, 7, a, 1, [16, 18]); tiza(ctx, seg(ctx, (cx, cy + R * 1.05), (cx, cy + R * 1.42)), BLA, 7, a, 1, [16, 18])
        g = q("veintitrés", .5, -.2); tiza(ctx, lambda: (ctx.new_sub_path(), ctx.arc(cx, cy, R * 1.34, -math.pi / 2, -math.pi / 2 + rad(EJE))), ROS, 10, g, g); tit(ctx, cx + 285, cy - R * 1.22, "23°", 104, ROS, g)
        h = ease((t - w("gira") + .1) / .8); tiza(ctx, lambda: (ctx.save(), ctx.translate(cx + 0, cy), ctx.rotate(rad(r)), ctx.translate(0, R * 1.24), ctx.scale(1, .3), ctx.new_sub_path(), ctx.arc_negative(0, 0, 110, math.pi * .95, .15), ctx.restore()), CEL, 9, h, h)
        if h > .9: X, Y = 108, R * 1.24 + 8; c, s = math.cos(rad(r)), math.sin(rad(r)); X, Y = cx + X * c - Y * s, cy + X * s + Y * c; flecha(ctx, X - 14, Y + 20, X + 2, Y - 4, CEL, 9, 1, 1, 26)
        tit(ctx, 540, 1640, "GIRA LADEADA", 92, BLA, q("ladeada", .5))
    elif sc == "lamp":
        W1 = 190; a = q("frente", .5); f1, f2 = 960, 1540; tiza(ctx, seg(ctx, (90, f1), (990, f1)), GRI, 9, 1, q0(0, .5)); tiza(ctx, seg(ctx, (90, f2), (990, f2)), GRI, 9, 1, q0(.2, .5)); linterna(ctx, 540, 665, math.pi / 2, W1)
        if a > .01:
            u, v = haz(ctx, 540, 665, math.pi / 2, W1, f1, T, a)
            if a > .9: tiza(ctx, seg(ctx, (u, f1), (v, f1)), AMA, 30); tit(ctx, 540, 1060, "DE FRENTE: SE CONCENTRA", 76, AMA, ease((t - w("concentrada") + .2) / .5))
        X, Y, an = 250, 1330, rad(30); linterna(ctx, X, Y, an, W1); b = q("lado", .5)
        if b > .01:
            u, v = haz(ctx, X, Y, an, W1, f2, T, b)
            if b > .9: tiza(ctx, seg(ctx, (u, f2), (lerp(u, v, ease((t - w("lado") - .3) / .5)), f2)), NAR, 18); tit(ctx, 540, 1640, "DE LADO: SE RIEGA", 76, NAR, ease((t - w("riega") + .2) / .5))
    elif sc == "north":
        cx, cy, R, l0 = 640, 1070, 300, -20; n, s = q("norte", .6, -.2), q("sur", .6, -.2)
        sol(ctx, 0, cy, 90, T)
        for i in range(10): yy = cy - R * .98 + i * R * 1.96 / 12; xx = cx - math.sqrt(max(0, R * R - (yy - cy) ** 2)); tiza(ctx, seg(ctx, (190, yy), (xx - 6, yy)), AMA, 4, .3 * q0(.1, .5))
        tierra(ctx, cx, cy, R, l0, EJE, 0, 1); eje(ctx, cx, cy, R, EJE, 1, ROS, 1.25)
        for g, th0, th1, col, tx, ty, wd in ((n, rad(59.3), rad(80), CEL, "la luz se riega", -.98, "lado"), (s, rad(-18.3), rad(-11.2), NAR, "se concentra", .86, "frente")):
            if g <= .01: continue
            y0, y1 = cy - R * math.sin(th0), cy - R * math.sin(th1); L = lambda y: cx - math.sqrt(R * R - (y - cy) ** 2)
            f = lambda: (ctx.move_to(190, y0), ctx.line_to(190 + (L(y0) - 190) * g, y0), ctx.line_to(190 + (L(y1) - 190) * g, y1), ctx.line_to(190, y1), ctx.close_path()); raya(ctx, f, col, 13, 0, 7, .85, .25)
            if g > .9: tiza(ctx, lambda: (ctx.new_sub_path(), ctx.arc(cx, cy, R + 4, math.pi + th0, math.pi + th1)), col, 24)
            nota(ctx, 235 if ty < 0 else 250, cy + R * ty - 12, tx, 60, col, q(wd, .5), 360)
        for i in range(3): copo(ctx, 150 + i * 390, 660 + (i % 2) * 12, 26, T * .5 + i, q("invierno", .4)) if i != 1 else None
        tit(ctx, 540, 560, "NORTE: INVIERNO", 104, CEL, q("invierno", .5)); a = q("argentina", .4); x, y = en(cx, cy, R, -35, -64, l0, EJE); tiza(ctx, circ(ctx, x, y, 20), NAR, 11, a); tiza(ctx, seg(ctx, (x, y + 24), (480, 1480)), NAR, 8, a, a); tit(ctx, 540, 1560, "ARGENTINA: VERANO", 104, NAR, q("argentina", .7))
    elif sc == "ecu":
        g0 = 1470; px = 540; Rr = 640; an = rad(EJE) * math.sin((t - w("sol")) * 1.05) if t > w("sol") else 0; sx, sy = px + Rr * math.sin(an), g0 - Rr * math.cos(an)
        def mont(): ctx.move_to(40, g0); ctx.line_to(150, 1330); ctx.line_to(210, 1370); ctx.line_to(330, 1190); ctx.line_to(385, 1190); ctx.line_to(470, 1360); ctx.line_to(540, g0); ctx.close_path()
        def mont2(): ctx.move_to(610, g0); ctx.line_to(760, 1290); ctx.line_to(820, 1330); ctx.line_to(900, 1240); ctx.line_to(1040, g0); ctx.close_path()
        def nieve(): seg(ctx, (330, 1190), (385, 1190), (420, 1262), (385, 1240), (358, 1272), (322, 1240), (286, 1256))(); ctx.close_path()
        for f in (mont2, mont): borra(ctx, f); raya(ctx, f, VER, 22, -1.0, 8, .35, .12); tiza(ctx, f, VER, 8, .9, q0(.1, .7))
        borra(ctx, nieve); raya(ctx, nieve, BLA, 12, .4, 7, .7, .3); tiza(ctx, nieve, BLA, 6, .9)
        s = q("sol", .5, -.3); tiza(ctx, lambda: (ctx.new_sub_path(), ctx.arc(px, g0, Rr, -math.pi / 2 - rad(EJE), -math.pi / 2 + rad(EJE))), CEL, 7, s, 1, [18, 20])
        m = q("todo", .5, -.2)
        for d, n in ((-1, "junio"), (1, "diciembre")): X, Y = px + d * Rr * math.sin(rad(EJE)), g0 - Rr * math.cos(rad(EJE)); nota(ctx, 150 if d < 0 else 915, Y + 165, n, 62, CEL, m)
        if s > .01:
            for o in (-60, -20, 20, 60): ux, uy = -math.sin(an), math.cos(an); tiza(ctx, seg(ctx, (sx + ux * 130 + uy * o, sy + uy * 130 - ux * o), (sx + ux * 390 + uy * o, sy + uy * 390 - ux * o)), AMA, 6, .75 * s, s)
            sol(ctx, sx, sy, 62, T, s)
        tiza(ctx, seg(ctx, (40, g0), (1040, g0)), BLA, 9); persona(ctx, px, g0 - 4, 1.05, T, BLA, 0, .0); L = -180 * math.tan(an); tiza(ctx, seg(ctx, (px - 12, g0 + 18), (px + 12 + L, g0 + 18)), GRI, 16, s)
        tit(ctx, 540, 520, "ECUADOR, AL MEDIODÍA", 88, AMA, q("ecuador", .7)); nota(ctx, 790, 1545, "sombra muy corta", 58, BLA, q("frente", .5)); 
        c = q("tenemos", .5, -.2); tit(ctx, 540, 1650, "CUATRO ESTACIONES", 84, BLA, c); tiza(ctx, seg(ctx, (110, 1636), (970, 1604)), ROS, 14, 1, q("estaciones", .4, .15))
    elif sc == "speed":
        cx, cy, A = 540, 1010, 400; F = foco(cx, A); a0 = w("corre") if True else 0; tiza(ctx, elipse(ctx, cx, cy, A), CEL, 7, .7, q0(0, .6)); M = (T * 1.55) % PI2; E = kep(M); x, y = orb(cx, cy, A, E)
        for i in range(1, 9): e2 = kep(M - i * .085); X, Y = orb(cx, cy, A, e2); X2, Y2 = orb(cx, cy, A, kep(M - (i + .7) * .085)); tiza(ctx, seg(ctx, (X, Y), (X2, Y2)), AMA, 16 * (1 - i / 10), 1 - i / 9)
        sol(ctx, F, cy, 74, T); tierra(ctx, x, y, 52, -T * 60, EJE); tit(ctx, 540, 540, "MÁS CERCA, MÁS RÁPIDO", 92, BLA, q("rápido", .6, -.5))
        nota(ctx, cx + A - 130, cy + 18, "julio", 60, CEL, q0(.4)); nota(ctx, 135, cy + 345, "enero", 64, AMA, q0(.4)); flecha(ctx, 88, cy + 285, 100, cy + 75, AMA, 7, q0(.5), 1, 20)
        b = q("mil", .5, -.3); tit(ctx, 540, 1520, "+1.000 METROS", 128, AMA, b); nota(ctx, 540, 1600, "más por segundo", 72, BLA, q("mil", .5, .3)); nota(ctx, 540, 1675, "enero: 30,3 km/s     julio: 29,3 km/s", 58, CEL, q("segundo", .5, -.3))
    elif sc == "cta":
        x, y = 300, 640; sol(ctx, x, y, 105, T, 1, True); tierra(ctx, 790, 660, 105, -80 - T * 25, EJE); eje(ctx, 790, 660, 105, EJE, 1, ROS, 1.35); flecha(ctx, 580, 655, 512, 655, BLA, 9, 1, 1, 24); flecha(ctx, 580, 655, 655, 655, BLA, 9, 1, 1, 24)
        tit(ctx, 540, 960, "¿TÚ TAMBIÉN", 132, BLA, q("tú", .5)); tit(ctx, 540, 1100, "LO CREÍAS?", 132, AMA, q("creías", .5))
        a = q("verano", .4); k = q("cerca", .4)
        for yy, tx, c in ((1270, "Sí, lo creía", CEL), (1430, "No, ya lo sabía", VER)): tiza(ctx, lambda: rrect(ctx, 190, yy - 78, 96, 96, 10), c, 10, a, a); nota(ctx, 620, yy, tx, 92, c, a, 620)
        o = math.floor(max(0, t - w("cerca")) / 1.1) % 2; y0 = (1270, 1430)[o]; f = ease(((t - w("cerca")) % 1.1) / .3) if t > w("cerca") else 0; tiza(ctx, seg(ctx, (206, y0 - 36), (236, y0 - 2), (300, y0 - 104)), AMA, 17, 1, f)
        tit(ctx, 540, 1620, "TE LEO", 104, ROS, q("leo", .4, -.25))


N.scene = scene

# ---------- pizarra: madera, polvo y grano de tiza
_g = np.random.default_rng(6); _n = lambda k, s=0.: cv2.resize(cv2.GaussianBlur(_g.normal(0, 1, (H // k + 2, W // k + 2)).astype(np.float32), (0, 0), s) if s else _g.normal(0, 1, (H // k + 2, W // k + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
_t = _n(120) * .5 + _n(300) * .6 + _n(1, 1.2) * .8; _b = np.array([52, 62, 34], np.float32) * (1 + .10 * _t[..., None]) + 5 * np.clip(_n(40, .8), 0, 2)[..., None]
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32); _b *= (1.12 - .38 * (((_xx / W - .5) * 1.5) ** 2 + ((_yy / H - .5) * 1.5) ** 2))[..., None]
BOARD = np.clip(_b, 0, 255).astype(np.uint8)
_gr = _n(2, .7); _gr = _gr / _gr.std() + .5 * _n(5); GR = np.clip(216 + 50 * _gr, 80, 255).astype(np.uint8); GR = cv2.merge([GR, GR, GR])
_w = [(_xx + 1.9 * (a := _n(26)) + .35 * _n(7), _yy + 1.9 * _n(26) + .35 * _n(7)) for _ in range(3)]; WARP = [cv2.convertMaps(a, b, cv2.CV_16SC2) for a, b in _w]      # temblor del trazo a mano
MARCO = np.zeros((H, W), bool); _B = 26; MARCO[:_B] = MARCO[-_B:] = True; MARCO[:, :_B] = MARCO[:, -_B:] = True
_v = 1 + .16 * np.sin(np.where((_yy < _B) | (_yy > H - _B), _yy, _xx) * .9 + 1.2 * _n(200)) + .05 * _n(3); MAD = np.clip(np.array([62, 108, 158], np.float32) * _v[..., None], 0, 255).astype(np.uint8)
_d = np.minimum(np.minimum(_xx, W - 1 - _xx), np.minimum(_yy, H - 1 - _yy)); BOARD = (BOARD * np.clip(.45 + (_d - _B) / 30, .45, 1)[..., None]).astype(np.uint8)
def post(fr, T):
    f = cv2.remap(fr[:, :, :3].copy(), *WARP[int(T * 7) % 3], cv2.INTER_LINEAR); f = cv2.multiply(f, GR, scale=1 / 255); a = 255 - cv2.max(cv2.max(f[..., 0], f[..., 1]), f[..., 2])
    o = cv2.add(cv2.multiply(BOARD, cv2.merge([a, a, a]), scale=1 / 255), f); o = np.where(MARCO[..., None], MAD, o); return np.dstack([o, np.zeros((H, W), np.uint8)]).astype(np.uint8).copy()
N.POST = post


def over(c, sc, t, w, T):
    """El borrador limpia la escena anterior."""
    if sc == "hook" or t > .38: return
    y = H * (1 - ease(t / .38)); c.save(); c.translate(0, y)
    c.set_source_rgba(0, 0, 0, .35); c.rectangle(0, 34, W, 34); c.fill(); c.set_source_rgb(*hexc("#CFC6B4")); c.rectangle(0, 8, W, 44); c.fill(); c.set_source_rgb(*hexc("#B9773D")); c.rectangle(0, -52, W, 62); c.fill(); c.set_source_rgba(1, 1, 1, .25); c.rectangle(0, -52, W, 9); c.fill(); c.restore()
N.OVER = over

if __name__ == "__main__": N.main()
