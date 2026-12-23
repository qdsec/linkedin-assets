#!/usr/bin/env python3
"""Piloto estilo 2D nocturno: ¿Cómo sabe el semáforo que llegaste?
Uso: python3 explainer_semaforo.py salida.mp4 [--stills t1,t2,...]
"""
import math, os, subprocess, sys, tempfile, json
import numpy as np, cv2
import cairocffi as cairo
sys.path.insert(0, os.path.dirname(__file__))
import make_video as mv
import music as mus

W, H, FPS, SR = 1080, 1920, 30, 44100
HANDLE = "@loquenadieteexplico"

LINES = [
    ("hook",   "Llegas a un semáforo en rojo, no viene nadie… y de pronto cambia a verde. ¿Cómo supo que estabas ahí?"),
    ("buried", "En muchos cruces no es una cámara. Es algo que está enterrado justo debajo de tus llantas."),
    ("loop",   "Mira el asfalto antes de la línea de pare. Esos cortes rectangulares esconden un cable enrollado: un lazo inductivo."),
    ("field",  "Por ese cable pasa corriente alterna, miles de veces por segundo, y crea un campo magnético invisible sobre el carril."),
    ("car",    "Cuando tu carro se detiene encima, el metal de su chasis altera ese campo."),
    ("freq",   "La inductancia del lazo baja, la frecuencia sube, y un detector en la caja junto al semáforo lo nota."),
    ("tiny",   "Es tan sensible que detecta cambios de menos del cero coma cero dos por ciento."),
    ("signal", "Entonces avisa al controlador: hay un vehículo esperando. Y el semáforo te da el verde cuando te toca."),
    ("metal",  "Por eso no importa cuánto pese tu carro. No funciona por presión, funciona por metal."),
    ("moto",   "Y por eso a veces una moto o una bici no lo activan. El truco: detente justo encima de las líneas del corte."),
    ("myth",   "¿Y hacer cambio de luces? Es un mito. Algunas ambulancias usan emisores que parpadean diez o catorce veces por segundo. Tus faros no pueden."),
    ("history", "Este sensor existe desde inicios de los años sesenta, y sigue siendo uno de los más usados del mundo."),
]
CTA = "¿En tu ciudad hay un semáforo que nunca cambia? Cuéntame cuál."

# ---------------------------------------------------------------- paleta
ASPH = (0.10, 0.11, 0.14); WALK = (0.16, 0.17, 0.21); BLD = (0.06, 0.07, 0.10)
LINE = (0.86, 0.87, 0.9); YEL = (1.0, 0.82, 0.04); BLUE = (0.25, 0.65, 1.0)
RED = (1.0, 0.25, 0.25); GREEN = (0.2, 0.95, 0.45); ORANGE = (1.0, 0.55, 0.15); WHITE = (1, 1, 1)
NAVY = (0.055, 0.09, 0.15)

LANE_L, LANE_C, LANE_R = 300, 540, 780
X_LANE = 660
CROSS_T, CROSS_B = 560, 890
STOP_Y = 945
LOOP = (585, 1010, 735, 1210)     # x0,y0,x1,y1
CAB = (835, 1110)                 # caja del detector
POLE = (835, 935)
CAR_STOP_Y = 1110


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def lerp(a, b, f): return a + (b - a) * f


