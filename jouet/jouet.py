from machine import freq

freq(200_000_000)

from base import *

grand_texte("Pour toi", 0)
gros_coeur(64, 34, 8)
for x, h in ((12, 22), (32, 12), (96, 12), (116, 22)):
    tige(x, 63, h, 4, 0)
afficher()

from compagnon import cadeaux, compagnon, vieillir
from jeux import JEUX, ecran_jeu
import maj
import reseau

DATE = reseau.perso.get("date", [2025, 1, 1])
MESSAGES = reseau.perso.get("messages", ["Coucou toi !"])
ALGUES = ((9, 27, 0), (18, 16, 1.5), (60, 13, 2), (101, 30, 3), (112, 19, 4.2))

CLOCHETTE = image("..#.#..", ".#####.", "###.###", ".#...#.", "###.###", ".#####.", "..#.#..")

etat = reseau.etat
VERSION = charger("/versions.json", {}).get("version", 1)
anciens = [1, 1]
poissons = [[random.randint(15, 110), random.randint(24, 50), 64, 36, v, s, 1, 0]
            for v, s in ((0.5, 6), (0.8, 4), (0.6, 5), (1.0, 3))]
bulles = []
nourriture = []
lecture = {"message": 0, "debut": 0}


def appui(i, bouton):
    v = bouton.value()
    presse = anciens[i] == 1 and v == 0
    anciens[i] = v
    return presse


def transition():
    for r in range(0, 5):
        for x in range(0, 144, 16):
            for y in range(0, 80, 16):
                ecran.ellipse(x, y, r * 3, r * 3, 0, True)
        for x in range(8, 128, 28):
            fleur(x, 32 + (x % 3 - 1) * 16, 2 + r)
        afficher()


