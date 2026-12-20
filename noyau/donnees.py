"""Chargement et nettoyage des données (Google Sheet ou classeur Excel local).

Structure attendue du classeur :
  - un onglet « Perso » : référentiel des personnages (rareté, élément, arme, rôles,
    priorité de chaque talent, spécialités) ;
  - un onglet par joueur, détecté automatiquement grâce à sa colonne « Possédé ».
Les en-têtes sont en ligne 2. Les noms de colonnes sont reconnus malgré les accents,
la casse ou la ponctuation (« Niv.Déchaînement » = « niv dechainement »).
"""
from __future__ import annotations

import io

import pandas as pd
import requests

from noyau import configuration, notation
from noyau.texte import cle_colonne

# À changer quand la structure des données change : vide le cache de l'app.
VERSION_DONNEES = "7"

SPECIALITES = ["Lunar", "Stellar", "Hexe"]
ONGLET_REFERENTIEL = "Perso"
XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

COLONNES_PERSO = {
    "nom": "Nom", "rarete": "Rareté", "element": "Element", "arme": "Arme",
    "roles": "Rôles", "attaque": "Attaque", "competence": "Compétence",
    "dechainement": "Déchaînement", "stellar": "Stellar", "lunar": "Lunar",
    "hexe": "Hexe", "urlphoto": "Url photo",
}
COLONNES_JOUEUR = {
    "possede": "Possédé", "perso": "Nom", "niveau": "Niveau",
    "nivattaque": "Niv.Attaque", "nivcompetence": "Niv.Compétence",
    "nivdechainement": "Niv.Déchaînement",
    "constelation": "Constellation", "constellation": "Constellation",
}


# ───────────────────────────── Téléchargement ─────────────────────────────
def _telecharger_prive(sheet_id: str, compte: dict) -> bytes:
    """Sheet privé : lecture via le compte de service Google (lecture seule)."""
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2.service_account import Credentials

    identifiants = Credentials.from_service_account_info(
        compte, scopes=["https://www.googleapis.com/auth/drive.readonly"])
    reponse = AuthorizedSession(identifiants).get(
        f"https://www.googleapis.com/drive/v3/files/{sheet_id}/export",
        params={"mimeType": XLSX_MIME}, timeout=30)
    if reponse.status_code in (403, 404):
        raise PermissionError(
            "Le compte de service n'a pas accès au Sheet : partage le Sheet (lecteur) avec "
            f"l'adresse {compte.get('client_email', '?')}.")
    reponse.raise_for_status()
    return reponse.content


def _telecharger_public(sheet_id: str) -> bytes:
    """Sheet partagé « Tous les utilisateurs disposant du lien »."""
    reponse = requests.get(f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx",
                           timeout=30)
    reponse.raise_for_status()
    if "text/html" in reponse.headers.get("Content-Type", ""):
        raise PermissionError(
            "Le Google Sheet n'est pas lisible : ajoute le compte de service dans les secrets "
            "(Sheet privé) ou partage le Sheet par lien.")
    return reponse.content


def lire_classeur() -> dict[str, pd.DataFrame]:
    """Tous les onglets du classeur, en-têtes en ligne 2."""
    source = configuration.fichier_local()
    if not source:
        sheet_id = configuration.identifiant_sheet()
        compte = configuration.compte_de_service()
        contenu = _telecharger_prive(sheet_id, compte) if compte else _telecharger_public(sheet_id)
        source = io.BytesIO(contenu)
    # keep_default_na=False : le texte « N/A » (priorité) ne doit pas devenir une valeur vide.
    return pd.read_excel(source, sheet_name=None, header=1, keep_default_na=False, na_values=[""])


# ───────────────────────────── Nettoyage ─────────────────────────────
def renommer_colonnes(df: pd.DataFrame, correspondance: dict[str, str]) -> pd.DataFrame:
    """Renomme les colonnes reconnues et supprime les colonnes vides (« Unnamed »)."""
    df = df.loc[:, [c for c in df.columns if not str(c).startswith("Unnamed")]]
    df = df.rename(columns={c: correspondance[cle_colonne(c)] for c in df.columns
                            if cle_colonne(c) in correspondance})
    return df.loc[:, ~df.columns.duplicated()]


def adresse_photo(valeur) -> str:
    """Adresse d'image utilisable, ou chaîne vide (seules les adresses http(s) sont gardées)."""
    texte = "" if pd.isna(valeur) else str(valeur).strip()
    return texte if texte.lower().startswith(("https://", "http://")) else ""


def nettoyer_referentiel(brut: pd.DataFrame) -> pd.DataFrame:
    df = renommer_colonnes(brut, COLONNES_PERSO).dropna(subset=["Nom"]).copy()
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()
    for col in ["Attaque", "Compétence", "Déchaînement"]:
        df[col] = df[col].fillna("N/A")
    df["Rôles"] = df["Rôles"].fillna("")
    df["Photo"] = df["Url photo"].apply(adresse_photo) if "Url photo" in df.columns else ""
    df["Roles_list"] = df["Rôles"].apply(lambda s: [r.strip() for r in s.split("/") if r.strip()])
    df["Spécialité"] = df.apply(
        lambda perso: " / ".join(s for s in SPECIALITES if str(perso.get(s, "")).strip().lower() == "oui"),
        axis=1)
    return df.reset_index(drop=True)


def nettoyer_joueur(brut: pd.DataFrame) -> pd.DataFrame:
    df = renommer_colonnes(brut, COLONNES_JOUEUR).dropna(subset=["Nom"]).copy()
    df["Nom"] = df["Nom"].astype("string").str.strip()
    df["Possédé"] = df["Possédé"].astype("string").str.strip().str.lower().eq("oui")
    for col in ["Niveau", "Niv.Attaque", "Niv.Compétence", "Niv.Déchaînement", "Constellation"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.reset_index(drop=True)


def onglets_joueurs(onglets: dict[str, pd.DataFrame]) -> list[str]:
    """Onglets joueurs détectés automatiquement : ceux qui ont une colonne « Possédé ».

    Aucun nom de joueur n'est écrit dans le code : ajouter un onglet joueur au Sheet
    (même structure) suffit à ajouter un profil.
    """
    return [nom for nom, df in onglets.items()
            if nom != ONGLET_REFERENTIEL and "possede" in {cle_colonne(c) for c in df.columns}]


# ───────────────────────────── Assemblage ─────────────────────────────
def assembler(onglets: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """{profil: DataFrame} pour « Global » et chaque joueur.

    Colonnes communes : infos du personnage + « Possédé » (booléen) ;
    pour les joueurs : Niveau, Niv.*, Constellation, Note, Rang.
    """
    referentiel = nettoyer_referentiel(onglets[ONGLET_REFERENTIEL])
    profils = {"Global": referentiel.assign(Possédé=True)}
    for nom in onglets_joueurs(onglets):
        joueur = referentiel.merge(nettoyer_joueur(onglets[nom]), on="Nom", how="left").assign(
            Possédé=lambda d: d["Possédé"].fillna(False).astype(bool))
        joueur["Note"] = joueur.apply(notation.note, axis=1)
        joueur["Rang"] = joueur["Note"].apply(notation.rang)
        profils[nom] = joueur
    return profils


def charger() -> dict[str, pd.DataFrame]:
    """Lit le classeur et renvoie les données de chaque profil."""
    return assembler(lire_classeur())