# ---------------------------------------------------------------- piezas
def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_base(ctx):
    ctx.set_source_rgb(*BLD); ctx.paint()
    # azoteas
    rng = np.random.default_rng(3)
    for (x0, x1) in ((0, 215), (865, 1080)):
        for (y0, y1) in ((-200, CROSS_T - 10), (CROSS_B + 10, 2300)):
            y = y0
            while y < y1:
                h = rng.integers(160, 320)
                ctx.set_source_rgb(0.07 + rng.random() * 0.03, 0.08 + rng.random() * 0.03, 0.11 + rng.random() * 0.03)
                rrect(ctx, x0 + 10, y + 6, x1 - x0 - 20, min(h, y1 - y) - 12, 10); ctx.fill()
                y += h
    # aceras
    ctx.set_source_rgb(*WALK)
    ctx.rectangle(LANE_L - 80, -300, 80, 2600); ctx.fill(); ctx.rectangle(LANE_R, -300, 80, 2600); ctx.fill()
    ctx.rectangle(-100, CROSS_T - 70, 1300, 70); ctx.fill(); ctx.rectangle(-100, CROSS_B, 1300, 70); ctx.fill()
    # asfalto
    ctx.set_source_rgb(*ASPH)
    ctx.rectangle(LANE_L, -300, LANE_R - LANE_L, 2600); ctx.fill()
    ctx.rectangle(-100, CROSS_T, 1300, CROSS_B - CROSS_T); ctx.fill()
    # bordillos
    ctx.set_source_rgba(0.35, 0.36, 0.4, 1); ctx.set_line_width(4)
    for x in (LANE_L, LANE_R):
        for (a, b) in ((-300, CROSS_T), (CROSS_B, 2300)):
            ctx.move_to(x, a); ctx.line_to(x, b)
    for y in (CROSS_T, CROSS_B):
        for (a, b) in ((-100, LANE_L), (LANE_R, 1300)):
            ctx.move_to(a, y); ctx.line_to(b, y)
    ctx.stroke()
    # líneas: central amarilla, cebra, pare, eje cruce
    ctx.set_source_rgb(*YEL); ctx.set_line_width(6)
    for (a, b) in ((-300, CROSS_T), (CROSS_B + 70, 2300)):
        ctx.move_to(LANE_C - 5, a); ctx.line_to(LANE_C - 5, b); ctx.move_to(LANE_C + 5, a); ctx.line_to(LANE_C + 5, b)
    ctx.stroke()
    ctx.set_source_rgba(*LINE, 0.9)
    for x in range(LANE_L + 14, LANE_R - 20, 44):
        ctx.rectangle(x, CROSS_B + 8, 26, 56)
    ctx.fill()
    ctx.rectangle(LANE_C + 8, STOP_Y - 8, LANE_R - LANE_C - 12, 14); ctx.fill()
    ctx.set_dash([40, 34]); ctx.set_line_width(5)
    ctx.move_to(-100, (CROSS_T + CROSS_B) / 2); ctx.line_to(1300, (CROSS_T + CROSS_B) / 2); ctx.stroke(); ctx.set_dash([])
    # cortes del lazo (siempre visibles, tenues)
    loop_path(ctx, 0); ctx.set_source_rgba(0.3, 0.31, 0.35, 1); ctx.set_line_width(4); ctx.stroke()
    lead_path(ctx); ctx.stroke()
    # poste y caja
    ctx.set_source_rgb(0.25, 0.27, 0.32); rrect(ctx, CAB[0] - 26, CAB[1] - 34, 52, 68, 6); ctx.fill()
    ctx.set_source_rgb(0.4, 0.42, 0.48); ctx.set_line_width(14); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*POLE); ctx.line_to(X_LANE - 40, POLE[1]); ctx.stroke()
    ctx.set_source_rgb(0.3, 0.32, 0.36); ctx.arc(POLE[0], POLE[1], 16, 0, 2 * math.pi); ctx.fill()


def loop_path(ctx, inset):
    x0, y0, x1, y1 = LOOP
    ctx.rectangle(x0 + inset, y0 + inset, x1 - x0 - 2 * inset, y1 - y0 - 2 * inset)


def lead_path(ctx):
    ctx.move_to(LOOP[2], (LOOP[1] + LOOP[3]) / 2); ctx.line_to(CAB[0] - 26, (LOOP[1] + LOOP[3]) / 2)


def street_glows(ctx):
    for (x, y) in ((LANE_L - 40, 280), (LANE_R + 40, 760), (LANE_L - 40, 1350), (LANE_R + 40, 1820)):
        g = cairo.RadialGradient(x, y, 0, x, y, 260)
        g.add_color_stop_rgba(0, 1.0, 0.78, 0.45, 0.22); g.add_color_stop_rgba(1, 1.0, 0.78, 0.45, 0)
        ctx.set_source(g); ctx.arc(x, y, 260, 0, 2 * math.pi); ctx.fill()


def car(ctx, x, y, color=(0.86, 0.2, 0.22), heads=1.0, alpha=1.0, w=140, h=250):
    # conos de luz
    if heads > 0:
        for dx in (-w * 0.28, w * 0.28):
            g = cairo.LinearGradient(x + dx, y - h / 2, x + dx, y - h / 2 - 480)
            g.add_color_stop_rgba(0, 1, 0.95, 0.75, 0.32 * heads * alpha); g.add_color_stop_rgba(1, 1, 0.95, 0.75, 0)
            ctx.move_to(x + dx - 14, y - h / 2); ctx.line_to(x + dx - 120, y - h / 2 - 480)
            ctx.line_to(x + dx + 120, y - h / 2 - 480); ctx.line_to(x + dx + 14, y - h / 2); ctx.close_path()
            ctx.set_source(g); ctx.fill()
    ctx.set_source_rgba(0, 0, 0, 0.35 * alpha); rrect(ctx, x - w / 2 + 8, y - h / 2 + 12, w, h, 34); ctx.fill()
    ctx.set_source_rgba(*color, alpha); rrect(ctx, x - w / 2, y - h / 2, w, h, 34); ctx.fill()
    ctx.set_source_rgba(0.12, 0.16, 0.24, alpha); rrect(ctx, x - w / 2 + 16, y - h / 2 + 52, w - 32, 50, 12); ctx.fill()   # parabrisas
    ctx.set_source_rgba(color[0] * 0.75, color[1] * 0.75, color[2] * 0.75, alpha); rrect(ctx, x - w / 2 + 18, y - h / 2 + 108, w - 36, 90, 14); ctx.fill()  # techo
    ctx.set_source_rgba(0.12, 0.16, 0.24, alpha); rrect(ctx, x - w / 2 + 20, y + h / 2 - 52, w - 40, 30, 10); ctx.fill()
    ctx.set_source_rgba(1, 0.95, 0.75, alpha); rrect(ctx, x - w / 2 + 12, y - h / 2 + 4, 28, 12, 5); ctx.fill(); rrect(ctx, x + w / 2 - 40, y - h / 2 + 4, 28, 12, 5); ctx.fill()
    ctx.set_source_rgba(*RED, alpha); rrect(ctx, x - w / 2 + 12, y + h / 2 - 14, 30, 10, 4); ctx.fill(); rrect(ctx, x + w / 2 - 42, y + h / 2 - 14, 30, 10, 4); ctx.fill()