def icone_wifi(cx, t):
    if etat["wifi"] == 3:
        signal = etat["signal"]
        barres = 3 if signal > -60 else 2 if signal > -72 else 1
    elif etat["wifi"] in (1, 2):
        barres = (t // 300) % 4
    else:
        return
    ecran.fill_rect(cx - 1, 6, 3, 2, 1)
    for r in (3, 5, 7)[:barres]:
        ecran.ellipse(cx, 7, r, r, 1, False, 3)


def icone_batterie(x, t):
    ecran.rect(x, 0, 15, 9, 1)
    ecran.vline(x + 15, 3, 3, 1)
    niveau = etat["niveau"]
    if etat["usb"]:
        niveau = (t // 400) % 5 / 4
    if niveau is None:
        ecran.blit(MINI_COEUR, x + 5, 3, 0)
    elif niveau > 0.15 or (t // 500) % 2:
        ecran.fill_rect(x + 2, 2, max(1, int(11 * niveau)), 5, 1)


def barre(t):
    h = time.localtime()
    ecran.fill_rect(0, 0, 128, 16, 0)
    guirlande(t)
    if h[0] >= 2025:
        ecran.text("{:02d}:{:02d}".format(h[3], h[4]), 0, 1, 1)
        if battement(t):
            coeur(64, 4)
        else:
            ecran.blit(MINI_COEUR, 62, 2, 0)
    else:
        ecran.text("Coucou", 0, 1, 1)
        coeur(56, 4)
    icone_wifi(101, t)
    icone_batterie(112, t)


def bouger(p):
    cible = min(nourriture, key=lambda n: (n[0] - p[0]) ** 2 + (n[1] - p[1]) ** 2) if nourriture else None
    tx, ty = cible or p[2:4]
    dx, dy = tx - p[0], ty - p[1]
    d = math.sqrt(dx * dx + dy * dy)
    if d < 3:
        if cible:
            nourriture.remove(cible)
            p[7] = 40
        else:
            p[2], p[3] = random.randint(12, 116), random.randint(24, 52)
        return
    vitesse = p[4] * (2 if cible else 1)
    p[0] += dx / d * vitesse
    p[1] += dy / d * vitesse * 0.6
    if abs(dx) > 2:
        p[6] = 1 if dx > 0 else -1


def dessiner_algues(t):
    for x0, h, phase in ALGUES:
        px, py = x0, 63
        for i in range(1, h // 3 + 1):
            y = 63 - i * 3
            x = x0 + int(math.sin(t / 700 + phase + i * 0.4) * i * 0.5)
            ecran.line(px, py, x, y, 1)
            if i % 2:
                ecran.ellipse(x + (3 if i % 4 == 1 else -3), y, 2, 1, 1, True)
            px, py = x, y
        ecran.blit(CLOCHETTE, px - 3, py - 3, 0)


def aquarium(t, duree, a, b):
    if b:
        for _ in range(3):
            nourriture.append([random.randint(10, 118), 17.0])
    if random.random() < 0.04:
        p = random.choice(poissons)
        bulles.append([p[0] + p[6] * p[5] * 2, p[1] - 2, random.choice((1, 2))])
    for n in nourriture:
        n[1] = min(58, n[1] + 0.4)
    for bu in bulles:
        bu[1] -= 0.5 + bu[2] * 0.2
        bu[0] += math.sin(bu[1] / 4) * 0.3
    bulles[:] = [bu for bu in bulles if bu[1] > 18]
    for p in poissons:
        bouger(p)

    dessiner_algues(t)
    ecran.hline(0, 63, 128, 1)
    for x, r in ((38, 5), (78, 7), (87, 4)):
        ecran.ellipse(x, 63, r + 2, r // 2 + 1, 1, True)
    for n in nourriture:
        ecran.fill_rect(int(n[0]), int(n[1]), 2, 2, 1)
    for bu in bulles:
        ecran.ellipse(int(bu[0]), int(bu[1]), bu[2], bu[2], 1)
    for p in poissons:
        poisson(int(p[0]), int(p[1]), p[5], p[6], t)
        if p[7]:
            coeur(int(p[0]), int(p[1]) - p[5] - 5)
            p[7] -= 1
    if duree < 2500:
        texte_centre("B : nourrir", 19)


def ensemble(t, duree, a, b):
    h = time.localtime()
    if h[0] < 2025:
        gros_coeur(64, 27, 6 + battement(t))
        herbe(t)
        for x, haut in ((14, 24), (30, 13), (98, 13), (114, 24)):
            tige(x, 62, haut, 4, t)
        texte_centre("Toi et moi", 51)
        return
    an, mo, jo = DATE
    maintenant = time.time()
    jours = max(0, int(maintenant - time.mktime((an, mo, jo, 0, 0, 0, 0, 0))) // 86400)
    mois = max(0, (h[0] - an) * 12 + h[1] - mo - (1 if h[2] < jo else 0))
    ans = mois // 12
    dernier = time.mktime((an + ans, mo, jo, 0, 0, 0, 0, 0))
    prochain = time.mktime((an + ans + 1, mo, jo, 0, 0, 0, 0, 0))
    progres = min(1, max(0, (maintenant - dernier) / (prochain - dernier)))

    nombre = str(jours)
    grand_texte(nombre, 18 if len(nombre) < 4 else 22, 4 if len(nombre) < 4 else 3)
    pousse = min(1, duree / 1500)
    for x in (8, 119):
        tige(x, 52, int((8 + 18 * progres) * pousse), 5, t)
    duree_ans = "{} an{} ".format(ans, "s" if ans > 1 else "") if ans else ""
    textes = (
        "jours ensemble",
        duree_ans + "{} mois".format(mois % 12),
        "fete dans {} j".format(int(prochain - maintenant) // 86400 + 1),
    )
    texte_centre(textes[(t // 3000) % 3], 54)


def enveloppe(t, y):
    ecran.fill_rect(38, y, 52, 30, 0)
    ecran.rect(38, y, 52, 30, 1)
    ecran.line(38, y, 64, y + 16, 1)
    ecran.line(89, y, 64, y + 16, 1)
    gros_coeur(64, y + 14, 4 + battement(t))


def mots_doux(t, duree, a, b):
    messages = reseau.mots + MESSAGES
    if duree < 60:
        lecture.update(message=0, debut=t)
    if b:
        lecture.update(message=(lecture["message"] + 1) % len(messages), debut=t)
    pluie_petales(t)
    ecoule = time.ticks_diff(t, lecture["debut"])
    if ecoule < 1100:
        enveloppe(t, 24 + int(math.sin(ecoule / 150) * 2))
        return
    lignes = couper(messages[lecture["message"]])
    pages = (len(lignes) + 3) // 4
    page = (ecoule - 1100) // 5000 % pages
    lignes = lignes[page * 4:page * 4 + 4]
    reste = (ecoule - 1100 - (5000 * page if ecoule < 1100 + 5000 * pages else 0)) // 55
    haut = 41 - len(lignes) * 6
    for i, ligne in enumerate(lignes):
        if reste > 0:
            texte_centre(ligne[:reste], haut + i * 12)
        reste -= len(ligne)


def courrier(t):
    texte_centre("Un mot pour toi", 4)
    pluie_petales(t)
    enveloppe(t, 19 + abs(int(math.sin(t / 200) * 3)))
    texte_centre("B : lire", 55)


def telephone(t, duree, a, b):
    portail = reseau.portail
    if portail["actif"]:
        if portail["info"]:
            texte_centre(portail["info"], 4)
        else:
            texte_centre("Sur ton iPhone", 1)
            guirlande(t)
        texte_centre("Wi-Fi", 18)
        texte_centre("Aquarium", 28)
        texte_centre("Code", 42)
        texte_centre(reseau.code, 52)
        if a or b:
            reseau.fermer_portail()
        else:
            reseau.animer_portail(t)
        return True
    pluie_petales(t)
    ecran.fill_rect(8, 18, 27, 44, 0)
    ecran.rect(9, 19, 25, 42, 1)
    ecran.rect(10, 20, 23, 40, 1)
    ecran.hline(18, 23, 7, 1)
    gros_coeur(21, 36, 4 + battement(t))
    etats = {3: "Connecte !", 1: "Connexion..", 2: "Connexion..", -3: "Code faux ?"}
    texte_centre(etats.get(etat["wifi"], "Mon iPhone"), 21, 82)
    if etat["souci"] and t % 4000 < 2000:
        texte_centre(etat["souci"], 34, 82)
    elif t % 6000 < 1500:
        texte_centre("Version " + str(VERSION), 34, 82)
    elif etat["wifi"] and etat["nom"]:
        texte_centre(etat["nom"][:11], 34, 82)
    texte_centre("B : ouvrir", 50, 82)
    if b:
        texte_centre("Un instant", 50, 82)
        afficher()
        reseau.ouvrir_portail()
    return False


ECRANS = (
    (aquarium, True),
    (ensemble, True),
    (compagnon, False),
    (cadeaux, False),
    (mots_doux, True),
    (ecran_jeu(JEUX[0]), False),
    (ecran_jeu(JEUX[1]), False),
    (ecran_jeu(JEUX[2]), False),
    (ecran_jeu(JEUX[3]), False),
    (telephone, True),
)


def annoncer():
    ecran.fill(0)
    grand_texte("Surprise", 0)
    gros_coeur(64, 28, 6)
    texte_centre("Je me fais belle", 48)
    afficher()


VEILLE = 180000
PAGE_MOTS = 4
actuel = 0
if charger("retour.json", False):
    sauver("retour.json", False)
    actuel = len(ECRANS) - 1
debut = a_depuis = tenu_depuis = time.ticks_ms()
occupe = endormi = plus_tard = False
touche = debut
DEPART = debut

while True:
    t = time.ticks_ms()
    a = appui(0, bouton_a)
    b = appui(1, bouton_b)
    if a:
        a_depuis = t
    if a or b or reseau.portail["actif"]:
        touche = t
    if endormi:
        neufs = maj.boite["neufs"]
        reseau.mettre_a_jour(t)
        maj.surveiller(time.ticks_diff(t, DEPART), etat["wifi"] == 3, annoncer)
        vieillir(t)
        if maj.boite["neufs"] > neufs:
            touche = t
        if touche != t:
            time.sleep_ms(60)
            continue
        endormi = plus_tard = False
        a = b = False
        tenu_depuis = t
        ecran.poweron()
    elif time.ticks_diff(t, touche) > VEILLE:
        endormi = True
        ecran.poweroff()
        continue
    if bouton_a.value() or (occupe == 2 and bouton_b.value()):
        tenu_depuis = t
    tenu = time.ticks_diff(t, tenu_depuis) > 1000
    if maj.boite["neufs"] and not occupe and not plus_tard and (a or b):
        plus_tard = a
        if b:
            maj.boite["neufs"] = 0
            sauver("boite.json", maj.boite)
            actuel = PAGE_MOTS
            debut = t
        a = b = False
        tenu_depuis = t
    if (a and not occupe) or (occupe and tenu):
        reseau.fermer_portail()
        transition()
        if not occupe:
            actuel = (actuel + 1) % len(ECRANS)
        t = debut = a_depuis = tenu_depuis = time.ticks_ms()
        a = b = False
    libre = not occupe and time.ticks_diff(t, a_depuis) > 1500
    reseau.mettre_a_jour(t, libre)
    if libre:
        maj.surveiller(time.ticks_diff(t, DEPART), etat["wifi"] == 3, annoncer)
    vieillir(t)
    ecran.fill(0)
    if maj.boite["neufs"] and not occupe and not plus_tard:
        courrier(t)
        afficher()
        time.sleep_ms(10)
        continue
    fonction, avec_barre = ECRANS[actuel]
    occupe = fonction(t, time.ticks_diff(t, debut), a, b)
    if avec_barre and not occupe:
        barre(t)
    afficher()
    time.sleep_ms(max(0, 33 - time.ticks_diff(time.ticks_ms(), t)))
