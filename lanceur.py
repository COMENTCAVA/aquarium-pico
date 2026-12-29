import json
import machine
import os
import sys
import time


def lire():
    try:
        with open("/versions.json") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"actif": "a", "version": 1, "ancien": None, "essais": 0}


def ecrire(etat):
    with open("/versions.tmp", "w") as f:
        json.dump(etat, f)
    os.rename("/versions.tmp", "/versions.json")


def revenir(etat):
    dossier, version = etat["ancien"]
    ecrire({"actif": dossier, "version": version, "ancien": None, "essais": 0, "refusee": etat["version"]})
    machine.reset()


etat = lire()
if etat["ancien"]:
    etat["essais"] += 1
    if etat["essais"] > 3:
        revenir(etat)
    ecrire(etat)

sys.path.insert(0, "/" + etat["actif"])
try:
    import jouet
except Exception as erreur:
    with open("/erreur.txt", "w") as f:
        sys.print_exception(erreur, f)
    sys.print_exception(erreur)
    if etat["ancien"]:
        revenir(etat)
    try:
        import maj
        maj.secours()
    except Exception as erreur:
        sys.print_exception(erreur)
    time.sleep(5)
    machine.reset()