def moto(ctx, x, y):
    g = cairo.LinearGradient(x, y - 80, x, y - 480)
    g.add_color_stop_rgba(0, 1, 0.95, 0.75, 0.3); g.add_color_stop_rgba(1, 1, 0.95, 0.75, 0)
    ctx.move_to(x - 10, y - 80); ctx.line_to(x - 90, y - 480); ctx.line_to(x + 90, y - 480); ctx.line_to(x + 10, y - 80); ctx.close_path(); ctx.set_source(g); ctx.fill()
    ctx.set_source_rgb(0.15, 0.15, 0.18); rrect(ctx, x - 14, y - 80, 28, 160, 12); ctx.fill()
    ctx.set_source_rgb(0.2, 0.55, 0.95); rrect(ctx, x - 22, y - 40, 44, 70, 16); ctx.fill()
    ctx.set_source_rgb(0.95, 0.75, 0.2); ctx.arc(x, y + 10, 18, 0, 2 * math.pi); ctx.fill()        # casco
    ctx.set_source_rgb(0.6, 0.6, 0.65); ctx.set_line_width(8); ctx.move_to(x - 42, y - 50); ctx.line_to(x + 42, y - 50); ctx.stroke()


def field(ctx, t, strength, bend=0.0, cy=None):
    x0, y0, x1, y1 = LOOP
    for k in range(4):
        ph = (t * 0.9 + k / 4) % 1.0
        pad = 10 + ph * 90 * (1 - 0.55 * bend)
        a = strength * (1 - ph) * 0.9
        ctx.set_source_rgba(*BLUE, a); ctx.set_line_width(5)
        rrect(ctx, x0 - pad, y0 - pad, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad, 20 + pad * 0.4); ctx.stroke()


def eddy(ctx, x, y, t, a):
    for k in range(3):
        r = 30 + k * 26
        ctx.set_source_rgba(*ORANGE, a * (0.9 - k * 0.25)); ctx.set_line_width(5)
        s = t * 4 + k
        ctx.arc(x, y, r, s, s + 4.2); ctx.stroke()


def pill(ctx, x, y, text, bg=(0.07, 0.08, 0.11), fg=WHITE, border=None, size=40, alpha=1.0, mono=True):
    text = text.upper() if mono else text
    ctx.select_font_face("DejaVu Sans Mono" if mono else "Inter Black", 0, 1 if mono else 0); ctx.set_font_size(size)
    sp = size * 0.18 if mono else 0
    w = sum(ctx.text_extents(c)[4] + sp for c in text) - sp + size * 1.2
    h = size * 1.75
    rrect(ctx, x - w / 2, y - h / 2, w, h, h / 2)
    ctx.set_source_rgba(*bg, 0.92 * alpha); ctx.fill_preserve()
    ctx.set_source_rgba(*(border or (0.55, 0.2, 0.3)), alpha); ctx.set_line_width(3); ctx.stroke()
    cx = x - w / 2 + size * 0.6
    ctx.set_source_rgba(*fg, alpha)
    for c in text:
        ctx.move_to(cx, y + size * 0.36); ctx.show_text(c); cx += ctx.text_extents(c)[4] + sp


def mark(ctx, x, y, ok, alpha=1.0, s=34):
    ctx.new_path()
    ctx.set_source_rgba(*(GREEN if ok else RED), alpha); ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.arc(x, y, s + 10, 0, 2 * math.pi); ctx.stroke()
    if ok:
        ctx.move_to(x - s * 0.5, y); ctx.line_to(x - s * 0.1, y + s * 0.4); ctx.line_to(x + s * 0.55, y - s * 0.45)
    else:
        ctx.move_to(x - s * 0.45, y - s * 0.45); ctx.line_to(x + s * 0.45, y + s * 0.45); ctx.move_to(x + s * 0.45, y - s * 0.45); ctx.line_to(x - s * 0.45, y + s * 0.45)
    ctx.stroke()


