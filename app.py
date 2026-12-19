"""Genshin Dashboard : point d'entrée de l'application Streamlit.

Organisation du code :
  noyau/      logique sans affichage (configuration, données, notation, connexion)
  interface/  affichage (couleurs, style, composants, graphiques, tableau, barre latérale)
  vues/       pages : vue globale et fiche personnage
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from interface import barre_laterale
from interface.composants import reinitialiser_cartes
from interface.couleurs import build_themes
from interface.style import bloquer_traduction, injecter_style
from noyau import configuration, connexion, donnees
from vues import fiche_personnage, vue_globale

st.set_page_config(page_title="Genshin Dashboard", page_icon="✦", layout="wide",
                   initial_sidebar_state="expanded")


@st.cache_data(ttl=300, show_spinner="Chargement des données…")
def _charger(version: str) -> dict[str, pd.DataFrame]:
    """Données mises en cache 5 minutes ; changer VERSION_DONNEES invalide le cache."""
    return donnees.charger()


def _profil_affiche(profils: list[str], codes: dict[str, str]) -> str:
    """Profil à afficher, ramené à « Global » s'il n'est pas autorisé."""
    if codes:
        joueurs = [p for p in profils if p != "Global"]
        if st.session_state.get("profile") not in connexion.profils_autorises(st.session_state.get("user"), joueurs):
            st.session_state["profile"] = "Global"
    return st.session_state.get("profile", "Global")


def main() -> None:
    reinitialiser_cartes()
    try:
        profils = _charger(donnees.VERSION_DONNEES)
    except Exception as erreur:  # noqa: BLE001 — message lisible plutôt qu'une trace Python
        st.error(f"Impossible de charger les données : {erreur}")
        st.stop()

    codes = configuration.codes_acces()     # sans section [codes] : accès libre à tous les profils
    joueurs = [p for p in profils if p != "Global"]
    profil = _profil_affiche(list(profils), codes)
    themes = build_themes(joueurs, configuration.couleurs_personnalisees())
    theme = themes.get(profil, themes["Global"])
    injecter_style(theme)

    barre_laterale.entete(configuration.environnement())
    barre_laterale.choix_profil(list(profils), codes)
    page = barre_laterale.navigation(profil)
    barre_laterale.actions(_charger.clear, connecte=bool(codes and st.session_state.get("user")))
    bloquer_traduction()

    with st.container(key=f"view_{profil}_{page}"):  # remontage propre à chaque changement
        vue = vue_globale if page == "Global" else fiche_personnage
        vue.afficher(profil, profils[profil], theme)


main()
