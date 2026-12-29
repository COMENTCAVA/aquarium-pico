from array import array
from base import *
from reseau import etat

NOMS = {"chat": "Mimi", "chien": "Filou"}
AGES = ("bebe", "petit", "grand")
PALIERS = (0, 15, 45)
TAILLES = ((12, 10, 7, 6), (13, 11, 9, 8), (15, 12, 11, 9))
BESOINS = ("faim", "joie", "bain", "dodo")

ACTIONS = (
    ("Manger", {"faim": 35}),
    ("Jouer", {"joie": 30, "dodo": -8, "bain": -8}),
    ("Calin", {"joie": 20}),
    ("Bain", {"bain": 60}),
    ("Dodo", {"dodo": 50}),
    ("Ami", None),
    ("Sortir", None),
)
ICONES = {
    "faim": image("#.#.#..", "#.#.#..", "#####..", ".###...", "..#....", "..#....", "..#...."),
    "joie": COEUR,
    "bain": image("...#...", "..###..", ".#####.", "#######", "#######", ".#####.", "..###.."),
    "dodo": image("..###..", ".##....", "##.....", "##.....", "###...#", ".#####.", "..###.."),
}

CADEAUX = (
    ("Rien", 0),
    ("Noeud", 30),
    ("Lunettes", 80),
    ("Echarpe", 150),
    ("Chapeau", 250),
    ("Couronne", 400),
    ("Ailes", 600),
)

famille = charger("animal.json", {"actif": ""})
mode = {"soin": False, "choix": 0, "action": "", "debut": 0, "touche": 0, "fete": -9000}
suivi = {"usure": 0, "sauve": 0, "absence": False}


def nouveau():
    return {"faim": 55, "joie": 55, "bain": 55, "dodo": 55, "soins": 0}


def age(animal):
    return sum(animal["soins"] >= p for p in PALIERS) - 1


def garder():
    if etat["heure"]:
        famille["vu"] = time.time()
    sauver("animal.json", famille)


def changer(animal, cle, valeur):
    animal[cle] = min(100, max(5, animal[cle] + valeur))


def vieillir(t):
    if not famille["actif"]:
        return
    animaux = [famille[e] for e in NOMS if e in famille]
    if etat["heure"] and not suivi["absence"]:
        suivi["absence"] = True
        heures = max(0, time.time() - famille.get("vu", time.time())) // 3600
        for animal in animaux:
            for besoin in BESOINS:
                changer(animal, besoin, -min(45, heures * 3))
        garder()
    if time.ticks_diff(t, suivi["usure"]) > 40000:
        suivi["usure"] = t
        for animal in animaux:
            for besoin in BESOINS:
                changer(animal, besoin, -1)
    if time.ticks_diff(t, suivi["sauve"]) > 300000:
        suivi["sauve"] = t
        garder()


def yeux(x, y, ecart, t, humeur):
    for cote in (-1, 1):
        ox = x + cote * ecart
        if humeur == "dodo" or (humeur == "calme" and t % 3400 < 130):
            ecran.ellipse(ox, y, 3, 2, 0, False, 12)
        elif humeur == "content":
            ecran.ellipse(ox, y + 1, 3, 3, 0, False, 3)
        else:
            ecran.ellipse(ox, y, 2, 3, 0, True)
            ecran.fill_rect(ox - 1, y - 2, 2, 2, 1)
        ecran.pixel(ox + cote * 3 - 1, y + 5, 0)
        ecran.pixel(ox + cote * 3 + 1, y + 5, 0)