def text(ctx, x, y, t, size, col=WHITE, alpha=1.0, font="Inter Black", anchor="c"):
    ctx.select_font_face(font, 0, 0); ctx.set_font_size(size); e = ctx.text_extents(t)
    if anchor == "c": x -= e[4] / 2
    ctx.move_to(x, y); ctx.text_path(t)
    ctx.set_source_rgba(0, 0, 0, 0.7 * alpha); ctx.set_line_width(size * 0.12); ctx.stroke_preserve()
    ctx.set_source_rgba(*col, alpha); ctx.fill()


# ---------------------------------------------------------------- HUD (pantalla)
def light_panel(ctx, state, alpha=1.0):
    x, y = 915, 540
    ctx.set_source_rgba(0.05, 0.06, 0.08, 0.95 * alpha); rrect(ctx, x - 50, y - 130, 100, 260, 26); ctx.fill()
    ctx.set_source_rgba(0.3, 0.32, 0.38, alpha); ctx.set_line_width(3); rrect(ctx, x - 50, y - 130, 100, 260, 26); ctx.stroke()
    for i, (col, on) in enumerate(((RED, state == "red"), (YEL, state == "yellow"), (GREEN, state == "green"))):
        cy = y - 80 + i * 80
        ctx.set_source_rgba(*(col if on else (col[0] * 0.18, col[1] * 0.18, col[2] * 0.18)), alpha)
        ctx.arc(x, cy, 30, 0, 2 * math.pi); ctx.fill()


def light_glow(ctx, state, alpha):
    x, y = 915, 540
    col = {"red": RED, "yellow": YEL, "green": GREEN}[state]; cy = y - 80 + ["red", "yellow", "green"].index(state) * 80
    ctx.set_source_rgba(*col, alpha); ctx.arc(x, cy, 40, 0, 2 * math.pi); ctx.fill()


def hud(ctx, det, freq, t, alpha=1.0, wave_f=1.0):
    x0, y0, w, h = 110, 1520, 860, 150
    ctx.set_source_rgba(0.04, 0.05, 0.07, 0.9 * alpha); rrect(ctx, x0, y0, w, h, 22); ctx.fill()
    ctx.set_source_rgba(0.55, 0.2, 0.3, alpha); ctx.set_line_width(3); rrect(ctx, x0, y0, w, h, 22); ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, 0.2 * alpha); ctx.move_to(x0 + w * 0.47, y0 + 22); ctx.line_to(x0 + w * 0.47, y0 + h - 22); ctx.stroke()
    ctx.select_font_face("DejaVu Sans Mono", 0, 1); ctx.set_font_size(24)
    ctx.set_source_rgba(0.7, 0.72, 0.78, alpha); ctx.move_to(x0 + 40, y0 + 46); ctx.show_text("DETECTOR")
    ctx.move_to(x0 + w * 0.47 + 40, y0 + 46); ctx.show_text("FRECUENCIA DEL LAZO")
    ok = det.startswith("VEH")
    ctx.select_font_face("Inter Black", 0, 0); ctx.set_font_size(38 if len(det) < 14 else 28)
    ctx.set_source_rgba(*((GREEN if ok else WHITE)), alpha); ctx.move_to(x0 + 40, y0 + 104); ctx.show_text(det)
    ctx.set_font_size(40); ctx.set_source_rgba(*WHITE, alpha); ctx.move_to(x0 + w * 0.47 + 40, y0 + 106); ctx.show_text(freq)
    # osciloscopio
    ox = x0 + w * 0.47 + 320; ctx.set_source_rgba(*BLUE, alpha); ctx.set_line_width(4)
    for i in range(0, 130, 3):
        yy = y0 + 92 + 26 * math.sin(i * 0.12 * wave_f + t * 14)
        (ctx.move_to if i == 0 else ctx.line_to)(ox + i, yy)
    ctx.stroke()


# ---------------------------------------------------------------- escenas
CAMS = {  # (cx, cy, zoom) en coordenadas del mundo; el centro se pinta en (540, 1010)
    "hook": (540, 1060, 1.0), "buried": (620, 1110, 1.25), "loop": (660, 1110, 1.7), "field": (660, 1110, 1.55),
    "car": (660, 1110, 1.35), "freq": (660, 1110, 1.35), "tiny": (660, 1110, 1.2), "signal": (620, 1040, 1.0),
    "metal": (660, 1110, 1.3), "moto": (660, 1110, 1.45), "myth": (600, 1150, 0.95), "history": (560, 1050, 1.0),
    "cta": (560, 1050, 1.0),
}


