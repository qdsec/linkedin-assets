#!/usr/bin/env python3
"""Música original por tema: compone un MIDI que sigue las escenas y lo toca FluidSynth con FluidR3 (licencia MIT).
score(mood, scenes, dur, wav, energy, hits, seed)   scenes=[(nombre, ini, fin)], energy={nombre: 0..3}, hits=[segundos]
mix(voice, music, out, extra=None)                  baja la música cuando hay voz y deja el total en -14 LUFS"""
import json, math, os, random, re, subprocess
import mido
SF = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
SCALES = {"maj": [0, 2, 4, 5, 7, 9, 11], "min": [0, 2, 3, 5, 7, 8, 10], "mix": [0, 2, 4, 5, 7, 9, 10], "dor": [0, 2, 3, 5, 7, 9, 10], "hmin": [0, 2, 3, 5, 7, 8, 11], "lyd": [0, 2, 4, 6, 7, 9, 11]}
# Capas: (energía mínima, energía máxima, instrumento GM, tipo, octava, volumen, paneo, dato)
#  arp  = orden de notas del acorde repartidas en el compás     bass/stab = [(pulso, grado del acorde, duración)]
#  mel  = compases que se alternan [[(pulso, grado de escala desde la raíz del acorde, duración)], ...]   pad = acorde largo
#  perc = [(pulso, nota GM de batería, volumen)]
MOODS = {
 "intriga": dict(bpm=104, beats=4, key=50, scale="min", prog=[0, 5, 3, 4, 0, 5, 6, 4], fix={4: "maj"}, layers=[
    (0, 3, 45, "arp", 1, 74, 40, [0, 2, 3, 2, 4, 2, 3, 2]), (0, 0, 8, "mel", 2, 60, 84, [[(0, 4, 1), (2.5, 2, 1)], [(1, 7, 1)], [(0, 4, 1), (2.5, 5, 1)], []]),
    (0, 3, 43, "bass", -1, 88, 64, [(0, 0, 1.4), (2.5, 0, 1)]), (1, 3, 12, "mel", 1, 72, 88, [[(1.5, 4, .5), (2, 7, .5), (3, 5, .5)], [], [(1.5, 2, .5), (2, 4, .5), (3.5, 0, .5)], [(3, 4, .5)]]),
    (2, 3, 48, "stab", 0, 62, 70, [(0, 0, .4), (1.5, 0, .4), (3, 0, .4)]), (3, 3, 60, "mel", 0, 74, 50, [[(0, 0, 3)], [(0, 2, 2), (2, 1, 1.6)], [(0, 0, 3)], [(0, 2, 3.6)]]),
    (1, 3, 0, "perc", 0, 0, 64, [(i * .5, 70, 46 + 14 * (i % 2 == 0)) for i in range(8)]), (2, 3, 0, "perc", 0, 0, 64, [(0, 36, 84), (2.5, 36, 70), (1, 37, 50), (3, 37, 56)]), (3, 3, 0, "perc", 0, 0, 64, [(0, 41, 88), (1.5, 41, 66), (2, 43, 74), (3.5, 43, 64)])]),
 "villancico": dict(bpm=216, beats=6, key=55, scale="maj", prog=[0, 3, 4, 0, 5, 3, 4, 0], layers=[
    (0, 3, 24, "arp", 0, 78, 44, [0, 2, 3, 4, 3, 2]), (0, 0, 10, "mel", 2, 66, 80, [[(0, 4, 2), (3, 2, 2)], [(0, 4, 4)], [(0, 1, 2), (3, 4, 2)], [(0, 0, 5)]]),
    (1, 3, 32, "bass", -1, 92, 64, [(0, 0, 2.4), (3, 2, 2)]), (1, 3, 9, "mel", 2, 58, 86, [[(0, 4, 1), (1, 5, 1), (2, 4, 1), (3, 2, 2)], [(0, 4, 1), (1, 5, 1), (2, 7, 1), (3, 4, 2)], [(0, 1, 2), (3, 2, 1), (4, 1, 1)], [(0, 0, 5)]]),
    (2, 3, 25, "stab", 1, 54, 96, [(0, 0, .8), (2, 0, .6), (3, 0, .8), (5, 0, .6)]), (3, 3, 75, "mel", 1, 84, 36, [[(0, 4, 2), (2, 5, 1), (3, 4, 1), (4, 2, 2)], [(0, 4, 2), (2, 5, 1), (3, 7, 3)], [(0, 8, 2), (2, 7, 1), (3, 5, 1), (4, 4, 2)], [(0, 2, 3), (3, 0, 2.6)]]),
    (1, 3, 0, "perc", 0, 0, 64, [(0, 83, 62), (2, 83, 44), (3, 83, 56), (5, 83, 44)]), (2, 3, 0, "perc", 0, 0, 64, [(0, 41, 88), (3, 43, 70), (5, 43, 56), (2, 70, 48), (4, 70, 44)]), (3, 3, 0, "perc", 0, 0, 64, [(3, 39, 60), (0, 36, 80), (1, 54, 46), (4, 54, 46)])]),
 "romano": dict(bpm=100, beats=4, key=50, scale="mix", prog=[0, 6, 3, 0, 0, 6, 4, 0], layers=[
    (0, 3, 46, "arp", 1, 80, 42, [0, 1, 2, 3, 4, 3, 2, 1]), (0, 0, 88, "pad", 0, 44, 64, None), (0, 3, 43, "bass", -1, 84, 64, [(0, 0, 1.8), (2, 2, 1.4)]),
    (1, 3, 45, "stab", 0, 70, 80, [(1, 0, .3), (3, 0, .3), (3.5, 0, .3)]), (1, 2, 73, "mel", 2, 66, 88, [[(0, 4, 1.5), (1.5, 5, .5), (2, 4, 1)], [(0, 2, 1), (1, 3, 1), (2, 2, 1.8)], [(0, 4, 1), (1, 5, 1), (2, 7, 1.5)], [(0, 4, 3)]]),
    (2, 3, 48, "pad", 0, 54, 64, None), (3, 3, 60, "mel", 1, 84, 48, [[(0, 0, 1.5), (1.5, 2, .5), (2, 4, 2)], [(0, 4, 1), (1, 3, 1), (2, 2, 2)], [(0, 2, 1), (1, 4, 1), (2, 7, 2)], [(0, 4, 1.5), (1.5, 2, .5), (2, 0, 1.8)]]),
    (1, 3, 0, "perc", 0, 0, 64, [(0, 54, 54), (1, 54, 40), (2, 54, 50), (3, 54, 42)]), (2, 3, 47, "bass", -1, 86, 64, [(0, 0, .8), (2, 2, .5), (3.5, 2, .4)]), (3, 3, 0, "perc", 0, 0, 64, [(0, 41, 86), (2, 41, 74), (3, 43, 60), (3.5, 43, 66)])]),
 "jugueton": dict(bpm=120, beats=4, key=48, scale="maj", prog=[0, 5, 1, 4, 0, 3, 4, 0], layers=[
    (0, 3, 45, "stab", 1, 78, 46, [(1, 0, .3), (3, 0, .3)]), (0, 3, 58, "bass", -1, 78, 64, [(0, 0, .5), (2, 2, .5)]), (1, 3, 13, "mel", 2, 74, 86, [[(0, 4, .5), (.5, 5, .5), (1, 4, .5), (2, 2, .5), (3, 0, .5)], [(0, 2, .5), (1, 4, .5), (2.5, 5, .5)], [(0, 7, .5), (.5, 5, .5), (1, 4, .5), (2, 2, .5)], [(0, 1, .5), (1, 0, .8)]]),
    (2, 3, 71, "mel", 1, 72, 40, [[], [(2, 4, .4), (2.5, 3, .4), (3, 2, .8)], [], [(1.5, 4, .4), (2, 5, .4), (2.5, 7, 1)]]), (1, 3, 0, "perc", 0, 0, 64, [(i, 42, 48) for i in range(4)] + [(1, 37, 58), (3, 37, 60)]), (2, 3, 0, "perc", 0, 0, 64, [(0, 36, 80), (2, 36, 74), (1.5, 76, 54), (3.5, 77, 54)]), (3, 3, 0, "perc", 0, 0, 64, [(1, 39, 66), (3, 39, 70), (.5, 54, 44), (2.5, 54, 44)])]),
 "tecno": dict(bpm=112, beats=4, key=45, scale="dor", prog=[0, 0, 3, 3, 5, 5, 6, 6], layers=[
    (0, 3, 81, "arp", 1, 46, 50, [0, 2, 3, 4, 2, 3, 4, 3, 0, 2, 3, 4, 2, 3, 4, 3]), (0, 3, 38, "bass", -1, 88, 64, [(0, 0, .7), (1.5, 0, .4), (2.5, 3, .4), (3, 0, .6)]), (0, 1, 89, "pad", 0, 46, 64, None), (2, 3, 11, "mel", 1, 74, 88, [[(0, 4, .5), (1.5, 5, .5), (3, 2, .5)], [(.5, 4, .5), (2, 7, 1)], [], [(1, 4, .5), (2.5, 2, .5)]]),
    (1, 3, 0, "perc", 0, 0, 64, [(i * .5, 42, 44 + 16 * (i % 2)) for i in range(8)]), (1, 3, 0, "perc", 0, 0, 64, [(0, 36, 92), (2, 36, 84), (1, 39, 62), (3, 39, 66)]), (3, 3, 0, "perc", 0, 0, 64, [(1, 36, 80), (3, 36, 80), (1.5, 46, 56), (3.5, 46, 58)])]),
 "urbano": dict(bpm=102, beats=4, key=52, scale="dor", prog=[0, 3, 0, 3, 5, 6, 0, 0], layers=[
    (0, 3, 36, "bass", -1, 90, 64, [(0, 0, .5), (.75, 0, .25), (1.5, 3, .4), (2.5, 0, .4), (3.25, 2, .5)]), (0, 0, 11, "mel", 2, 60, 84, [[(0, 4, 1), (2.5, 2, 1)], [(1, 7, 1)]]),
    (1, 3, 28, "stab", 1, 62, 96, [(.5, 0, .15), (1, 0, .12), (1.75, 0, .15), (2.5, 0, .15), (3, 0, .12), (3.75, 0, .15)]), (2, 3, 7, "arp", 1, 52, 36, [0, 2, 3, 2, 1, 2, 3, 4]),
    (1, 3, 11, "mel", 2, 64, 80, [[(0, 4, .5), (1.5, 5, .5), (2, 7, .8)], [], [(.5, 4, .5), (1.5, 2, .5), (3, 1, .5)], [(0, 0, 1)]]),
    (1, 3, 0, "perc", 0, 0, 64, [(i * .5, 42, 42 + 14 * (i % 2)) for i in range(8)]), (1, 3, 0, "perc", 0, 0, 64, [(0, 36, 90), (1.5, 36, 66), (2.5, 36, 80), (1, 39, 62), (3, 39, 68)]), (3, 3, 0, "perc", 0, 0, 64, [(.5, 54, 46), (1.5, 54, 46), (2.5, 54, 46), (3.5, 46, 58)])]),
 "epico": dict(bpm=92, beats=4, key=48, scale="lyd", prog=[0, 1, 5, 4, 0, 1, 2, 4], layers=[
    (0, 3, 89, "pad", 0, 52, 64, None), (0, 3, 48, "arp", 1, 50, 44, [0, 2, 3, 2, 4, 2, 3, 2, 0, 2, 3, 2, 4, 2, 3, 2]), (1, 3, 43, "bass", -1, 90, 64, [(0, 0, 3.6)]), (2, 3, 60, "mel", 0, 84, 52, [[(0, 0, 2), (2, 4, 2)], [(0, 3, 3.6)], [(0, 4, 2), (2, 2, 2)], [(0, 1, 3.6)]]),
    (2, 3, 0, "perc", 0, 0, 64, [(0, 41, 96), (1.5, 41, 70), (2, 43, 84), (3, 41, 78), (3.5, 43, 70)]), (3, 3, 52, "pad", 1, 58, 64, None), (3, 3, 0, "perc", 0, 0, 64, [(0, 36, 96), (2, 36, 90), (3.75, 41, 60)])]),
 "calido": dict(bpm=96, beats=4, key=53, scale="maj", prog=[0, 4, 5, 3, 0, 2, 3, 4], layers=[
    (0, 3, 24, "arp", 0, 78, 44, [0, 2, 3, 4, 3, 2, 4, 3]), (0, 3, 32, "bass", -1, 80, 64, [(0, 0, 1.6), (2, 2, 1.4)]), (1, 3, 108, "mel", 2, 66, 84, [[(0, 4, .5), (1, 5, .5), (2, 4, 1)], [(.5, 2, .5), (2, 1, 1)], [(0, 4, .5), (1, 7, 1)], [(1, 5, .5), (2, 4, 1)]]),
    (2, 3, 73, "mel", 1, 66, 50, [[], [(0, 4, 2), (2, 5, 1.6)], [], [(0, 2, 3)]]), (1, 3, 0, "perc", 0, 0, 64, [(i * .5, 70, 34 + 12 * (i % 2)) for i in range(8)]), (2, 3, 0, "perc", 0, 0, 64, [(0, 36, 70), (2.5, 36, 56), (1, 37, 46), (3, 37, 50)]), (3, 3, 0, "perc", 0, 0, 64, [(1, 39, 54), (3, 39, 58)])]),
 "vals": dict(bpm=138, beats=3, key=50, scale="lyd", prog=[0, 5, 1, 4, 0, 2, 3, 4], layers=[      # vals de los planetas: astronomía, relojes, cosas que giran
    (0, 3, 46, "arp", 1, 72, 44, [0, 2, 3, 4, 3, 2]), (0, 3, 45, "bass", -1, 88, 64, [(0, 0, .9)]), (0, 1, 8, "mel", 2, 60, 86, [[(0, 4, 2)], [(1, 2, 1), (2, 4, 1)], [(0, 7, 2)], []]),
    (1, 3, 45, "stab", 0, 62, 78, [(1, 0, .3), (2, 0, .3)]), (2, 3, 9, "mel", 2, 60, 88, [[(0, 4, 1), (1, 5, 1), (2, 7, 1)], [(0, 4, 2)], [(0, 2, 1), (1, 4, 1), (2, 1, 1)], [(0, 0, 2.6)]]),
    (2, 3, 73, "mel", 1, 64, 40, [[(0, 4, 2.6)], [(0, 2, 1.5), (1.5, 4, 1.2)], [(0, 7, 2.6)], [(0, 4, 1), (1, 2, 1.6)]]), (3, 3, 48, "pad", 0, 50, 64, None),
    (1, 3, 0, "perc", 0, 0, 64, [(0, 81, 40), (1, 70, 40), (2, 70, 34)]), (2, 3, 0, "perc", 0, 0, 64, [(0, 41, 78), (1, 54, 40), (2, 54, 36)]), (3, 3, 0, "perc", 0, 0, 64, [(0, 36, 78), (2.5, 43, 52)])]),
 "neon": dict(bpm=98, beats=4, key=45, scale="mix", prog=[0, 3, 6, 0, 0, 5, 6, 4], layers=[      # noche de ciudad y sonido: piano eléctrico, bajo sintético y campanitas
    (0, 3, 4, "stab", 1, 66, 50, [(0, 0, 1.2), (2.5, 0, .9)]), (0, 3, 39, "bass", -1, 84, 64, [(0, 0, .4), (.5, 0, .3), (1.5, 0, .4), (2, 3, .4), (3, 2, .4), (3.5, 0, .3)]), (0, 1, 50, "pad", 0, 40, 64, None),
    (1, 3, 98, "mel", 1, 52, 86, [[(0, 4, .5), (1, 2, .5), (2.5, 7, 1)], [], [(.5, 4, .5), (1.5, 5, .5), (3, 4, .5)], []]), (2, 3, 80, "arp", 1, 34, 40, [0, 2, 3, 4, 3, 2, 4, 3]), (3, 3, 11, "mel", 2, 62, 76, [[(0, 7, .5), (.5, 5, .5), (1, 4, 1)], [(2, 4, .5), (2.5, 5, .5), (3, 7, .8)], [(0, 8, .5), (1, 7, 1)], [(0, 4, 1.5)]]),
    (1, 3, 0, "perc", 0, 0, 64, [(i * .5, 42, 38 + 14 * (i % 2)) for i in range(8)]), (1, 3, 0, "perc", 0, 0, 64, [(0, 36, 88), (1, 40, 60), (1.75, 36, 58), (2.5, 36, 76), (3, 40, 64)]), (3, 3, 0, "perc", 0, 0, 64, [(1, 39, 52), (3, 39, 56), (3.5, 46, 48)])]),
 "gotas": dict(bpm=108, beats=4, key=50, scale="mix", prog=[0, 0, 3, 3, 0, 4, 3, 0], layers=[      # agua, casa y curiosidad: marimba, contrabajo y claves
    (0, 3, 12, "arp", 1, 74, 46, [0, 3, 2, 4, 1, 3, 2, 3]), (0, 3, 32, "bass", -1, 90, 64, [(0, 0, .6), (1.5, 2, .4), (2.5, 3, .4), (3.5, 0, .4)]), (0, 0, 108, "mel", 2, 58, 84, [[(1, 4, .5)], [(2.5, 7, .5)], [(0, 5, .5), (3, 4, .5)], []]),
    (1, 3, 45, "stab", 1, 60, 92, [(1, 0, .2), (2.5, 0, .2)]), (1, 3, 108, "mel", 2, 66, 82, [[(0, 4, .5), (.75, 5, .5), (1.5, 7, .5)], [(2, 4, .5), (3, 2, .5)], [(0, 5, .5), (1.5, 4, .5), (2.5, 2, .5)], [(1, 1, .5), (2, 0, .8)]]),
    (2, 3, 71, "mel", 1, 68, 40, [[], [(0, 4, .4), (.5, 5, .4), (1, 7, 1)], [], [(1.5, 5, .4), (2, 4, .4), (2.5, 2, 1)]]), (3, 3, 11, "mel", 2, 62, 74, [[(0, 7, 1), (2, 4, 1)], [(0, 5, 1.5)], [(0, 7, 1), (2, 8, 1)], [(0, 4, 2)]]),
    (0, 3, 0, "perc", 0, 0, 64, [(0, 76, 50), (1.5, 77, 44), (3, 76, 40)]), (1, 3, 0, "perc", 0, 0, 64, [(i * .5, 70, 36 + 14 * (i % 2)) for i in range(8)]), (2, 3, 0, "perc", 0, 0, 64, [(0, 36, 78), (2.5, 36, 64), (1, 37, 52), (3, 37, 56)]), (3, 3, 0, "perc", 0, 0, 64, [(.5, 64, 58), (1, 63, 52), (2.5, 64, 60), (3.5, 63, 54)])]),
 "cuerdas": dict(bpm=116, beats=4, key=52, scale="min", prog=[0, 6, 5, 4, 0, 3, 5, 4], fix={4: "maj"}, layers=[      # guitarra de nailon, contrabajo, cajón y palmas
    (0, 3, 24, "arp", 0, 80, 42, [0, 2, 3, 4, 3, 2, 3, 2]), (0, 3, 32, "bass", -1, 88, 64, [(0, 0, 1.1), (1.5, 2, .4), (2.5, 0, .9)]),
    (1, 3, 25, "stab", 1, 50, 92, [(1, 0, .25), (1.5, 0, .2), (3, 0, .25), (3.5, 0, .2)]), (1, 3, 24, "mel", 1, 76, 82, [[(0, 4, .5), (.5, 5, .5), (1, 4, .5), (1.5, 2, 1)], [(2, 2, .5), (2.5, 4, 1)], [(0, 7, .5), (.5, 5, .5), (1, 4, 1)], [(1.5, 2, .5), (2, 1, .5), (2.5, 0, 1)]]),
    (3, 3, 21, "mel", 1, 52, 46, [[(0, 4, 2)], [(0, 2, 2)], [(0, 4, 1), (1, 7, 2)], [(0, 4, 3)]]),
    (1, 3, 0, "perc", 0, 0, 64, [(i * .5, 70, 34 + 14 * (i % 2)) for i in range(8)]), (1, 3, 0, "perc", 0, 0, 64, [(0, 36, 80), (1.5, 37, 50), (2.5, 36, 66), (3, 37, 58)]), (3, 3, 0, "perc", 0, 0, 64, [(1, 39, 56), (2, 39, 46), (3, 39, 60), (3.5, 39, 50)])]),
}