def oreilles(espece, x, y, rx, ry, t):
    for cote in (-1, 1):
        if espece == "chat":
            bout = 1 if t % 2600 < 160 and cote > 0 else 0
            ox = x + cote * (rx - 5)
            haut = y - ry - 5 + bout
            ecran.poly(0, 0, array("h", [ox - 5, y - 4, ox + cote * 3, haut, ox + 5, y - 4]), 1, True)
            ecran.poly(0, 0, array("h", [ox - 2, y - ry + 3, ox + cote * 2, haut + 4, ox + 2, y - ry + 3]), 0, True)
        else:
            ox = x + cote * rx
            ecran.ellipse(ox, y + 1, 5, ry - 1, 0, True)
            ecran.ellipse(ox, y + 1, 4, ry - 2, 1)
            for yy in range(y - ry + 5, y + ry - 3, 3):
                ecran.hline(ox - 1 + yy % 2, yy, 2, 1)


def parure(niveau, x, y, rx, ry):
    if niveau == 1:
        ecran.ellipse(x + rx - 5, y - ry + 2, 5, 5, 0, True)
        fleur(x + rx - 5, y - ry + 2, 3)
    elif niveau == 2:
        for dx, dy in ((-7, 2), (0, 0), (7, 2)):
            ecran.ellipse(x + dx, y - ry + dy, 5, 4, 0, True)
        for dx, dy in ((-7, 2), (0, 0), (7, 2)):
            ecran.blit(FLEURETTE, x + dx - 2, y - ry + dy - 2, 0)