def scene_state(sc, p, t):
    s = dict(car_y=None, car_alpha=1.0, heads=1.0, loopglow=0.0, turns=0.0, field=0.0, bend=0.0, eddy=0.0,
             pulse=None, light="red", det="SIN VEHÍCULO", freq="40,000 kHz", wave=1.0, moto=None, amb=None, hud=0.0)
    if sc == "hook":
        s["car_y"] = lerp(2100, CAR_STOP_Y, ease(p / 0.55)); s["light"] = "green" if p > 0.62 else "red"
        s["det"] = "—"; s["freq"] = "—"
    elif sc == "buried":
        s["car_y"] = CAR_STOP_Y; s["car_alpha"] = lerp(1, 0.25, ease(p / 0.5)); s["loopglow"] = ease((p - 0.35) / 0.3)
    elif sc == "loop":
        s["car_y"] = None; s["loopglow"] = 1; s["turns"] = ease((p - 0.4) / 0.3)
    elif sc == "field":
        s["loopglow"] = 1; s["turns"] = 1; s["field"] = ease(p / 0.25); s["hud"] = ease((p - 0.3) / 0.15)
    elif sc in ("car", "freq", "tiny"):
        s["loopglow"] = 1; s["turns"] = 1; s["field"] = 1; s["hud"] = 1
        if sc == "car":
            s["car_y"] = lerp(1900, CAR_STOP_Y, ease(p / 0.5)); s["car_alpha"] = 0.55
            near = ease((p - 0.35) / 0.2); s["bend"] = near; s["eddy"] = near
        else:
            s["car_y"] = CAR_STOP_Y; s["car_alpha"] = 0.55; s["bend"] = 1; s["eddy"] = 1
            f = ease((p - 0.25) / 0.4) if sc == "freq" else 1
            s["freq"] = f"40,{int(round(8 * f)):03d} kHz"; s["wave"] = 1 + 0.12 * f
            if sc == "freq" and p > 0.75: s["det"] = "VEHÍCULO DETECTADO"
            if sc == "tiny": s["det"] = "VEHÍCULO DETECTADO"
    elif sc == "signal":
        s["car_y"] = CAR_STOP_Y; s["loopglow"] = 0.6; s["field"] = 0.5; s["bend"] = 1; s["hud"] = 1
        s["det"] = "VEHÍCULO DETECTADO"; s["freq"] = "40,008 kHz"; s["wave"] = 1.12
        s["pulse"] = ease(p / 0.45); s["light"] = "green" if p > 0.5 else "red"
    elif sc == "metal":
        s["car_y"] = CAR_STOP_Y; s["loopglow"] = 0.8; s["field"] = 0.8; s["bend"] = 1; s["eddy"] = 1; s["light"] = "green"
    elif sc == "moto":
        s["loopglow"] = 1; s["field"] = 1; s["hud"] = 1
        mx = lerp(X_LANE, LOOP[0] + 4, ease((p - 0.55) / 0.2)); s["moto"] = (mx, 1110)
        on = p > 0.72; s["bend"] = 1 if on else 0.1; s["eddy"] = 1 if on else 0
        s["det"] = "VEHÍCULO DETECTADO" if on else "SIN VEHÍCULO"; s["freq"] = "40,003 kHz" if on else "40,000 kHz"
        s["wave"] = 1.05 if on else 1
    elif sc == "myth":
        s["car_y"] = 1350; s["heads"] = 1.0 if (p > 0.45 or int(t * 4) % 2 == 0) else 0.0
        s["amb"] = lerp(2300, 1700, ease((p - 0.45) / 0.25)) if p > 0.45 else None
        s["light"] = "green" if p > 0.82 else "red"
    elif sc in ("history", "cta"):
        s["car_y"] = CAR_STOP_Y; s["loopglow"] = 1; s["field"] = 0.7; s["bend"] = 1; s["light"] = "green"
    return s


def draw_world(ctx, glow, s, sc, p, t):
    """ctx: capa nítida; glow: capa de brillo (se desenfoca)."""
    for c in (ctx, glow):
        if s["loopglow"] > 0:
            loop_path(c, 0); c.set_source_rgba(*YEL, s["loopglow"]); c.set_line_width(7); c.stroke()
            lead_path(c); c.stroke()
        if s["turns"] > 0:
            for k in (12, 24):
                loop_path(c, k); c.set_source_rgba(*YEL, 0.8 * s["turns"]); c.set_line_width(4); c.stroke()
        if s["field"] > 0:
            field(c, t, s["field"], s["bend"])
        if s["pulse"] is not None and 0 < s["pulse"] < 1:
            q = s["pulse"]
            pts = [(LOOP[2], (LOOP[1] + LOOP[3]) / 2), (CAB[0] - 26, (LOOP[1] + LOOP[3]) / 2), (CAB[0], CAB[1] - 30), POLE]
            seg = [math.dist(pts[i], pts[i + 1]) for i in range(3)]; d = q * sum(seg); acc = 0
            for i, sl in enumerate(seg):
                if acc + sl >= d:
                    f = (d - acc) / sl; x = lerp(pts[i][0], pts[i + 1][0], f); y = lerp(pts[i][1], pts[i + 1][1], f)
                    c.set_source_rgba(*GREEN, 1); c.arc(x, y, 14, 0, 2 * math.pi); c.fill(); break
                acc += sl
        if s["eddy"] > 0 and (s["car_y"] or s["moto"]):
            ex, ey = (X_LANE, s["car_y"]) if s["car_y"] else s["moto"]
            eddy(c, ex, ey, t, s["eddy"])
    if s["car_y"] is not None:
        car(ctx, X_LANE, s["car_y"], heads=s["heads"], alpha=s["car_alpha"])
    if s["moto"]:
        moto(ctx, *s["moto"])
    if s["amb"] is not None:
        car(ctx, X_LANE, s["amb"], color=(0.92, 0.93, 0.95), w=150, h=290)
        on = int(t * 14) % 2 == 0
        for c in (ctx, glow):
            c.set_source_rgba(*(RED if on else BLUE), 1); rrect(c, X_LANE - 50, s["amb"] - 40, 100, 22, 8); c.fill()
            if on:
                c.set_source_rgba(1, 1, 1, 0.9); c.arc(X_LANE, s["amb"] - 150, 20, 0, 2 * math.pi); c.fill()


