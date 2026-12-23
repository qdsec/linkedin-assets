#!/usr/bin/env python3
"""¿Por qué el 25 de diciembre? Mosaico romano de teselas."""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, cairocffi as cairo
import explainer_nino as N
from explainer_nino import *
N.TEXTS = [p.strip() for p in open(ROOT + "/guiones/navidad-25.txt").read().split("\n\n") if p.strip()]
N.SC = ["hook", "calend", "ask", "sun", "count", "which", "orto", "chosen", "cta"]; N.MUSIC_SEED = 57; N.MOOD = "romano"; N.HITS = [("calend", "trescientos"), ("count", "llegas")]
N.ENERGY = dict(hook=1, calend=2, ask=0, sun=3, count=2, which=1, orto=2, chosen=3, cta=2)
BG, TERRA, OCRE, GOLD, NAVYM, TEAL, IVORY, WINE, DARK = map(hexc, ("#E9DCC0", "#B5482E", "#D79A3B", "#F0BE45", "#24426B", "#3E7F80", "#FBF4E2", "#7B2436", "#3A2A24"))

# ---- teselas: rejilla con desorden, junta oscura y brillo por pieza
S_ = 15; rg = np.random.default_rng(4); GY, GX = H // S_ + 2, W // S_ + 2
yy, xx = np.mgrid[0:H, 0:W]; row = yy // S_; off = (row % 2) * (S_ // 2); col = (xx + off) // S_
jx = rg.integers(-2, 3, (GY, GX + 1)); jy = rg.integers(-1, 2, (GY, GX + 1))
LX = (xx + off) % S_ + jx[row, col]; LY = yy % S_ + jy[row, col]
GROUT = ((LX <= 1) | (LX >= S_ - 1) | (LY <= 1) | (LY >= S_ - 1)); GROUT = cv2.GaussianBlur((~GROUT).astype(np.float32), (0, 0), .8)
CY = np.clip(np.arange(GY) * S_ + S_ // 2, 0, H - 1); CX = np.clip(np.arange(GX + 1)[None, :] * S_ + S_ // 2 - (np.arange(GY)[:, None] % 2) * (S_ // 2), 0, W - 1)
JIT = rg.normal(0, 1, (GY, GX + 1)).astype(np.float32) * 13; LAB = (row * (GX + 1) + col).astype(np.int32)
edge = cv2.GaussianBlur(np.clip(1.10 - ((LX + LY) / (2 * S_)) * .22, .8, 1.12).astype(np.float32), (0, 0), .6)
MASK = (GROUT * edge * 256).astype(np.uint16); GR = (np.array([62, 78, 92, 0]) * 1.0); INV = ((1 - GROUT)[..., None] * GR).astype(np.uint8)
MASK4 = cv2.merge([MASK] * 4)
def mosaic(fr, tt):
    c = fr[CY[:, None], CX].astype(np.float32); c[..., :3] += JIT[..., None]; sh = 10 * np.maximum(0, np.sin((CX + CY[:, None]) * .006 - tt * 1.5) - .82) * 9; c[..., :3] += sh[..., None]
    c = np.clip(c, 0, 255).astype(np.uint8).reshape(-1, 4); out = np.take(c, LAB, axis=0)
    return cv2.add(cv2.multiply(out, MASK4.astype(np.uint8) if False else MASK8, scale=1 / 214), INV)
MASK8 = cv2.merge([np.clip(MASK * 214 // 256, 0, 255).astype(np.uint8)] * 4)
N.POST = mosaic


def fill(ctx, c, a=1.0): ctx.set_source_rgba(*c, a); ctx.fill()


def border(ctx):
    ctx.set_source_rgb(*BG); ctx.paint()
    for o, w, c in ((0, 30, NAVYM), (30, 15, IVORY), (45, 30, TERRA)):
        for r in ((o, o, W - 2 * o, w), (o, H - o - w, W - 2 * o, w), (o, o, w, H - 2 * o), (W - o - w, o, w, H - 2 * o)): ctx.rectangle(*r)
        fill(ctx, c)


def sol(ctx, x, y, r, t, a=1.0, face=False):
    if a <= .02: return
    for k in range(16):
        an = k * PI2 / 16 + t * .12; L = r * (1.95 if k % 2 == 0 else 1.55); d = .13; poly(ctx, [(x + r * 1.12 * math.cos(an - d), y + r * 1.12 * math.sin(an - d)), (x + L * a * math.cos(an), y + L * a * math.sin(an)), (x + r * 1.12 * math.cos(an + d), y + r * 1.12 * math.sin(an + d))]); fill(ctx, TERRA if k % 2 else OCRE, a)
    ctx.new_path(); ctx.arc(x, y, r, 0, PI2); fill(ctx, GOLD, a); ctx.arc(x, y, r * .72, 0, PI2); fill(ctx, hexc("#F8D877"), a)


def casas(ctx, y):
    ctx.rectangle(75, y, 930, 1845 - y); fill(ctx, OCRE); ctx.new_path(); ctx.move_to(75, y + 5); ctx.curve_to(300, y - 130, 640, y - 60, 1005, y - 150); ctx.line_to(1005, y + 30); ctx.line_to(75, y + 30); ctx.close_path(); fill(ctx, hexc("#C9853A"))
    for x, w, h in ((130, 170, 170), (330, 130, 240), (490, 190, 150), (710, 140, 220), (850, 130, 150)):
        ctx.rectangle(x, y - h + 20, w, h + 30); fill(ctx, IVORY); ctx.new_path(); ctx.arc(x + w / 2, y - h + 22, w * .42, math.pi, 0); fill(ctx, TEAL); ctx.rectangle(x + w / 2 - 24, y - 40, 48, 90); fill(ctx, NAVYM); ctx.rectangle(x + 18, y - h + 60, 32, 40); fill(ctx, NAVYM)


def estre(ctx, x, y, r, a=1.0):
    if a <= .02: return
    pts = []
    for k in range(16): an = k * math.pi / 8 - math.pi / 2; q = r if k % 4 == 0 else (r * .62 if k % 2 == 0 else r * .26); pts.append((x + q * a * math.cos(an), y + q * a * math.sin(an)))
    poly(ctx, [(x + (p[0] - x) * 1.22, y + (p[1] - y) * 1.22) for p in pts]); fill(ctx, IVORY); poly(ctx, pts); fill(ctx, GOLD)


def libro(ctx, x, y, s):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); poly(ctx, [(-340, -190), (0, -150), (340, -190), (340, 210), (0, 250), (-340, 210)]); fill(ctx, WINE)
    for d in (-1, 1):
        ctx.new_path(); ctx.move_to(0, -160); ctx.curve_to(d * 90, -230, d * 230, -230, d * 310, -200); ctx.line_to(d * 310, 175); ctx.curve_to(d * 230, 150, d * 90, 150, 0, 215); ctx.close_path(); fill(ctx, IVORY)
        for k in range(5): ctx.rectangle(min(d * 60, d * 265), -130 + k * 62, 205, 17)
        fill(ctx, hexc("#B9A98C"))
    ctx.rectangle(-8, -160, 16, 380); fill(ctx, WINE); ctx.restore()


def columna(ctx, x, y0, y1, c=IVORY):
    ctx.rectangle(x - 52, y0, 104, y1 - y0); fill(ctx, c); ctx.rectangle(x - 80, y0 - 34, 160, 46); fill(ctx, TERRA); ctx.rectangle(x - 80, y1 - 20, 160, 46); fill(ctx, TERRA)
    for k in (-1, 0, 1): ctx.rectangle(x + k * 32 - 7, y0 + 24, 14, y1 - y0 - 60)
    fill(ctx, hexc("#C9B993"))


def hojaM(ctx, x, y, a=1.0, s=1.0, c=TERRA):
    if a <= .02: return
    ctx.save(); ctx.translate(x, y); ctx.scale(s * a, s * a); ctx.rectangle(-190, -200, 380, 420); fill(ctx, NAVYM); ctx.rectangle(-172, -182, 344, 384); fill(ctx, IVORY); ctx.rectangle(-172, -182, 344, 96); fill(ctx, c); ctx.restore()


def iglesia(ctx, x, y, s):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rectangle(-220, -250, 440, 260); fill(ctx, IVORY)
    for dx, h, r, c in ((-160, 330, 62, TEAL), (160, 330, 62, TEAL), (0, 430, 96, GOLD)):
        ctx.rectangle(dx - r * .72, -h, r * 1.44, h); fill(ctx, IVORY); ctx.new_path(); ctx.move_to(dx - r * .72, -h); ctx.curve_to(dx - r * 1.6, -h - r * 1.1, dx - r * .3, -h - r * 1.5, dx, -h - r * 2.3); ctx.curve_to(dx + r * .3, -h - r * 1.5, dx + r * 1.6, -h - r * 1.1, dx + r * .72, -h); ctx.close_path(); fill(ctx, c); ctx.rectangle(dx - 8, -h - r * 2.3 - 74, 16, 80); ctx.rectangle(dx - 28, -h - r * 2.3 - 52, 56, 15); fill(ctx, TERRA); ctx.rectangle(dx - 14, -h + 40, 28, 74); fill(ctx, NAVYM)
    ctx.new_path(); ctx.move_to(-46, 10); ctx.line_to(-46, -90); ctx.arc(0, -90, 46, math.pi, 0); ctx.line_to(46, 10); ctx.close_path(); fill(ctx, WINE); ctx.restore()


MES = ["MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"]; MP = [(210 + (i % 5) * 165, 860 + (i // 5) * 230) for i in range(10)]
def steps(t, w): return max(0, min(9, (t - w("suma") - .1) / max(.8, (w("llegas") - w("suma"))) * 9))


def scene(ctx, sc, p, t, w, T):
    q = lambda word, d=.45, off=-.1: ease((t - w(word) - off) / d)
    q0 = lambda s, d=.45: ease((t - s) / d)
    border(ctx)
    if sc == "hook":
        k = q("entonces", .5); ctx.save(); ctx.translate(0, -1150 * k); libro(ctx, 540, 1030, 1.15); ctx.restore(); hojaM(ctx, 540, 1060, k, 1.5)
    elif sc == "calend":
        ctx.rectangle(75, 75, 930, 1100); fill(ctx, NAVYM); casas(ctx, 1500)
        for i in range(26): ctx.rectangle(100 + (i * 197) % 880, 420 + (i * 83) % 640, 15, 15); fill(ctx, IVORY)
        estre(ctx, 540, lerp(560, 760, ease(p * 1.3)), 190, ease((t + .2) / .5) * (.94 + .06 * math.sin(T * 4))); ctx.rectangle(190, 1010, 700, 270); fill(ctx, IVORY); ctx.rectangle(190, 1010, 700, 26); ctx.rectangle(190, 1254, 700, 26); fill(ctx, TERRA)
    elif sc == "ask":
        for x, c, wd in ((310, TERRA, .1), (770, TEAL, .4)):
            a = q("dos", .5, -wd); ctx.new_path(); ctx.move_to(x - 185, 1500); ctx.line_to(x - 185, 850); ctx.arc(x, 850, 185, math.pi, 0); ctx.line_to(x + 185, 1500); ctx.close_path(); fill(ctx, DARK); ctx.new_path(); ctx.move_to(x - 150, 1500); ctx.line_to(x - 150, 850); ctx.arc(x, 850, 150, math.pi, 0); ctx.line_to(x + 150, 1500); ctx.close_path(); fill(ctx, mix(NAVYM, c, a))
        ctx.rectangle(75, 1500, 930, 60); fill(ctx, OCRE)
    elif sc == "sun":
        up = ease((t - .1) / 1.6); g = q("alargarse", .9, -.4); ctx.rectangle(75, 75, 930, 1240); fill(ctx, mix(NAVYM, hexc("#6FB0B5"), up)); sol(ctx, 540, lerp(1330, 860, up), 190 + 26 * g, T, 1); ctx.rectangle(75, 1310, 930, 535); fill(ctx, OCRE)
        for x in (180, 330, 750, 900): columna(ctx, x, 1010, 1400)
        ctx.rectangle(75, 1420, 930, 50); fill(ctx, TERRA); ctx.rectangle(170, 1560, 740, 60); fill(ctx, NAVYM); ctx.rectangle(170, 1560, 740 * lerp(.42, .72, g), 60); fill(ctx, GOLD)
    elif sc == "count":
        n = steps(t, w); a = q("marzo.", .4, -.2)
        for i, (x, y) in enumerate(MP):
            on = (i == 0 and a > .3) or (0 < i <= n); ctx.rectangle(x - 79, y - 92, 158, 184); fill(ctx, DARK); ctx.rectangle(x - 60, y - 74, 120, 148); fill(ctx, (GOLD if i in (0, 9) else hexc("#E7A35A")) if on else IVORY)
        ctx.rectangle(150, 1330, 780, 210); fill(ctx, NAVYM)
    elif sc == "which":
        an = .13 * math.sin(T * 1.7) * (1 - q("ciertas.", .8, -.6)); ctx.rectangle(516, 800, 48, 640); fill(ctx, WINE); poly(ctx, [(340, 1490), (740, 1490), (640, 1420), (440, 1420)]); fill(ctx, WINE); ctx.arc(540, 790, 44, 0, PI2); fill(ctx, GOLD); ctx.save(); ctx.translate(540, 830); ctx.rotate(an); ctx.rectangle(-330, -20, 660, 40); fill(ctx, OCRE); ctx.restore()
        for d in (-1, 1):
            x, y = 540 + d * 310 * math.cos(an), 830 + d * 310 * math.sin(an); ctx.set_source_rgb(*DARK); ctx.set_line_width(12); ctx.move_to(x, y); ctx.line_to(x - 130, y + 300); ctx.move_to(x, y); ctx.line_to(x + 130, y + 300); ctx.stroke(); ctx.new_path(); ctx.arc(x, y + 300, 150, 0, math.pi); ctx.close_path(); fill(ctx, TERRA)
            if d < 0: sol(ctx, x, y + 210, 56, T, 1)
            else: hojaM(ctx, x, y + 212, 1, .36, TEAL)
    elif sc == "orto":
        ctx.rectangle(75, 75, 930, 1350); fill(ctx, hexc("#6E8FB3")); ctx.rectangle(75, 1420, 930, 425); fill(ctx, IVORY); iglesia(ctx, 540, 1430, 1.12); k = q("atrasado.", 1.2, -1.6)
        for i in range(13): ctx.rectangle(140 + i * 62, 1530, 46, 60); fill(ctx, TERRA if i < k * 13 else hexc("#CDBE9E"))
    elif sc == "chosen":
        ctx.rectangle(75, 75, 930, 1300); fill(ctx, NAVYM); casas(ctx, 1480); estre(ctx, 540, 850, 250 + 14 * math.sin(T * 3), 1)
        for i in range(30): ctx.rectangle(95 + (i * 211) % 880, 420 + (i * 97) % 800, 15, 15); fill(ctx, IVORY)
        estre(ctx, 540, 850, 250 + 14 * math.sin(T * 3), 1)
    elif sc == "cta":
        ctx.rectangle(75, 75, 465, 1770); fill(ctx, hexc("#6FB0B5")); ctx.rectangle(540, 75, 465, 1770); fill(ctx, hexc("#D98F5A")); ctx.rectangle(525, 75, 30, 1770); fill(ctx, NAVYM); sol(ctx, 305, 1000, 105, T); hojaM(ctx, 772, 1000, 1, .86, WINE)


def mix(a, b, f): return tuple(lerp(x, y, max(0, min(1, f))) for x, y in zip(a, b))


def over(ctx, sc, t, w, T):
    """Textos nítidos encima del mosaico."""
    q = lambda word, d=.35, off=-.1: ease((t - w(word) - off) / d)
    q0 = lambda s, d=.4: ease((t - s) / d)
    if sc == "hook":
        k = q("entonces", .4, .25); o = 1 - q("entonces", .25); big(ctx, 540, 1480, "¿QUÉ DÍA?", 150, YEL, o); label(ctx, 540, 640, "LA BIBLIA NO LO DICE", 58, RED, a=o); big(ctx, 540, 885, "DICIEMBRE", 78, WHITE, k); big(ctx, 540, 1200, "25", 330, YEL, k); label(ctx, 540, 1510, "¿POR QUÉ ESTE DÍA?", 54, NAVY, a=q("celebramos"))
    elif sc == "calend":
        big(ctx, 540, 1135, "AÑO 354", 120, WHITE, q("trescientos")); label(ctx, 540, 1205, "CALENDARIO ROMANO", 42, NAVY, a=q("calendario")); label(ctx, 540, 1640, "25 DIC: NACE CRISTO EN BELÉN", 44, RED, a=q("nace"))
    elif sc == "ask": label(ctx, 540, 580, "¿DE DÓNDE SALIÓ LA FECHA?", 50, a=q0(.1)); big(ctx, 310, 1230, "1", 260, YEL, q("dos", .4, 0)); big(ctx, 770, 1230, "2", 260, YEL, q("dos", .4, .3)); label(ctx, 540, 1640, "DOS EXPLICACIONES", 56, RED, a=q("dos"))
    elif sc == "sun": label(ctx, 540, 520, "1. EL SOL", 62, a=q0(.15)); label(ctx, 540, 1250, "SOL INVICTO", 64, RED, a=q("invicto,")); label(ctx, 540, 1705, "DÍAS MÁS LARGOS (EN EL NORTE)", 40, a=q("alargarse"))
    elif sc == "count":
        label(ctx, 540, 580, "2. LA CUENTA", 62, a=q0(.15)); n = steps(t, w)
        for i, (x, y) in enumerate(MP): big(ctx, x, y + 16, MES[i], 46, WHITE, 1)
        a = q("marzo."); big(ctx, 365, 1470, "25 MAR", 88, WHITE, a); big(ctx, 730, 1470, f"+{int(n)} MESES", 66, YEL, q("suma")); label(ctx, 540, 1640, "= 25 DE DICIEMBRE", 60, RED, a=q("llegas"))
    elif sc == "which": label(ctx, 540, 560, "¿CUÁL ES LA CORRECTA?", 56, a=q0(.1)); label(ctx, 540, 1610, "NO HAY ACUERDO", 62, RED, a=q("acuerdo.")*(1-q("dos",.3))); label(ctx, 540, 1610, "PODRÍAN SER LAS DOS", 58, RED, a=q("dos", .35, .2))
    elif sc == "orto": label(ctx, 540, 520, "IGLESIAS ORTODOXAS", 50, a=q("ortodoxas")); big(ctx, 540, 670, "7 DE ENERO", 124, YEL, q("siete")); label(ctx, 540, 1690, "CALENDARIO: 13 DÍAS ATRÁS", 48, RED, a=q("trece"))
    elif sc == "chosen": label(ctx, 540, 540, "NO ES FECHA COMPROBADA", 52, a=q("comprobada.", .35, -.5)); label(ctx, 540, 1660, "LA TRADICIÓN LA ESCOGIÓ", 54, RED, a=q("tradición"))
    elif sc == "cta": big(ctx, 305, 1360, "SOL", 100, WHITE, q0(.1)); big(ctx, 772, 1360, "CUENTA", 100, WHITE, q0(.3)); big(ctx, 772, 1090, "+9", 170, YEL, 1); big(ctx, 540, 600, "¿CUÁL TE CONVENCE?", 74, YEL, q0(.3))


N.OVER = over; N.scene = scene
if __name__ == "__main__": N.main()
