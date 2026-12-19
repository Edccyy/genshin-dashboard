"""Convertit la clé JSON du compte de service Google en secrets Streamlit.

Utilisation (dans le dossier du dashboard) :
    python outils/creer_secrets.py "chemin\\vers\\ma-cle.json"

Résultat :
  - écrit .streamlit/secrets.toml (secrets locaux, jamais envoyés sur GitHub) ;
  - affiche le texte à coller dans Streamlit Cloud > Settings > Secrets.
La clé reste sur ton ordinateur : ce script n'envoie rien sur Internet.
"""
import json
import re
import sys
from pathlib import Path

FIELDS = ["type", "project_id", "private_key_id", "private_key", "client_email",
          "client_id", "auth_uri", "token_uri", "auth_provider_x509_cert_url",
          "client_x509_cert_url", "universe_domain"]


def toml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)  # une chaîne JSON est une chaîne TOML valide


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit('Usage : python outils/creer_secrets.py "chemin\\vers\\la-cle.json"')
    key = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    if key.get("type") != "service_account":
        sys.exit("Ce fichier n'est pas une clé de compte de service Google.")

    secrets_path = Path(__file__).resolve().parent.parent / ".streamlit" / "secrets.toml"
    sheet_id = ""
    if secrets_path.exists():
        m = re.search(r'^sheet_id\s*=\s*"([^"]+)"', secrets_path.read_text(encoding="utf-8"), re.M)
        sheet_id = m.group(1) if m else ""
    if not sheet_id:
        sheet_id = input("Identifiant du Google Sheet (entre /d/ et /edit) : ").strip()

    lines = [f"sheet_id = {toml_str(sheet_id)}", "", "[gcp_service_account]"]
    lines += [f"{k} = {toml_str(str(key[k]))}" for k in FIELDS if k in key]
    content = "\n".join(lines) + "\n"

    secrets_path.parent.mkdir(exist_ok=True)
    secrets_path.write_text(content, encoding="utf-8")
    print(f"OK : {secrets_path} mis à jour.\n")
    print("=" * 70)
    print("Copie TOUT le texte ci-dessous dans Streamlit Cloud > Settings > Secrets :")
    print("=" * 70)
    print(content)
    print("=" * 70)
    print(f"Pense à partager le Sheet (Lecteur) avec : {key.get('client_email')}")


if __name__ == "__main__":
    main()