def overlays(ctx, s, sc, p, t, glow):
    """Etiquetas y marcas en coordenadas de pantalla."""
    q = lambda a, b=0.12: ease((p - a) / b)
    if sc not in ("tiny", "history", "cta"):
        light_panel(ctx, s["light"]); light_glow(glow, s["light"], 1.0)
    if s["hud"] > 0:
        hud(ctx, s["det"], s["freq"], t, s["hud"], s["wave"])
    if sc == "hook":
        pill(ctx, 540, 1430, "En rojo", alpha=q(0.15)) if p < 0.62 else pill(ctx, 540, 1430, "¿Cómo lo supo?", border=YEL, alpha=q(0.62, 0.08))
    elif sc == "buried":
        pill(ctx, 540, 1430, "Bajo tus llantas", border=YEL, alpha=q(0.4))
        if p < 0.5: mark(ctx, 300, 640, False, alpha=q(0.05)); text(ctx, 300, 740, "CÁMARA", 40, alpha=q(0.05))
    elif sc == "loop":
        pill(ctx, 540, 1430, "Lazo inductivo", border=YEL, alpha=q(0.45))
    elif sc == "field":
        pill(ctx, 540, 1400, "Corriente alterna", border=BLUE, alpha=q(0.05))
    elif sc == "car":
        pill(ctx, 540, 1400, "Metal = campo alterado", border=ORANGE, size=34, alpha=q(0.55))
    elif sc == "freq":
        pill(ctx, 320, 1400, "Inductancia ↓", border=ORANGE, size=34, alpha=q(0.05))
        pill(ctx, 780, 1400, "Frecuencia ↑", border=BLUE, size=34, alpha=q(0.25))
    elif sc == "tiny":
        text(ctx, 540, 620, "< 0,02 %", 190, YEL, alpha=q(0.05, 0.1))
        text(ctx, 540, 700, "de cambio basta", 50, alpha=q(0.15, 0.1), font="Inter")
    elif sc == "signal":
        if p > 0.5: pill(ctx, 540, 1400, "Verde ✓", bg=(0.05, 0.2, 0.1), border=GREEN, alpha=q(0.5, 0.08))
    elif sc == "metal":
        text(ctx, 300, 700, "PESO", 70, alpha=q(0.05)); mark(ctx, 300, 790, False, alpha=q(0.05))
        text(ctx, 780, 700, "METAL", 70, YEL, alpha=q(0.45)); mark(ctx, 780, 790, True, alpha=q(0.45))
    elif sc == "moto":
        if p < 0.72: mark(ctx, 820, 760, False, alpha=q(0.3))
        else: mark(ctx, 820, 760, True, alpha=q(0.72, 0.06)); pill(ctx, 540, 1400, "Sobre el corte", border=YEL, alpha=q(0.72, 0.06))
    elif sc == "myth":
        if p < 0.45: pill(ctx, 540, 1430, "Cambio de luces", alpha=q(0.05)); mark(ctx, 540, 640, False, alpha=q(0.2))
        else: pill(ctx, 540, 1640, "Emisor 10–14 Hz", border=GREEN, alpha=q(0.5))
        if p < 0.45: text(ctx, 540, 800, "MITO", 110, RED, alpha=q(0.2))
    elif sc == "history":
        text(ctx, 540, 600, "DESDE LOS", 70, alpha=q(0.02)); text(ctx, 540, 740, "AÑOS 60", 160, YEL, alpha=q(0.1))
    elif sc == "cta":
        text(ctx, 540, 640, "¿Y EN TU CIUDAD?", 84, YEL, alpha=q(0.02)); text(ctx, 540, 720, "Cuéntame en los comentarios", 46, alpha=q(0.15), font="Inter")


