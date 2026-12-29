from machine import ADC, Pin, RTC, disable_irq, enable_irq
from base import bus, charger, sauver, simplifier
import machine
import network
import ntptime
import random
import socket
import time

PAGE = """HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n<!DOCTYPE html>
<html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Aquarium</title>
<style>*{box-sizing:border-box}body{margin:0;padding:24px 16px;background:#fff0f5;color:#4b2138;font:17px/1.4 -apple-system,sans-serif}
h1{margin:0 0 16px;color:#c2255c}h2{margin:26px 0 10px;font-size:20px}.info{padding:16px;border-radius:16px;background:#d6336c;color:#fff;font-weight:600}
details,.carte{background:#fff;border-radius:16px;margin-bottom:8px}.carte{padding:16px}
summary{display:flex;gap:10px;align-items:center;min-height:54px;padding:0 16px;list-style:none;cursor:pointer}summary::-webkit-details-marker{display:none}
summary b{flex:1;overflow-wrap:anywhere}small{color:#a33163}form{padding:0 16px 16px}.carte form{padding:0}
i{display:flex;gap:2px;align-items:flex-end}i u{width:4px;border-radius:2px;background:#d6336c}i u:nth-child(1){height:6px}i u:nth-child(2){height:11px}i u:nth-child(3){height:16px}i .n{background:#f3cfdc}
input,textarea,button{width:100%;padding:14px;margin-bottom:10px;border:2px solid #f7c6d9;border-radius:14px;font:inherit}
button{margin:0;border:0;background:#d6336c;color:#fff;font-weight:600}.non{margin-top:8px;background:none;color:#a33163}</style>
<h1>Mon petit aquarium</h1>"""
FIN = """<details name="w"><summary><b>Autre réseau</b></summary><form method="post" action="/wifi">
<input name="nom" placeholder="Nom du Wi-Fi" autocapitalize="off" autocorrect="off" required>
<input name="code" placeholder="Mot de passe" autocapitalize="off" autocorrect="off"><button>Se connecter</button></form></details>
<h2>Envoyer un mot doux</h2><div class="carte"><form method="post" action="/mot"><textarea name="mot" rows="3" maxlength="120" required></textarea><button>Envoyer</button></form></div>
<script>var q=document.getElementById("q");q.oninput=function(){document.querySelectorAll("[data-n]").forEach(function(d){d.hidden=d.dataset.n.toLowerCase().indexOf(q.value.toLowerCase())<0})}</script></html>"""

perso = charger("perso.json", {})
connus = charger("wifi.json", [])
mots = charger("mots.json", [])
code = charger("code.json", "")
if not code:
    code = str(random.randint(10000000, 99999999))
    sauver("code.json", code)

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
point = network.WLAN(network.AP_IF)
usb = Pin("WL_GPIO2", Pin.IN)
etat = {"usb": True, "niveau": None, "wifi": 0, "signal": 0, "heure": False, "nom": "", "souci": ""}
suivi = {"maj": -5000, "essai": None, "pause": 0, "ntp": -60000, "file": []}
portail = {"actif": False, "web": None, "dns": None, "reseaux": [], "info": "", "fin": 0}


def lire_vsys():
    irq = disable_irq()
    Pin(25, Pin.OUT, value=1)
    Pin(29, Pin.IN)
    volts = ADC(29).read_u16() * 9.9 / 65535
    Pin(29, Pin.ALT, pull=Pin.PULL_DOWN, alt=7)
    Pin(25, Pin.OUT, value=0)
    enable_irq(irq)
    return volts


def noter_diagnostic():
    journal = charger("diag.json", [])
    hauts = [n for n in range(4, 23) if Pin(n, Pin.IN, Pin.PULL_DOWN).value()]
    journal.append({"usb": usb.value(), "vsys": round(lire_vsys(), 2), "i2c": bus.scan(), "hauts": hauts})
    sauver("diag.json", journal[-6:])


MOIS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def dernier_dimanche(annee, mois):
    t = time.mktime((annee, mois, 31, 1, 0, 0, 0, 0))
    return t - (time.localtime(t)[6] + 1) % 7 * 86400


def heure_ntp():
    for serveur in ("pool.ntp.org", "time.google.com"):
        try:
            ntptime.host = serveur
            ntptime.timeout = 2
            return ntptime.time()
        except Exception:
            pass
    return None


