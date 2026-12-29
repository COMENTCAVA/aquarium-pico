from base import *

records = charger("records.json", {})
plancton = [[random.randint(0, 127), random.randint(18, 60)] for _ in range(8)]


PAPILLON = (
    image(
        ".....#...#.....", "......#.#......", ".####..#..####.", "######.#.######", "##..##.#.##..##",
        "##..##.#.##..##", ".#####.#.#####.", "...###.#.###...", "..####.#.####..", "..#.##.#.##.#..",
        "..####.#.####..", "...##.....##...",
    ),
    image(
        ".....#...#.....", "......#.#......", "...##..#..##...", "...###.#.###...", "...#.#.#.#.#...",
        "...#.#.#.#.#...", "...###.#.###...", "....##.#.##....", "....##.#.##....", "....##.#.##....",
        "....##.#.##....", ".....#...#.....",
    ),
)


def perdre(jeu, t):
    if jeu["etat"] != "jeu":
        return
    jeu.update(etat="fini", fin=t, nouveau=jeu["score"] > records.get(jeu["nom"], 0))
    if jeu["nouveau"]:
        records[jeu["nom"]] = jeu["score"]
        sauver("records.json", records)


def entete(score, t):
    coeur(5, 5)
    ecran.text(str(score), 13, 2, 1)
    guirlande(t)


def plouf_demarrer(p, t):
    p.update(y=38.0, vy=0.0, obstacles=[], coeurs=[], eclats=[])