# ---------------------------------------------------------------- audio extra
def chime(n, at):
    a = np.zeros(n, np.float32); s = int(at * SR); L = int(0.6 * SR)
    if s + L < n:
        tt = np.arange(L) / SR
        a[s:s + L] = (0.5 * np.sin(2 * np.pi * 1320 * tt) + 0.35 * np.sin(2 * np.pi * 1760 * tt)) * np.exp(-tt * 7)
    return a


CUES = {"hook": (0.62, "verde"), "signal": (0.5, "verde"), "metal": (0.45, "metal"), "moto": (0.55, "detente"), "myth": (0.45, "algunas")}


def recorded_voice(mp3, scenes, texts, tmp, lead=0.25, gap=0.38, tail=1.0):
    """Narración de ElevenLabs (mp3 + json de alignment): agrega pausas entre párrafos y devuelve tiempos por palabra."""
    wav = os.path.join(tmp, "src.wav"); mv.run(["ffmpeg", "-y", "-i", mp3, "-ac", "1", "-ar", str(SR), wav])
    import wave
    with wave.open(wav) as w: a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    al = json.load(open(os.path.splitext(mp3)[0] + ".json")); ch = al["characters"]
    st, en = al["character_start_times_seconds"], al["character_end_times_seconds"]; full = "".join(ch)
    idx, pos = [], 0
    for t in texts:
        j = full.index(t, pos); idx.append((j, j + len(t) - 1)); pos = j + len(t)
    cuts = [0]                                  # corte en el punto más silencioso entre párrafos
    env = np.convolve(np.abs(a), np.ones(441) / 441, "same")
    for (_, e), (j, _) in zip(idx, idx[1:]):
        lo, hi = int((en[e] - 0.06) * SR), int((st[j] + 0.06) * SR); cuts.append(lo + int(np.argmin(env[lo:hi])))
    cuts.append(len(a))
    parts, words, spans, t = [np.zeros(int(lead * SR), np.float32)], [], [], lead
    for k, sc in enumerate(scenes):
        seg = a[cuts[k]:cuts[k + 1]].copy(); f = min(220, len(seg) // 4)
        seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        off = t - cuts[k] / SR; j, e = idx[k]; spans.append([sc, t, t + len(seg) / SR]); i = j
        for tok in texts[k].split():
            i = full.index(tok, i); words.append((tok, st[i] + off, en[i + len(tok) - 1] + off)); i += len(tok)
        g = gap if k < len(scenes) - 1 else tail
        parts += [seg, np.zeros(int(g * SR), np.float32)]; t += len(seg) / SR + int(g * SR) / SR
    return np.concatenate(parts), words, spans


def main():
    out = sys.argv[1]; stills = None
    if "--stills" in sys.argv:
        stills = [float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")]
    tmp = tempfile.mkdtemp(prefix="sem_")
    scenes = [s for s, _ in LINES] + ["cta"]; texts = [t for _, t in LINES] + [CTA]
    if "--voice" in sys.argv:
        voice, words, spans = recorded_voice(sys.argv[sys.argv.index("--voice") + 1], scenes, texts, tmp)
    else:
        clips = mv.tts_lines([{"text": t} for t in texts], "/home/claude/voices/vits-piper-es_MX-claude-high", 1.06, tmp)
        t = 0.3; parts = [np.zeros(int(t * SR), np.float32)]; words = []; spans = []
        for (txt, au), sc in zip(clips, scenes):
            d = len(au) / SR; spans.append([sc, t, t + d]); words += mv.word_timings(txt, t, d)
            g = mv.pause_after(txt); parts += [au, np.zeros(int(g * SR), np.float32)]; t += d + g
        parts.append(np.zeros(int(0.8 * SR), np.float32))
        voice = np.concatenate(parts)
    dur = len(voice) / SR; N = len(voice)
    tl = []
    for sc, s, e in spans:
        if tl: tl[-1][2] = s
        tl.append([sc, s, e])
    tl[0][1] = 0; tl[-1][2] = dur
    cues = {}   # escena -> (p del evento en la animación, p real en que se dice la palabra)
    for sc, (p_ev, key) in CUES.items():
        s0, s1 = next((x[1], x[2]) for x in tl if x[0] == sc)
        w = next((w for w in words if s0 - 0.05 <= w[1] < s1 and w[0].lower().strip("¿?¡!.,:;…") == key), None)
        if w: cues[sc] = (p_ev, (w[1] - s0) / (s1 - s0))
    def warp(sc, p):
        if sc not in cues: return p
        ev, at = cues[sc]
        return p / at * ev if p < at else ev + (p - at) / (1 - at) * (1 - ev)
    sig = next(x for x in tl if x[0] == "signal")
    v = voice / np.abs(voice).max() * 0.95 + 0.25 * chime(N, sig[1] + cues.get('signal', (0.5, 0.5))[1] * (sig[2] - sig[1]))
    mv.write_wav(f"{tmp}/voice.wav", v / max(1, np.abs(v).max()))
    en = dict(hook=2, buried=0, loop=1, field=2, car=2, freq=2, tiny=1, signal=3, metal=2, moto=2, myth=1, history=1, cta=2)
    hit = sig[1] + cues.get('signal', (0.5, 0.5))[1] * (sig[2] - sig[1])
    mus.score("tecno", [tuple(x) for x in tl], dur, f"{tmp}/music.wav", en, [hit], 11); mus.mix(f"{tmp}/voice.wav", f"{tmp}/music.wav", f"{tmp}/mix.wav", dur)
    if "--audio" in sys.argv:
        src = sys.argv[sys.argv.index("--audio") + 1]
        mv.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-i", f"{tmp}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]); print(out, dur); return
    # subtítulos arriba
    mv.build_ass(mv.group_words(words), "&H000AD6FF", f"{tmp}/subs.ass")
    s_ = open(f"{tmp}/subs.ass").read().replace(f"\\pos({W//2},{int(H*0.62)})", f"\\pos({W//2},300)").replace(",118,", ",86,").replace(",9,4,5,", ",7,3,5,")
    open(f"{tmp}/subs.ass", "w").write(s_)

    base = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1400, 2600)
    bctx = cairo.Context(base); bctx.translate(150, 300); draw_base(bctx); street_glows(bctx)
    rng = np.random.default_rng(1)
    grains = [rng.integers(0, 9, (H, W), dtype=np.uint8) for _ in range(1)]
    grains = [cv2.merge([g, g, g, np.zeros_like(g)]) for g in grains]
    vig = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); vc = cairo.Context(vig)
    g = cairo.RadialGradient(W / 2, H * 0.55, H * 0.25, W / 2, H * 0.55, H * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.75); vc.set_source(g); vc.paint()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    gsurf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 4, H // 4)

    ff = None
    if stills is None:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-i", f"{tmp}/mix.wav", "-vf", f"ass={tmp}/subs.ass", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p",
                               "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-t", f"{dur:.2f}", out], stdin=subprocess.PIPE)
    frames = [int(x * FPS) for x in stills] if stills else range(int(dur * FPS))
    cam = None
    for i in frames:
        tt = i / FPS
        k = next(j for j, x in enumerate(tl) if x[1] <= tt < x[2] or j == len(tl) - 1)
        sc, s0, s1 = tl[k]; p = warp(sc, (tt - s0) / (s1 - s0)); lt = tt - s0
        # cámara: transición suave desde la escena anterior
        tgt = CAMS[sc]; prev = CAMS[tl[k - 1][0]] if k > 0 else tgt
        f = ease(lt / 0.7); cx, cy, z = [lerp(a, b, f) for a, b in zip(prev, tgt)]
        z *= 1 + 0.03 * ease(p)
        st = scene_state(sc, p, lt)
        ctx = cairo.Context(surf); gctx = cairo.Context(gsurf)
        gctx.set_operator(cairo.OPERATOR_CLEAR); gctx.paint(); gctx.set_operator(cairo.OPERATOR_OVER)
        for c, sc_ in ((ctx, 1.0), (gctx, 0.25)):
            c.save(); c.scale(sc_, sc_); c.translate(540, 1010); c.scale(z, z); c.translate(-cx, -cy)
        ctx.save(); ctx.translate(-150, -300); ctx.set_source_surface(base); ctx.paint(); ctx.restore()
        draw_world(ctx, gctx, st, sc, p, lt)
        ctx.restore(); gctx.restore()
        gctx.save(); gctx.scale(0.25, 0.25)
        ctx.set_source_surface(vig); ctx.paint()
        overlays(ctx, st, sc, p, lt, gctx)
        gctx.restore()
        text(ctx, 540, 1800, HANDLE, 30, (0.75, 0.78, 0.85), alpha=0.6, font="Inter")
        surf.flush(); gsurf.flush()
        fr = np.ndarray((H, W, 4), np.uint8, surf.get_data())
        gl = np.ndarray((H // 4, W // 4, 4), np.uint8, gsurf.get_data())
        gl = cv2.GaussianBlur(gl, (0, 0), 9)
        gl = cv2.resize(gl, (W, H), interpolation=cv2.INTER_LINEAR)
        frame = cv2.add(fr, gl); frame = cv2.add(frame, gl)
        frame = cv2.add(frame, grains[0])
        if ff:
            ff.stdin.write(frame.tobytes())
        else:
            cv2.imwrite(os.path.join(os.path.dirname(out) or ".", f"still_{tt:05.1f}.png"), frame[:, :, :3])
    if ff:
        ff.stdin.close(); ff.wait()
    print(json.dumps({"out": out, "duration": round(dur, 2), "cues": {k: [round(z, 2) for z in v] for k, v in cues.items()}, "scenes": [(a, round(b, 1)) for a, b, c in tl]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