def ailes(x, y, t):
    bat = int(math.sin(t / 200) * 2)
    for cote in (-1, 1):
        for i, (dx, r) in enumerate(((9, 6), (15, 5), (20, 3))):
            ecran.ellipse(x + cote * dx, y - i * 3 - bat * i // 2, r, r - 1, 0, True)
            ecran.ellipse(x + cote * dx, y - i * 3 - bat * i // 2, r, r - 1, 1)


def habiller(tenue, x, y, rx, ry):
    cou = y + ry + 1
    haut = y - ry
    if tenue == 1:
        ecran.fill_rect(x - 8, cou - 4, 17, 9, 0)
        for cote in (-1, 1):
            ecran.poly(x, cou, array("h", [cote, 0, cote * 7, -3, cote * 7, 3]), 1, True)
        ecran.fill_rect(x - 1, cou - 1, 3, 3, 1)
    elif tenue == 2:
        for cote in (-1, 1):
            ox = x + cote * (rx // 2)
            ecran.ellipse(ox, y, 5, 4, 0, True)
            ecran.line(ox - 2, y - 1, ox, y - 3, 1)
        ecran.hline(x - 3, y - 2, 7, 0)
        ecran.hline(x - rx + 1, y - 2, 2 * rx - 1, 0)
    elif tenue == 3:
        ecran.fill_rect(x - rx + 1, cou - 3, 2 * rx - 1, 7, 0)
        ecran.fill_rect(x - rx + 2, cou - 2, 2 * rx - 3, 5, 1)
        ecran.fill_rect(x + 3, cou + 1, 7, 10, 0)
        ecran.fill_rect(x + 4, cou + 2, 5, 8, 1)
        for dx in range(-rx + 5, rx - 2, 5):
            ecran.vline(x + dx, cou - 2, 5, 0)
        ecran.hline(x + 4, cou + 5, 5, 0)
        ecran.hline(x + 4, cou + 7, 5, 0)
    elif tenue == 4:
        ecran.fill_rect(x - 9, haut - 1, 19, 4, 0)
        ecran.fill_rect(x - 6, haut - 8, 13, 8, 0)
        ecran.fill_rect(x - 8, haut, 17, 2, 1)
        ecran.fill_rect(x - 5, haut - 7, 11, 7, 1)
        ecran.hline(x - 5, haut - 2, 11, 0)
    elif tenue == 5:
        ecran.fill_rect(x - 8, haut - 2, 17, 6, 0)
        ecran.poly(x, haut, array("h", [-7, 2, -7, -6, -3, -2, 0, -8, 3, -2, 7, -6, 7, 2]), 1, True)
        for dx in (-4, 0, 4):
            ecran.pixel(x + dx, haut, 0)


def dessiner(espece, niveau, x, sol, t, humeur="calme", tenue=0):
    rx, ry, cx, cy = TAILLES[niveau]
    souffle = int(math.sin(t / 420) * 1.4)
    y = sol - 2 * cy - ry + 6 + souffle
    remue = math.sin(t / (110 if humeur == "content" else 350))
    if tenue == 6:
        ailes(x, y + ry + 2, t)
    qx = x + cx - 2
    for i in range(3 + niveau * 2 + 4):
        qy = sol - 3 - i
        ecran.fill_rect(qx + i + int(remue * i / 3), qy - (i * i) // 14, 3, 3, 1)
    ecran.ellipse(x, sol - cy, cx, cy, 1, True)
    for cote in (-1, 1):
        ecran.ellipse(x + cote * (cx // 2 + 1), sol - 2, 5, 3, 0, True)
        ecran.ellipse(x + cote * (cx // 2 + 1), sol - 2, 4, 2, 1, True)
    ecran.ellipse(x, y, rx + 2, ry + 2, 0, True)
    if espece == "chat":
        oreilles(espece, x, y, rx, ry, t)
    ecran.ellipse(x, y, rx, ry, 1, True)
    if espece == "chien":
        oreilles(espece, x, y, rx, ry, t)
    else:
        for cote in (-1, 1):
            for k in (0, 3):
                ecran.line(x + cote * (rx - 3), y + 4 + k // 2, x + cote * (rx + 3), y + 3 + k, 0)
                ecran.line(x + cote * (rx + 1), y + 3 + k, x + cote * (rx + 5), y + 2 + k * 2, 1)
        if niveau < 2:
            for dx in (-3, 0, 3):
                ecran.vline(x + dx, y - ry + 1, 3 if dx else 4, 0)
    yeux(x, y, rx // 2, t, humeur)
    if espece == "chien":
        ecran.ellipse(x, y + 4, 2, 1, 0, True)
    else:
        ecran.hline(x - 1, y + 3, 3, 0)
        ecran.pixel(x, y + 4, 0)
    if humeur == "mange" and (t // 160) % 2:
        ecran.ellipse(x, y + 7, 2, 2, 0, True)
    else:
        ecran.ellipse(x - 2, y + 6, 2, 1, 0, False, 12)
        ecran.ellipse(x + 2, y + 6, 2, 1, 0, False, 12)
        if espece == "chien" and humeur == "content":
            ecran.fill_rect(x - 1, y + 7, 3, 3, 0)
            ecran.pixel(x, y + 8, 1)
    if tenue not in (4, 5):
        parure(niveau, x, y, rx, ry)
    habiller(tenue, x, y, rx, ry)
    return y


def humeur_de(animal):
    if animal["dodo"] < 20:
        return "dodo"
    return "content" if min(animal[b] for b in BESOINS) > 60 else "calme"


def bulle(x, y, besoin):
    ecran.ellipse(x, y, 9, 8, 0, True)
    ecran.ellipse(x, y, 9, 8, 1)
    ecran.ellipse(x - 9, y + 9, 1, 1, 1, True)
    ecran.blit(ICONES[besoin], x - 3, y - 3, 0)


def scene(action, x, y, t, ecoule):
    if action == "Manger":
        ecran.fill_rect(x - 11, 55, 23, 8, 0)
        ecran.poly(x, 59, array("h", [-9, 0, 9, 0, 6, 4, -6, 4]), 1, True)
        for i in range(max(0, 4 - ecoule // 600)):
            ecran.fill_rect(x - 6 + i * 3, 57 - i % 2, 2, 2, 1)
    elif action == "Jouer":
        bx = x + int(math.sin(ecoule / 380) * 34)
        by = 58 - abs(int(math.sin(ecoule / 190) * 26))
        ecran.ellipse(bx, by, 5, 5, 0, True)
        ecran.ellipse(bx, by, 4, 4, 1)
        ecran.line(bx - 3, by - 2, bx + 3, by + 2, 1)
    elif action == "Calin":
        for i in range(5):
            h = (ecoule // 28 + i * 11) % 36
            coeur(x + (-26, 24, -18, 30, -31)[i] + int(math.sin(h / 5) * 2), 58 - h)
    elif action == "Bain":
        for i in range(9):
            h = (ecoule // 40 + i * 7) % 40
            r = 2 + i % 3
            bx = x - 28 + i * 7 + int(math.sin(h / 4 + i) * 3)
            ecran.ellipse(bx, 60 - h, r, r, 0, True)
            ecran.ellipse(bx, 60 - h, r, r, 1)
    elif action == "Dodo":
        for i in range(3):
            h = (ecoule // 45 + i * 12) % 36
            ecran.text("z" if i % 2 else "Z", x + 20 + h // 3, 52 - h, 1)


def jauges(animal):
    for i, besoin in enumerate(BESOINS):
        y = 18 + i * 11
        ecran.blit(ICONES[besoin], 86, y, 0)
        ecran.rect(97, y + 1, 29, 5, 1)
        ecran.fill_rect(98, y + 2, 27 * animal[besoin] // 100, 3, 1)


def agir(t):
    nom, effets = ACTIONS[mode["choix"]]
    if nom == "Sortir":
        mode["soin"] = False
        garder()
        return
    if nom == "Ami":
        famille["actif"] = "chien" if famille["actif"] == "chat" else "chat"
        famille.setdefault(famille["actif"], nouveau())
        garder()
        return
    animal = famille[famille["actif"]]
    avant = age(animal)
    utile = any(v > 0 and animal[c] < 85 for c, v in effets.items())
    for cle, valeur in effets.items():
        changer(animal, cle, valeur)
    if utile:
        animal["soins"] += 1
    mode.update(action=nom, debut=t)
    if age(animal) > avant:
        mode["fete"] = t + 2600
    garder()


def ouverts():
    return sum(famille.get("points", 0) >= prix for _, prix in CADEAUX)


def gagner(points):
    avant = ouverts()
    famille["points"] = famille.get("points", 0) + points
    nouveau_cadeau = ouverts() > avant
    if nouveau_cadeau:
        famille["tenue"] = ouverts() - 1
    garder()
    return nouveau_cadeau


def rejouir(points):
    if famille["actif"]:
        changer(famille[famille["actif"]], "joie", min(30, 5 + points))
        garder()


def adoption(t, a, b):
    if not mode["soin"]:
        texte_centre("Adopte ton ami" if t % 5000 < 3000 else "B : choisir", 4)
        dessiner("chat", 0, 34, 61, t)
        dessiner("chien", 0, 92, 61, t + 700)
        if b:
            mode.update(soin=True, choix=0)
        return mode["soin"]
    if a:
        mode["choix"] = 1 - mode["choix"]
    espece = ("chat", "chien")[mode["choix"]]
    grand_texte(NOMS[espece], 0)
    for i, e in enumerate(NOMS):
        dessiner(e, 0, 34 + i * 58, 61, t, "content" if e == espece else "dodo")
    coeur(34 + mode["choix"] * 58, 21 + battement(t))
    if b:
        famille.update({"actif": espece, espece: nouveau()})
        mode.update(choix=0, touche=t, action="")
        garder()
    return True


def compagnon(t, duree, a, b):
    if duree < 60:
        mode.update(soin=False, action="")
    if not famille["actif"]:
        return adoption(t, a, b)
    espece = famille["actif"]
    animal = famille[espece]
    niveau = age(animal)

    if not mode["soin"]:
        herbe(t)
        tige(12, 62, 18, 4, t)
        tige(27, 62, 9, 2, t)
        tige(116, 62, 22, 4, t)
        y = dessiner(espece, niveau, 64, 61, t, humeur_de(animal), famille.get("tenue", 0))
        besoin = min(BESOINS, key=lambda c: animal[c])
        if animal[besoin] < 40:
            bulle(97, y - 3, besoin)
        texte_centre("{}, {}".format(NOMS[espece], AGES[niveau]) if t % 5000 < 3000 else "B : s'occuper", 4)
        if b:
            mode.update(soin=True, choix=0, action="", touche=t)
        return mode["soin"]

    fete = time.ticks_diff(t, mode["fete"])
    if 0 <= fete < 3000:
        texte_centre("Il a grandi !", 4)
        for i in range(6):
            fleur((8, 22, 36, 92, 106, 120)[i], 24 + (i * 17) % 34, 3 + (fete // 250 + i) % 3, t / 500)
        dessiner(espece, niveau, 64, 62, t, "content", famille.get("tenue", 0))
        return True

    if a or b:
        mode["touche"] = t
    ecoule = time.ticks_diff(t, mode["debut"])
    if mode["action"] and ecoule > 2600:
        mode["action"] = ""
    if not mode["action"]:
        if a:
            mode["choix"] = (mode["choix"] + 1) % len(ACTIONS)
        if b:
            agir(t)
        elif time.ticks_diff(t, mode["touche"]) > 40000:
            mode["soin"] = False
    ecoule = time.ticks_diff(t, mode["debut"])
    action = mode["action"]
    texte_centre(ACTIONS[mode["choix"]][0], 1)
    if not action:
        ecran.text("A", 0, 1, 1)
        ecran.text("B", 120, 1, 1)
        ecran.blit(MINI_COEUR, 112, 3, 0)
        ecran.poly(11, 5, array("h", [0, -3, 3, 0, 0, 3]), 1, True)
    for i in range(len(ACTIONS)):
        ecran.fill_rect(40 + i * 8 - (i == mode["choix"]), 12, 1 + 2 * (i == mode["choix"]), 2, 1)
    humeur = {"Manger": "mange", "Dodo": "dodo", "": humeur_de(animal)}.get(action, "content")
    saut = abs(int(math.sin(ecoule / 190) * 5)) if action == "Jouer" else 0
    y = dessiner(espece, niveau, 40, 61 - saut, t, humeur, famille.get("tenue", 0))
    ecran.hline(0, 63, 80, 1)
    if action:
        scene(action, 40, y, t, ecoule)
        ecran.fill_rect(82, 16, 46, 48, 0)
    jauges(animal)
    return True


def paquet(x, y, t):
    saut = abs(int(math.sin(t / 250) * 3))
    y -= saut
    ecran.rect(x - 9, y, 19, 14, 1)
    ecran.fill_rect(x - 11, y - 4, 23, 5, 1)
    ecran.fill_rect(x - 1, y - 3, 3, 17, 0)
    ecran.vline(x, y - 4, 18, 1)
    ecran.ellipse(x - 4, y - 7, 4, 3, 1)
    ecran.ellipse(x + 4, y - 7, 4, 3, 1)


def cadeaux(t, duree, a, b):
    espece = famille["actif"] or "chat"
    niveau = age(famille[espece]) if famille["actif"] else 0
    libres = ouverts()
    if b and libres > 1:
        famille["tenue"] = (famille.get("tenue", 0) + 1) % libres
        garder()
    tenue = famille.get("tenue", 0)
    texte_centre("Mes cadeaux" if t % 5000 < 3000 or libres < 2 else "B : changer", 1)
    guirlande(t)
    dessiner(espece, niveau, 32, 62, t, "content", tenue)
    if tenue:
        texte_centre(CADEAUX[tenue][0], 18, 95)
    if libres < len(CADEAUX):
        paquet(95, 38 if tenue else 33, t)
        points, avant, prix = famille.get("points", 0), CADEAUX[libres - 1][1], CADEAUX[libres][1]
        ecran.rect(66, 57, 58, 6, 1)
        ecran.fill_rect(67, 58, 56 * (points - avant) // (prix - avant), 4, 1)
    else:
        texte_centre("Bravo !", 40, 95)
        coeur(95, 55)
    return False
