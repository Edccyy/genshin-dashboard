"""Lecture de la configuration : secrets Streamlit et variables d'environnement.

Aucun identifiant ni mot de passe n'est écrit dans le code. Tout vient des « secrets » :
  - en ligne : Streamlit Cloud > app > Settings > Secrets
  - en local : fichier .streamlit/secrets.toml (jamais envoyé sur GitHub)
Le format attendu est décrit dans secrets.exemple.toml.
"""
from __future__ import annotations

import os


def secrets() -> dict:
    """Tous les secrets, ou un dictionnaire vide s'il n'y a pas de fichier de secrets."""
    try:
        import streamlit as st
        return dict(st.secrets)
    except Exception:  # pas de fichier de secrets
        return {}


def fichier_local() -> str | None:
    """Classeur Excel local à lire à la place du Google Sheet (variable GENSHIN_XLSX)."""
    return os.getenv("GENSHIN_XLSX")


def identifiant_sheet() -> str:
    sheet_id = secrets().get("sheet_id") or os.getenv("GENSHIN_SHEET_ID")
    if not sheet_id:
        raise RuntimeError("Identifiant du Google Sheet manquant : ajoute sheet_id dans les secrets.")
    return sheet_id


def compte_de_service() -> dict | None:
    """Clé du compte de service Google (section [gcp_service_account]), si elle existe."""
    compte = secrets().get("gcp_service_account")
    return dict(compte) if compte else None


def codes_acces() -> dict[str, str]:
    """Codes de connexion (section [codes]) : profil -> code, plus 'admin'."""
    codes = secrets().get("codes", {}) or {}
    return {str(k): str(v) for k, v in dict(codes).items() if str(v).strip()}


def couleurs_personnalisees() -> dict:
    """Couleurs des profils (section [themes]) : profil -> {primary, accent}."""
    return dict(secrets().get("themes", {}) or {})


def environnement() -> str:
    """Nom de l'environnement (ex. 'recette'), affiché en bandeau ; vide en production."""
    return str(secrets().get("environment", "")).strip()
