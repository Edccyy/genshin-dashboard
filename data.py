"""Chargement et nettoyage des données (Google Sheet ou fichier Excel local)."""
from __future__ import annotations

import io
import os
import unicodedata

import pandas as pd
import requests

# À changer quand la structure des données change : vide le cache de l'app.
DATA_VERSION = "5"

SPECIALITES = ["Lunar", "Stellar", "Hexe"]

# Si GENSHIN_XLSX est défini, on lit ce fichier local au lieu du Google Sheet.
LOCAL_FILE = os.getenv("GENSHIN_XLSX")

# Aucun identifiant ni mot de passe dans le code : tout vient des « secrets »
#   - en ligne : Streamlit Cloud > app > Settings > Secrets
#   - en local : fichier .streamlit/secrets.toml (jamais envoyé sur GitHub)
# Voir secrets.example.toml pour le format.
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _secrets() -> dict:
    try:
        import streamlit as st
        return dict(st.secrets)
    except Exception:  # pas de fichier de secrets
        return {}


def _sheet_id(secrets: dict) -> str:
    sheet_id = secrets.get("sheet_id") or os.getenv("GENSHIN_SHEET_ID")
    if not sheet_id:
        raise RuntimeError("Identifiant du Google Sheet manquant : ajoute sheet_id dans les secrets.")
    return sheet_id


def _download_private(sheet_id: str, account: dict) -> bytes:
    """Sheet privé : lecture via le compte de service Google (lecture seule)."""
    from google.oauth2.service_account import Credentials
    from google.auth.transport.requests import AuthorizedSession

    creds = Credentials.from_service_account_info(
        dict(account), scopes=["https://www.googleapis.com/auth/drive.readonly"])
    resp = AuthorizedSession(creds).get(
        f"https://www.googleapis.com/drive/v3/files/{sheet_id}/export",
        params={"mimeType": XLSX_MIME}, timeout=30)
    if resp.status_code in (403, 404):
        raise PermissionError(
            "Le compte de service n'a pas accès au Sheet : partage le Sheet (lecteur) avec "
            f"l'adresse {account.get('client_email', '?')}.")
    resp.raise_for_status()
    return resp.content


def _download_public(sheet_id: str) -> bytes:
    """Sheet partagé « Tous les utilisateurs disposant du lien »."""
    resp = requests.get(f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx",
                        timeout=30)
    resp.raise_for_status()
    if "text/html" in resp.headers.get("Content-Type", ""):
        raise PermissionError(
            "Le Google Sheet n'est pas lisible : ajoute le compte de service dans les secrets "
            "(Sheet privé) ou partage le Sheet par lien.")
    return resp.content


def _norm(text: str) -> str:
    """'Niv.Déchaînement' -> 'nivdechainement' (pour tolérer les variations de noms)."""
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return "".join(ch for ch in text.lower() if ch.isalnum())


PERSO_COLS = {
    "nom": "Nom", "rarete": "Rareté", "element": "Element", "arme": "Arme",
    "roles": "Rôles", "attaque": "Attaque", "competence": "Compétence",
    "dechainement": "Déchaînement", "stellar": "Stellar", "lunar": "Lunar",
    "hexe": "Hexe", "urlphoto": "Url photo",
}
PLAYER_COLS = {
    "possede": "Possédé", "perso": "Nom", "niveau": "Niveau",
    "nivattaque": "Niv.Attaque", "nivcompetence": "Niv.Compétence",
    "nivdechainement": "Niv.Déchaînement",
    "constelation": "Constellation", "constellation": "Constellation",
}


def _read_workbook() -> dict[str, pd.DataFrame]:
    if LOCAL_FILE:
        src = LOCAL_FILE
    else:
        secrets = _secrets()
        sheet_id = _sheet_id(secrets)
        account = secrets.get("gcp_service_account")
        content = _download_private(sheet_id, account) if account else _download_public(sheet_id)
        src = io.BytesIO(content)
    # keep_default_na=False : le texte « N/A » (priorité) ne doit pas devenir une valeur vide.
    return pd.read_excel(
        src, sheet_name=None, header=1, keep_default_na=False, na_values=[""]
    )