def score(mood, scenes, dur, wav, energy=None, hits=(), seed=0, tail=1.5, notes=()):
    """notes = [(segundo, nota MIDI, duración, instrumento GM, fuerza)]: sonidos de ejemplo que se tocan solos; la música calla un momento."""
    M = MOODS[mood]; rnd = random.Random(seed); energy = energy or {}; sc = SCALES[M["scale"]]; beat = 60 / M["bpm"]; bar = beat * M["beats"]; end = dur - tail
    deg = lambda root, d: M["key"] + 12 * ((root + d) // 7) + sc[(root + d) % 7]
    ev = []; en_at = lambda t: next((energy.get(n, 1) for n, a, b in scenes if a - .15 <= t < b - .15), energy.get(scenes[-1][0], 1))
    quiet = lambda t: any(h - .42 <= t < h - .02 for h in hits) or any(a - .2 <= t < a + min(d, 1.3) for a, _, d, _, _ in notes)              # respiro justo antes de cada golpe
    def add(ch, note, vel, t, d):
        if t < end and not quiet(t): ev.append((max(0, t + rnd.uniform(-.006, .006)), min(end + .1, t + d), ch, int(note), int(max(1, min(120, vel + rnd.randint(-6, 6))))))
    chans = {}; ch = 0
    for i, L in enumerate(M["layers"]):
        if L[3] == "perc": chans[i] = 9
        else: chans[i] = ch; ch += 1 + (ch == 8)
    nb = int(math.ceil(end / bar))
    for b in range(nb):
        t0 = b * bar; r = M["prog"][b % len(M["prog"])]; ch_ = [deg(r, d) for d in (0, 2, 4, 7, 9)]
        if M.get("fix", {}).get(r) == "maj": ch_[1] += 1; ch_[4] += 1        # dominante mayor
        for i, (lo, hi, prog, kind, octv, vol, pan, data) in enumerate(M["layers"]):
            c = chans[i]; o = 12 * octv
            on = lambda t: lo <= en_at(t) <= hi
            if kind == "arp":
                step = bar / len(data)
                for k, d in enumerate(data):
                    if on(t0 + k * step): add(c, ch_[d] + o, vol + (8 if k == 0 else 0), t0 + k * step, step * .95)
            elif kind == "bass":
                for p, d, L in data:
                    if on(t0 + p * beat): add(c, ch_[d] + o, vol, t0 + p * beat, L * beat)
            elif kind == "stab":
                for p, _, L in data:
                    if on(t0 + p * beat): [add(c, n + o, vol, t0 + p * beat + j * .008, L * beat) for j, n in enumerate(ch_[:3])]
            elif kind == "pad":
                if on(t0): [add(c, n + o, vol, t0, bar * 1.02) for n in ch_[:3]]
            elif kind == "mel":
                for p, d, L in data[b % len(data)]:
                    if on(t0 + p * beat): add(c, deg(r, d) + o + (1 if d % 7 == 2 and M.get("fix", {}).get(r) == "maj" else 0), vol, t0 + p * beat, L * beat * .95)
            elif kind == "perc":
                for p, n, v in data:
                    if on(t0 + p * beat): add(9, n, v, t0 + p * beat, .2)
        if b % 4 == 3 and en_at(t0) >= 2: [add(9, 43 - k, 58 + 9 * k, t0 + bar - beat + k * beat / 3, .2) for k in range(3)]       # remate
    for h in hits: ev += [(h, h + 1.2, 9, 41, 92), (h, h + 1.6, 9, 49, 46)] + [(h, h + 1.0, chans[0], M["key"] + x, 84) for x in (0, 7, 12)]
    ev += [(a, a + d, 15, n, v) for a, n, d, _, v in notes]
    root = M["key"]; third = sc[2]; ev += [(end, dur, chans[0], root + x, 88) for x in (0, 7, 12, 12 + third, 19)] + [(end, dur, 9, 49, 48)]
    mid = mido.MidiFile(ticks_per_beat=1000); tr = mido.MidiTrack(); mid.tracks.append(tr); tr.append(mido.MetaMessage("set_tempo", tempo=1000000, time=0))
    msgs = [(0, mido.Message("control_change", channel=9, control=7, value=88))]
    if notes: msgs += [(0, mido.Message("program_change", channel=15, program=notes[0][3])), (0, mido.Message("control_change", channel=15, control=7, value=127))]
    for i, L in enumerate(M["layers"]):
        if chans[i] != 9: msgs += [(0, mido.Message("program_change", channel=chans[i], program=L[2])), (0, mido.Message("control_change", channel=chans[i], control=10, value=L[6])), (0, mido.Message("control_change", channel=chans[i], control=91, value=52))]
    for a, z, c, n, v in ev: msgs += [(a, mido.Message("note_on", channel=c, note=n, velocity=v)), (max(z, a + .05), mido.Message("note_off", channel=c, note=n, velocity=0))]
    msgs.sort(key=lambda m: m[0]); last = 0
    for t, m in msgs: k = int(round(t * 1000)); tr.append(m.copy(time=k - last)); last = k
    mid.save(wav + ".mid"); subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.6", "-r", "44100", "-F", wav, SF, wav + ".mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _lufs(path, flt="anull"):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", flt + ",ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])


