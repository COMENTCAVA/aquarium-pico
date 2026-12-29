import hashlib
import hmac
import json
import secrets
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).parent
CLE = ICI / "cle.txt"

if not CLE.exists():
    CLE.write_text(secrets.token_hex(32))
    CLE.chmod(0o600)

cible = ICI / "version.json"
version = json.loads(cible.read_text())["version"] + 1 if cible.exists() else 1
fichiers = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((ICI / "jouet").glob("*.py"))}
texte = "\n".join([str(version)] + [f"{n} {h}" for n, h in fichiers.items()])
signature = hmac.new(CLE.read_text().encode(), texte.encode(), hashlib.sha256).hexdigest()
cible.write_text(json.dumps({"version": version, "fichiers": fichiers, "signature": signature}, indent=1))

courrier = ICI / "courrier.json"
contenu = json.loads(courrier.read_text()) if courrier.exists() else {"mots": []}
contenu["version"] = version
courrier.write_text(json.dumps(contenu, indent=1))

if "--local" not in sys.argv:
    subprocess.run(["git", "add", "-A"], cwd=ICI, check=True)
    subprocess.run(["git", "commit", "-m", f"Version {version}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"], cwd=ICI, check=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=ICI, check=True)
print("Version", version)