def heure_web():
    prise = socket.socket()
    prise.settimeout(4)
    try:
        prise.connect(socket.getaddrinfo("www.google.com", 80)[0][-1])
        prise.send(b"HEAD / HTTP/1.0\r\nHost: www.google.com\r\n\r\n")
        for ligne in prise.recv(1024).split(b"\r\n"):
            if ligne.lower().startswith(b"date:"):
                jour, mois, annee, heure = ligne.decode().split()[2:6]
                h, m, s = heure.split(":")
                return time.mktime((int(annee), MOIS.index(mois) + 1, int(jour), int(h), int(m), int(s), 0, 0))
    except (OSError, ValueError):
        pass
    finally:
        prise.close()
    return None


def regler_heure():
    utc = heure_ntp() or heure_web()
    if not utc:
        etat["souci"] = "Pas d'heure"
        return
    annee = time.localtime(utc)[0]
    ete = dernier_dimanche(annee, 3) <= utc < dernier_dimanche(annee, 10)
    h = time.localtime(utc + 3600 * (2 if ete else 1))
    RTC().datetime((h[0], h[1], h[2], h[6], h[3], h[4], h[5], 0))
    etat.update(heure=True, souci="")


def ecouter():
    forces = {}
    try:
        reseaux = wlan.scan()
    except OSError:
        reseaux = []
    for r in reseaux:
        try:
            nom = r[0].decode()
        except UnicodeError:
            continue
        if nom:
            forces[nom] = max(r[3], forces.get(nom, -120))
    return sorted(forces.items(), key=lambda r: -r[1])


def reconnecter(t):
    if not suivi["file"]:
        wlan.disconnect()
        visibles = [n for n, _ in ecouter()]
        choisi = charger("choisi.json", "")
        suivi["file"] = sorted((c for c in connus if c[0] in visibles or c[0] == choisi),
                               key=lambda c: -1 if c[0] == choisi else visibles.index(c[0]))
        if not suivi["file"]:
            suivi["pause"] = min(300000, suivi["pause"] + 60000)
            suivi["essai"] = t
            return
    nom, mdp = suivi["file"].pop(0)
    etat["nom"] = nom
    wlan.disconnect()
    wlan.connect(nom, mdp or None)
    suivi["essai"] = time.ticks_ms()
    suivi["pause"] = 15000 if suivi["file"] else 40000


def mettre_a_jour(t, libre=True):
    if time.ticks_diff(t, suivi["maj"]) < 2000:
        return
    suivi["maj"] = t
    etat["usb"] = usb.value() == 1
    volts = lire_vsys()
    etat["niveau"] = min(1, max(0, (volts - 3.3) / 0.85)) if 2.5 < volts < 4.35 else None
    if portail["actif"]:
        return
    etat["wifi"] = wlan.status()
    if wlan.isconnected():
        etat["signal"] = wlan.status("rssi")
        suivi.update(file=[], pause=0)
        if libre and not etat["heure"] and time.ticks_diff(t, suivi["ntp"]) > 30000:
            suivi["ntp"] = t
            regler_heure()
    elif libre and connus and (suivi["essai"] is None or time.ticks_diff(t, suivi["essai"]) > suivi["pause"]):
        reconnecter(t)


def ouvrir_portail():
    wlan.disconnect()
    portail["reseaux"] = ecouter()
    point.config(essid="Aquarium", password=code)
    point.active(True)
    web = socket.socket()
    web.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    web.bind(("0.0.0.0", 80))
    web.listen(3)
    web.setblocking(False)
    dns = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    dns.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    dns.bind(("0.0.0.0", 53))
    dns.setblocking(False)
    portail.update(actif=True, web=web, dns=dns, info="", fin=0)


def fermer_portail():
    if portail["actif"]:
        portail["web"].close()
        portail["dns"].close()
        point.active(False)
        portail["actif"] = False
        suivi.update(essai=None, file=[])


def decoder(texte):
    morceaux = texte.replace("+", " ").encode().split(b"%")
    octets = morceaux[0]
    for m in morceaux[1:]:
        octets += bytes([int(m[:2], 16)]) + m[2:]
    return octets.decode()


