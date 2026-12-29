import hashlib
import hmac
import json
import secrets
import subprocess
import sys
import unicodedata
from pathlib import Path

ICI = Path(__file__).parent
cle = (ICI / "cle.txt").read_text().encode()
cible = ICI / "courrier.json"

mot = " ".join(sys.argv[1].replace("œ", "oe").replace("’", "'").split())
mot = unicodedata.normalize("NFD", mot).encode("ascii", "ignore").decode()
if not 0 < len(mot) <= 120:
    sys.exit(f"Le message doit faire entre 1 et 120 lettres (ici {len(mot)}).")

sel = secrets.token_bytes(16)
clair = mot.ljust(128).encode()
masque = b"".join(hashlib.sha256(b"mots" + cle + sel + bytes([i])).digest() for i in range(4))
texte = (sel + bytes(a ^ b for a, b in zip(clair, masque))).hex()

courrier = json.loads(cible.read_text())
numero = max([m["id"] for m in courrier["mots"]], default=0) + 1
sceau = hmac.new(cle, f"{numero} {texte}".encode(), hashlib.sha256).hexdigest()
courrier["mots"] = (courrier["mots"] + [{"id": numero, "texte": texte, "sceau": sceau}])[-10:]
cible.write_text(json.dumps(courrier, indent=1))

if "--local" not in sys.argv:
    subprocess.run(["git", "add", "courrier.json"], cwd=ICI, check=True)
    subprocess.run(["git", "commit", "-m", "Courrier"], cwd=ICI, check=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=ICI, check=True)
print("Envoye :", mot)