def _rename(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    df = df.loc[:, [c for c in df.columns if not str(c).startswith("Unnamed")]]
    df = df.rename(columns={c: mapping[_norm(c)] for c in df.columns if _norm(c) in mapping})
    return df.loc[:, ~df.columns.duplicated()]


def _clean_perso(raw: pd.DataFrame) -> pd.DataFrame:
    df = _rename(raw, PERSO_COLS).dropna(subset=["Nom"]).copy()
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype("string").str.strip()
    for col in ["Attaque", "Compétence", "Déchaînement"]:
        df[col] = df[col].fillna("N/A")
    df["Rôles"] = df["Rôles"].fillna("")
    df["Roles_list"] = df["Rôles"].apply(lambda s: [r.strip() for r in s.split("/") if r.strip()])

    def specialite(row) -> str:
        return " / ".join(s for s in SPECIALITES if str(row.get(s, "")).strip().lower() == "oui")

    df["Spécialité"] = df.apply(specialite, axis=1)
    return df.reset_index(drop=True)


def _clean_player(raw: pd.DataFrame) -> pd.DataFrame:
    df = _rename(raw, PLAYER_COLS).dropna(subset=["Nom"]).copy()
    df["Nom"] = df["Nom"].astype("string").str.strip()
    df["Possédé"] = df["Possédé"].astype("string").str.strip().str.lower().eq("oui")
    for col in ["Niveau", "Niv.Attaque", "Niv.Compétence", "Niv.Déchaînement", "Constellation"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.reset_index(drop=True)


# ───── Note des personnages ─────
PRIORITY_WEIGHTS = {"Prioritaire": 3, "Secondaire": 2, "Optionel": 1, "Optionnel": 1, "N/A": 0}
WEIGHT_LEVEL = 0.30      # part du niveau (sur 90) dans la note
WEIGHT_TALENTS = 0.70    # part des talents (pondérés par leur priorité)
TALENTS = [("Attaque", "Niv.Attaque"), ("Compétence", "Niv.Compétence"),
           ("Déchaînement", "Niv.Déchaînement")]


def note_parts(row) -> tuple[float, float]:
    """(points niveau sur 3, points talents sur 7) qui composent la note sur 10."""
    level = min(max((row["Niveau"] - 1) / 89, 0), 1) if pd.notna(row["Niveau"]) else 0.0
    num = den = 0.0
    for prio_col, lvl_col in TALENTS:
        w = PRIORITY_WEIGHTS.get(str(row[prio_col]), 0)
        lvl = 1 if pd.isna(row[lvl_col]) else row[lvl_col]
        num += w * min(max((lvl - 1) / 9, 0), 1)
        den += w
    talents = num / den if den else 1.0
    return 10 * WEIGHT_LEVEL * level, 10 * WEIGHT_TALENTS * talents


def compute_note(row) -> float:
    """Note sur 10 : 30 % niveau (1 → 90) + 70 % talents (1 → 10) pondérés par priorité.

    Prioritaire compte 3 fois, Secondaire 2 fois, Optionnel 1 fois, N/A pas du tout.
    """
    if not row["Possédé"] or pd.isna(row["Niveau"]):
        return float("nan")
    level = min(max((row["Niveau"] - 1) / 89, 0), 1)
    num = den = 0.0
    for prio_col, lvl_col in TALENTS:
        w = PRIORITY_WEIGHTS.get(str(row[prio_col]), 0)
        lvl = 1 if pd.isna(row[lvl_col]) else row[lvl_col]
        num += w * min(max((lvl - 1) / 9, 0), 1)
        den += w
    talents = num / den if den else 1.0
    return round(10 * (WEIGHT_LEVEL * level + WEIGHT_TALENTS * talents), 1)


def grade(note: float) -> str:
    if pd.isna(note):
        return ""
    return "S" if note >= 9 else "A" if note >= 7.5 else "B" if note >= 6 else "C" if note >= 4 else "D"


def player_sheets(sheets: dict[str, pd.DataFrame]) -> list[str]:
    """Onglets joueurs détectés automatiquement : ceux qui ont une colonne « Possédé ».

    Aucun nom de joueur n'est écrit dans le code : ajouter un onglet joueur au Sheet
    (même structure) suffit à ajouter un profil.
    """
    return [name for name, df in sheets.items()
            if name != "Perso" and "possede" in {_norm(c) for c in df.columns}]


def load_all() -> dict[str, pd.DataFrame]:
    """Retourne {profil: DataFrame} pour 'Global' et chaque joueur.

    Colonnes communes : infos du personnage + 'Possédé' (bool) ;
    pour les joueurs : Niveau, Niv.*, Constellation.
    """
    sheets = _read_workbook()
    perso = _clean_perso(sheets["Perso"])

    out = {"Global": perso.assign(Possédé=True)}
    for name in player_sheets(sheets):
        player = _clean_player(sheets[name])
        out[name] = perso.merge(player, on="Nom", how="left").assign(
            Possédé=lambda d: d["Possédé"].fillna(False).astype(bool)
        )
        out[name]["Note"] = out[name].apply(compute_note, axis=1)
        out[name]["Rang"] = out[name]["Note"].apply(grade)
    return out
