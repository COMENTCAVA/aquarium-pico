from binascii import hexlify, unhexlify
from base import charger, sauver
from reseau import mots
import gc
import hashlib
import json
import machine
import os
import socket
import ssl
import time

SITE = "raw.githubusercontent.com"
DEPOT = "/COMENTCAVA/aquarium-pico/main/"
suivi = {"essai": None, "pause": 0, "recherche": None, "valide": False}
boite = charger("boite.json", {"dernier": 0, "neufs": 0})


def telecharger(chemin, sortie):
    gc.collect()
    prise = socket.socket()
    prise.settimeout(8)
    try:
        prise.connect(socket.getaddrinfo(SITE, 443)[0][-1])
        contexte = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        contexte.verify_mode = ssl.CERT_NONE
        flux = contexte.wrap_socket(prise, server_hostname=SITE)
        flux.write("GET {} HTTP/1.0\r\nHost: {}\r\nUser-Agent: aquarium\r\n\r\n".format(chemin, SITE).encode())
        if b" 200 " not in flux.readline():
            raise OSError("introuvable")
        while flux.readline() not in (b"\r\n", b""):
            pass
        empreinte = hashlib.sha256()
        with open(sortie, "wb") as f:
            while True:
                bloc = flux.read(1024)
                if not bloc:
                    break
                empreinte.update(bloc)
                f.write(bloc)
        return hexlify(empreinte.digest()).decode()
    finally:
        prise.close()


def sceller(cle, texte):
    cle = cle.encode()
    interieur = hashlib.sha256(bytes(c ^ 0x36 for c in cle) + texte).digest()
    return hexlify(hashlib.sha256(bytes(c ^ 0x5C for c in cle) + interieur).digest()).decode()


def signer(cle, version, fichiers):
    texte = "\n".join([str(version)] + ["{} {}".format(n, fichiers[n]) for n in sorted(fichiers)])
    return sceller(cle, texte.encode())


def dechiffrer(cle, texte):
    octets = unhexlify(texte)
    sel, corps = octets[:16], octets[16:]
    clair = b""
    for i in range(0, len(corps), 32):
        masque = hashlib.sha256(b"mots" + cle.encode() + sel + bytes([i // 32])).digest()
        clair += bytes(a ^ b for a, b in zip(corps[i:i + 32], masque))
    return clair.decode().rstrip()


def chercher(annoncer=None):
    cle = charger("/cle.json", "")
    if not cle:
        return
    telecharger(DEPOT + "version.json", "/nouveau.json")
    neuf = charger("/nouveau.json", {})
    version, fichiers = neuf["version"], neuf["fichiers"]
    etat = charger("/versions.json", {"actif": "a", "version": 1, "ancien": None, "essais": 0})
    if version <= etat["version"] or version == etat.get("refusee"):
        return
    if signer(cle, version, fichiers) != neuf["signature"]:
        return
    if annoncer:
        annoncer()
    dossier = "/b" if etat["actif"] == "a" else "/a"
    try:
        os.mkdir(dossier)
    except OSError:
        for nom in os.listdir(dossier):
            os.remove(dossier + "/" + nom)
    for nom in fichiers:
        if telecharger(DEPOT + "jouet/" + nom, dossier + "/" + nom) != fichiers[nom]:
            return
    sauver("/versions.json", {"actif": dossier[1:], "version": version,
                              "ancien": [etat["actif"], etat["version"]], "essais": 0})
    machine.reset()


def relever_courrier(t, annoncer):
    cle = charger("/cle.json", "")
    if not cle:
        return
    telecharger(DEPOT + "courrier.json", "/recu.json")
    recu = charger("/recu.json", {"version": 0, "mots": []})
    for mot in recu["mots"]:
        if mot["id"] > boite["dernier"] and sceller(cle, "{} {}".format(mot["id"], mot["texte"]).encode()) == mot["sceau"]:
            mots.insert(0, dechiffrer(cle, mot["texte"]))
            del mots[20:]
            boite["dernier"] = mot["id"]
            boite["neufs"] += 1
            sauver("mots.json", mots)
            sauver("boite.json", boite)
    etat = charger("/versions.json", {"version": 1})
    if recu["version"] > etat["version"] and recu["version"] != etat.get("refusee"):
        if suivi["recherche"] is None or time.ticks_diff(t, suivi["recherche"]) > 1800000:
            suivi["recherche"] = t
            chercher(annoncer)


def surveiller(t, connecte, annoncer):
    if not suivi["valide"] and t > 15000:
        suivi["valide"] = True
        etat = charger("/versions.json", {})
        if etat.get("ancien"):
            etat.update(ancien=None, essais=0)
            sauver("/versions.json", etat)
    if connecte and t > 20000 and (suivi["essai"] is None or time.ticks_diff(t, suivi["essai"]) > suivi["pause"]):
        suivi.update(essai=t, pause=300000)
        try:
            relever_courrier(t, annoncer)
        except (OSError, ValueError, KeyError, MemoryError):
            suivi["pause"] = 900000


def secours():
    import reseau
    for _ in range(15):
        reseau.mettre_a_jour(time.ticks_ms())
        if reseau.wlan.isconnected():
            chercher()
            return
        time.sleep(2)