def proteger(texte):
    return texte.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def recevoir(chemin, corps):
    champs = {}
    for paire in corps.split("&"):
        cle, _, valeur = paire.partition("=")
        champs[cle] = decoder(valeur)
    nom = champs.get("nom", "")
    if chemin == "/wifi" and nom:
        ancien = [c for c in connus if c[0] == nom]
        mdp = champs["code"].strip() if "code" in champs else ancien[0][1] if ancien else ""
        connus[:] = [[nom, mdp]] + [c for c in connus if c[0] != nom]
        sauver("wifi.json", connus)
        sauver("choisi.json", nom)
        portail.update(info="C'est note !", fin=time.ticks_ms())
        return "C'est enregistré ! Regarde l'écran du jouet : il se connecte."
    if chemin == "/oublier" and nom:
        connus[:] = [c for c in connus if c[0] != nom]
        sauver("wifi.json", connus)
        return "Ce Wi-Fi est oublié."
    if chemin == "/mot" and champs.get("mot"):
        mots.insert(0, simplifier(champs["mot"])[:120])
        del mots[20:]
        sauver("mots.json", mots)
        portail["info"] = "Mot doux recu !"
        return "Ton mot doux est bien arrivé."
    return ""


def bloc_reseau(nom, force):
    n = proteger(nom)
    enregistre = any(c[0] == nom for c in connus)
    barres = "".join("<u></u>" if force > limite else '<u class="n"></u>' for limite in (-120, -75, -62))
    texte = '<details name="w" data-n="' + n + '"><summary><b>' + n + "</b>"
    if enregistre:
        texte += "<small>Enregistré</small>"
    texte += ("<i>" + barres + "</i>" if force else "") + '</summary><form method="post" action="/wifi"><input type="hidden" name="nom" value="' + n + '">'
    if not enregistre:
        texte += '<input name="code" placeholder="Mot de passe" autocapitalize="off" autocorrect="off">'
    texte += "<button>Se connecter</button></form>"
    if enregistre:
        texte += '<form method="post" action="/oublier"><input type="hidden" name="nom" value="' + n + '"><button class="non">Oublier ce Wi-Fi</button></form>'
    return texte + "</details>"


def envoyer_page(client, info):
    client.sendall(PAGE.encode())
    if info:
        client.sendall(('<p class="info">' + info + "</p>").encode())
    proches = portail["reseaux"]
    client.sendall('<h2>Choisis ton Wi-Fi</h2><input id="q" placeholder="Rechercher">'.encode())
    for nom, force in proches:
        client.sendall(bloc_reseau(nom, force).encode())
    visibles = [n for n, _ in proches]
    for nom, _ in connus:
        if nom not in visibles:
            client.sendall(bloc_reseau(nom, 0).encode())
    client.sendall(FIN.encode())


def servir(client):
    client.settimeout(1)
    requete = b""
    while b"\r\n\r\n" not in requete and len(requete) < 4096:
        bloc = client.recv(512)
        if not bloc:
            return
        requete += bloc
    entete, _, corps = requete.partition(b"\r\n\r\n")
    taille = 0
    for ligne in entete.split(b"\r\n"):
        if ligne.lower().startswith(b"content-length:"):
            taille = min(2048, int(ligne.split(b":")[1]))
    while len(corps) < taille:
        bloc = client.recv(512)
        if not bloc:
            return
        corps += bloc
    methode, chemin = entete.split(b" ")[:2]
    info = recevoir(chemin.decode(), corps.decode()) if methode == b"POST" else ""
    envoyer_page(client, info)


def animer_portail(t):
    if portail["fin"] and time.ticks_diff(t, portail["fin"]) > 2500:
        sauver("retour.json", True)
        machine.reset()
    try:
        question, adresse = portail["dns"].recvfrom(256)
        fin = question.index(b"\x00", 12) + 5
        reponse = question[:2] + b"\x81\x80\x00\x01\x00\x01\x00\x00\x00\x00" + question[12:fin]
        reponse += b"\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04" + bytes((192, 168, 4, 1))
        portail["dns"].sendto(reponse, adresse)
    except (OSError, ValueError):
        pass
    try:
        client = portail["web"].accept()[0]
    except OSError:
        return
    try:
        servir(client)
    except (OSError, ValueError):
        pass
    client.close()