def mix(voice, music, out, dur, extra=None, under=-16.5, extra_vol=.055):
    """under = LU de la música respecto a la voz antes de que la voz la empuje hacia abajo."""
    vf = "highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,equalizer=f=3500:t=q:w=1.2:g=2.5"
    mf = "highpass=f=45,equalizer=f=2300:t=q:w=0.8:g=-5,equalizer=f=500:t=q:w=1:g=-2"
    g = _lufs(voice, vf) + under - _lufs(music, mf); pre = out + ".pre.wav"
    inp = ["-i", voice, "-i", music] + (["-i", extra] if extra else [])
    fc = (f"[0:a]{vf},aformat=channel_layouts=stereo,asplit=2[vo][key];[1:a]{mf},volume={g:.2f}dB,aformat=channel_layouts=stereo[m0];"
          "[m0][key]sidechaincompress=threshold=0.025:ratio=3.5:attack=25:release=420:makeup=1[mu];")
    fc += (f"[2:a]highpass=f=500,lowpass=f=6000,volume={extra_vol},aformat=channel_layouts=stereo[ra];[vo][mu][ra]amix=inputs=3" if extra else "[vo][mu]amix=inputs=2") + f":duration=first:normalize=0,afade=t=out:st={dur-.7:.2f}:d=0.7[a]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inp, "-filter_complex", fc, "-map", "[a]", "-ar", "44100", "-t", f"{dur:.2f}", pre], check=True)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", pre, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    gain = -14 - float(j["input_i"]); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", pre, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.82:attack=3:release=60:level=false", "-ar", "44100", out], check=True); os.remove(pre)