def ajouter_obstacle(p):
    trou = max(19, 25 - p["score"] // 5)
    centre = random.randint(19 + trou // 2, 60 - trou // 2)
    p["obstacles"].append([128, centre, trou, False])
    if random.random() < 0.5:
        p["coeurs"].append([162, random.randint(24, 54)])


def dessiner_obstacle(x, haut, bas, t):
    for px in (x + 3, x + 6):
        ecran.vline(px, 16, haut - 16, 1)
        ecran.vline(px, bas, 64 - bas, 1)
    for y in range(20, haut - 5, 6):
        ecran.ellipse(x + 1, y, 2, 1, 1, True)
        ecran.ellipse(x + 9, y + 3, 2, 1, 1, True)
    for y in range(bas + 8, 63, 6):
        ecran.ellipse(x + 1, y, 2, 1, 1, True)
        ecran.ellipse(x + 9, y + 3, 2, 1, 1, True)
    if haut > 22:
        fleur(x + 5, haut - 4, 3, 3.14)
    if bas < 58:
        fleur(x + 5, bas + 4, 3)


def plouf_jouer(t, a, b, p):
    vitesse = min(2.4, 1.2 + p["score"] * 0.03)
    if a or b:
        p["vy"] = -1.9
    p["vy"] = min(2.4, p["vy"] + 0.17)
    p["y"] += p["vy"]
    y = int(p["y"])
    if not p["obstacles"] or p["obstacles"][-1][0] < 62:
        ajouter_obstacle(p)
    for o in p["obstacles"]:
        o[0] -= vitesse
        if not o[3] and o[0] + 10 < 20:
            o[3] = True
            p["score"] += 1
        if 31 > o[0] and 20 < o[0] + 10 and (y - 3 < o[1] - o[2] // 2 or y + 3 > o[1] + o[2] // 2):
            perdre(p, t)
    p["obstacles"] = [o for o in p["obstacles"] if o[0] > -14]
    for c in p["coeurs"]:
        c[0] -= vitesse
        if abs(c[0] - 26) < 8 and abs(c[1] - y) < 8:
            c[0] = -99
            p["score"] += 3
            p["eclats"].append([30, y, 20])
    p["coeurs"] = [c for c in p["coeurs"] if c[0] > -8]
    if y < 18 or y > 60:
        perdre(p, t)

    for pl in plancton:
        pl[0] -= vitesse / 3
        if pl[0] < 0:
            pl[0], pl[1] = 127, random.randint(18, 60)
        ecran.pixel(int(pl[0]), pl[1], 1)
    for o in p["obstacles"]:
        dessiner_obstacle(int(o[0]), o[1] - o[2] // 2, o[1] + o[2] // 2, t)
    for c in p["coeurs"]:
        coeur(int(c[0]), c[1])
    for e in p["eclats"]:
        ecran.text("+3", e[0], max(17, e[1] - (20 - e[2])), 1)
        e[2] -= 1
    p["eclats"] = [e for e in p["eclats"] if e[2] > 0]
    poisson(26, y, 3, 1, t)
    ecran.fill_rect(0, 0, 128, 16, 0)
    entete(p["score"], t)


def timing_demarrer(p, t):
    p.update(x=6.0, sens=1, vitesse=1.6, largeur=26, vies=3, texte="", texte_t=t)
    nouvelle_zone(p)


def nouvelle_zone(p):
    p["centre"] = random.randint(8 + p["largeur"] // 2, 120 - p["largeur"] // 2)


def papillon(x, y, t):
    ecran.blit(PAPILLON[(t // 120) % 2], x - 7, y - 6, 0)


def timing_jouer(t, a, b, p):
    p["x"] += p["sens"] * p["vitesse"]
    if not 5 <= p["x"] <= 122:
        p["sens"] = -p["sens"]
        p["x"] = min(122, max(5, p["x"]))
    if a or b:
        ecart = abs(p["x"] - p["centre"])
        if ecart <= p["largeur"] / 2:
            parfait = ecart <= 2
            p["score"] += 2 if parfait else 1
            p["texte"] = "Parfait ! +2" if parfait else "Bien !"
            p["largeur"] = max(8, p["largeur"] - 2)
            p["vitesse"] = min(4.6, p["vitesse"] + 0.18)
            nouvelle_zone(p)
        else:
            p["vies"] -= 1
            p["texte"] = "Rate !"
            if p["vies"] == 0:
                perdre(p, t)
        p["texte_t"] = t

    entete(p["score"], t)
    for i in range(p["vies"]):
        ecran.blit(FLEURETTE, 122 - i * 8, 2, 0)
    largeur, centre, x = p["largeur"], p["centre"], int(p["x"])
    herbe(t)
    ecran.fill_rect(centre - largeur // 2, 57, largeur + 1, 3, 1)
    tige(centre, 58, 10, 4, 0)
    ecran.line(x, 38, x, 56, (t // 80) % 2)
    papillon(x, 30, t)
    if p["texte"] and time.ticks_diff(t, p["texte_t"]) < 700:
        texte_centre(p["texte"], 18)


def memo_demarrer(p, t):
    p.update(suite=[random.randint(0, 1)], phase="montre", pos=0, debut=t, choix=-1, choix_t=t)


def memo_jouer(t, a, b, p):
    ecoule = time.ticks_diff(t, p["debut"])
    allume = -1
    if p["phase"] == "montre":
        i = ecoule // 700
        if i >= len(p["suite"]):
            p["phase"], p["pos"] = "joue", 0
        elif ecoule % 700 < 450:
            allume = p["suite"][i]
        texte = "Regarde..."
    elif p["phase"] == "joue":
        choix = 0 if a else 1 if b else -1
        if choix >= 0:
            p["choix"], p["choix_t"] = choix, t
            if choix != p["suite"][p["pos"]]:
                perdre(p, t)
            else:
                p["pos"] += 1
                if p["pos"] == len(p["suite"]):
                    p["score"] = len(p["suite"])
                    p["phase"], p["debut"] = "bravo", t
        texte = "A toi ! {}/{}".format(p["pos"], len(p["suite"]))
    else:
        texte = "Bravo !"
        if ecoule > 900:
            p["suite"].append(random.randint(0, 1))
            p["phase"], p["debut"] = "montre", t
    if p["phase"] != "montre" and time.ticks_diff(t, p["choix_t"]) < 250:
        allume = p["choix"]

    texte_centre(texte, 1)
    guirlande(t)
    herbe(t)
    for i, x in enumerate((34, 94)):
        if i == allume:
            tige(x, 62, 25, 9, 0)
            for k in range(8):
                r = 19 + (t // 90) % 2
                ecran.pixel(x + int(math.cos(k * 0.785) * r), 37 + int(math.sin(k * 0.785) * r), 1)
        else:
            tige(x, 62, 20, 4, t)
        ecran.text("AB"[i], x + 12, 52, 1)


def jouer(jeu, t, a, b):
    if jeu["etat"] == "jeu":
        jeu["jouer"](t, a, b, jeu)
        return True
    herbe(t)
    for x, h, r in ((8, 26, 4), (20, 12, 2), (108, 12, 2), (120, 30, 4)):
        tige(x, 62, h, r, t)
    record = "Record {}".format(records.get(jeu["nom"], 0))
    if jeu["etat"] == "titre":
        grand_texte(jeu["titre"], 0)
        texte_centre(jeu["aide"], 20)
        texte_centre(record, 33)
        pret = True
        invitation = "B : jouer"
    else:
        grand_texte("Oh non !", 0)
        texte_centre("Score {}".format(jeu["score"]), 20)
        texte_centre("Bravo !" if jeu["nouveau"] and (t // 300) % 2 else record, 33)
        pret = time.ticks_diff(t, jeu["fin"]) > 1000
        invitation = "B : rejouer"
    if pret and t % 1000 < 700:
        texte_centre(invitation, 46)
    if pret and b:
        jeu.update(etat="jeu", score=0)
        jeu["demarrer"](jeu, t)
        return True
    return False


JEUX = (
    {"nom": "plouf", "titre": "Plouf", "aide": "B : nager", "etat": "titre", "demarrer": plouf_demarrer, "jouer": plouf_jouer},
    {"nom": "timing", "titre": "Papillon", "aide": "Vise la fleur", "etat": "titre", "demarrer": timing_demarrer, "jouer": timing_jouer},
    {"nom": "memo", "titre": "Memo", "aide": "Retiens tout", "etat": "titre", "demarrer": memo_demarrer, "jouer": memo_jouer},
)


def ecran_jeu(jeu):
    def page(t, duree, a, b):
        if duree < 60:
            jeu["etat"] = "titre"
        return jouer(jeu, t, a, b)
    return page
