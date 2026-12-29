from machine import Pin, I2C
from array import array
import framebuf
import json
import math
import os
import random
import ssd1306
import time


class Ecran(ssd1306.SSD1306_I2C):
    panne = False

    def write_cmd(self, cmd):
        try:
            super().write_cmd(cmd)
        except OSError:
            self.panne = True

    def write_data(self, buf):
        try:
            super().write_data(buf)
        except OSError:
            self.panne = True


def image(*lignes):
    largeur = len(lignes[0])
    dessin = framebuf.FrameBuffer(bytearray((largeur + 7) // 8 * len(lignes)), largeur, len(lignes), framebuf.MONO_HLSB)
    for y, ligne in enumerate(lignes):
        for x, p in enumerate(ligne):
            dessin.pixel(x, y, p == "#")
    return dessin


bus = I2C(0, sda=Pin(0), scl=Pin(1), freq=400000)
ecran = Ecran(128, 64, bus)
bouton_a = Pin(2, Pin.IN, Pin.PULL_UP)
bouton_b = Pin(3, Pin.IN, Pin.PULL_UP)

COEUR = image(".##.##.", "#######", "#######", "#######", ".#####.", "..###..", "...#...")
MINI_COEUR = image("##.##", "#####", ".###.", "..#..")
MINI_FLEUR = image(".#.#.", "##.##", ".#.#.")
FLEURETTE = image("..#..", ".###.", "##.##", ".###.", "..#..")
FEUILLE = image(".##", "##.")
ACCENTS = {"é": "e", "è": "e", "ê": "e", "ë": "e", "à": "a", "â": "a", "ç": "c", "ù": "u", "û": "u",
           "ô": "o", "ö": "o", "î": "i", "ï": "i", "É": "E", "È": "E", "À": "A", "Ç": "C", "œ": "oe", "’": "'"}

grands = {}
petales = [[random.randint(0, 127), random.randint(16, 63), random.random() * 6] for _ in range(7)]


def charger(nom, defaut):
    try:
        with open(nom) as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def sauver(nom, valeur):
    with open("temp.json", "w") as f:
        json.dump(valeur, f)
    os.rename("temp.json", nom)


def afficher():
    if ecran.panne:
        ecran.panne = False
        ecran.init_display()
    ecran.show()


def simplifier(texte):
    texte = "".join(ACCENTS.get(c, c) for c in texte)
    return "".join(c if 32 <= ord(c) < 127 else " " for c in texte)


def couper(texte, largeur=15):
    lignes, ligne = [], ""
    for mot in texte.split():
        mot = mot[:largeur]
        if ligne and len(ligne) + len(mot) + 1 > largeur:
            lignes.append(ligne)
            ligne = mot
        else:
            ligne = (ligne + " " + mot).strip()
    return lignes + [ligne]


def texte_centre(texte, y, x=64):
    gauche = x - len(texte) * 4
    ecran.fill_rect(gauche - 2, y - 1, len(texte) * 8 + 3, 9, 0)
    ecran.text(texte, gauche, y, 1)


def doubler(source, l, h):
    dessin = framebuf.FrameBuffer(bytearray((l * 2 + 7) // 8 * h * 2), l * 2, h * 2, framebuf.MONO_HLSB)
    for y in range(h):
        for x in range(l):
            c = source.pixel(x, y)
            haut = source.pixel(x, y - 1) if y else 0
            bas = source.pixel(x, y + 1) if y < h - 1 else 0
            gauche = source.pixel(x - 1, y) if x else 0
            droite = source.pixel(x + 1, y) if x < l - 1 else 0
            coins = haut != bas and gauche != droite
            dessin.pixel(x * 2, y * 2, gauche if coins and gauche == haut else c)
            dessin.pixel(x * 2 + 1, y * 2, droite if coins and droite == haut else c)
            dessin.pixel(x * 2, y * 2 + 1, gauche if coins and gauche == bas else c)
            dessin.pixel(x * 2 + 1, y * 2 + 1, droite if coins and droite == bas else c)
    return dessin


def tripler(source, l, h):
    dessin = framebuf.FrameBuffer(bytearray((l * 3 + 7) // 8 * h * 3), l * 3, h * 3, framebuf.MONO_HLSB)
    for y in range(h):
        for x in range(l):
            c = source.pixel(x, y)
            dessin.fill_rect(x * 3, y * 3, 3, 3, c)
            haut = source.pixel(x, y - 1) if y else 0
            bas = source.pixel(x, y + 1) if y < h - 1 else 0
            gauche = source.pixel(x - 1, y) if x else 0
            droite = source.pixel(x + 1, y) if x < l - 1 else 0
            if haut != bas and gauche != droite:
                dx = 0 if gauche != c else 2
                dy = 0 if haut != c else 2
                dessin.pixel(x * 3 + dx, y * 3 + dy, 1 - c)
    return dessin


def grand_texte(texte, y, taille=2, x=64):
    cle = (texte, taille)
    if cle not in grands:
        if len(grands) > 6:
            grands.clear()
        l, h = len(texte) * 8, 8
        dessin = framebuf.FrameBuffer(bytearray(l), l, 8, framebuf.MONO_HLSB)
        dessin.text(texte, 0, 0, 1)
        if taille == 3:
            dessin = tripler(dessin, l, h)
        while taille != 3 and l < len(texte) * 8 * taille:
            dessin = doubler(dessin, l, h)
            l, h = l * 2, h * 2
        grands[cle] = dessin
    ecran.blit(grands[cle], x - len(texte) * 4 * taille, y, 0)


def battement(t):
    return t % 900 < 120 or 240 < t % 900 < 360


def coeur(x, y):
    ecran.blit(COEUR, x - 3, y - 3, 0)


def gros_coeur(x, y, r):
    ecran.ellipse(x - r, y, r, r, 1, True)
    ecran.ellipse(x + r, y, r, r, 1, True)
    ecran.poly(x, y, array("h", [-2 * r + 1, r // 2, 2 * r - 1, r // 2, 0, r * 5 // 2]), 1, True)
    ecran.ellipse(x - r - 1, y - 1, r // 2, r // 2, 0, False, 2)


def fleur(x, y, r, angle=0.0):
    p = max(1, int(r * 0.62))
    for k in range(5):
        a = angle + k * 1.2566
        ecran.ellipse(int(x + math.sin(a) * r + 0.5), int(y - math.cos(a) * r + 0.5), p, p, 1, True)
    ecran.ellipse(x, y, r // 2, r // 2, 0, True)
    ecran.pixel(x, y, 1)


def tige(x, sol, h, r, t):
    penche = int(math.sin(t / 900 + x) * 2)
    ecran.line(x, sol, x + penche, sol - h, 1)
    if h > 10:
        ecran.ellipse(x - 4, sol - h // 3, 3, 1, 1, True)
        ecran.ellipse(x + 4, sol - h // 2, 3, 1, 1, True)
    if r > 2:
        fleur(x + penche, sol - h, r, math.sin(t / 900 + x) * 0.3)
    else:
        ecran.blit(FLEURETTE, x + penche - 2, sol - h - 3, 0)


def herbe(t):
    ecran.hline(0, 63, 128, 1)
    for x in range(2, 128, 7):
        ecran.line(x, 63, x + int(math.sin(t / 800 + x) * 1.5), 60 - x % 3, 1)


def tresser():
    dessin = framebuf.FrameBuffer(bytearray(128), 128, 8, framebuf.MONO_HLSB)
    for x in range(128):
        dessin.pixel(x, 5 + int(math.sin(x / 9) * 1.6), 1)
    for x in range(6, 128, 23):
        y = 5 + int(math.sin(x / 9) * 1.6)
        dessin.fill_rect(x - 2, y - 2, 5, 5, 0)
        dessin.blit(FLEURETTE, x - 2, y - 2, 0)
        dessin.blit(FEUILLE, x + 9, 3, 0)
    return dessin


GUIRLANDE = tresser()


def guirlande(t):
    ecran.blit(GUIRLANDE, 0, 8, 0)


def pluie_petales(t):
    for p in petales:
        p[1] += 0.35
        if p[1] > 63:
            p[0], p[1] = random.randint(0, 127), 16
        x, y = int(p[0] + math.sin(t / 600 + p[2]) * 5), int(p[1])
        if (t // 300 + int(p[2])) % 2:
            ecran.hline(x, y, 3, 1)
            ecran.hline(x + 1, y + 1, 2, 1)
        else:
            ecran.vline(x, y, 3, 1)
            ecran.vline(x + 1, y + 1, 2, 1)


def poisson(x, y, s, sens, t, plein=False):
    queue = int(math.sin(t / 120 + s) * 2)
    bx = x - sens * s * 2
    ecran.poly(bx, y, array("h", [0, 0, -sens * s, -s + queue, -sens * s, s + queue]), 1, True)
    ecran.ellipse(x, y, s * 2, s, 1 if plein else 0, True)
    ecran.ellipse(x, y, s * 2, s, 1)
    ecran.vline(x - sens * s // 2, y - s // 2, s, 0 if plein else 1)
    ecran.fill_rect(x + sens * s - (1 if sens < 0 else 0), y - s // 3 - 1, 2, 2, 0 if plein else 1)
