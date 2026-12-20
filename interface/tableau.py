"""Tableau « Détails » triable : un clic sur un en-tête trie la colonne, un 2e clic inverse l'ordre.

Le tableau est affiché dans un cadre isolé (iframe) pour pouvoir exécuter le petit script
de tri ; sa mise en page est dans tableau.html.
"""
from __future__ import annotations

import html
from functools import lru_cache
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from interface.composants import badge_rang, cellule, portrait
from interface.couleurs import Theme, couleur_element, mix
from interface.style import variables_css

MODELE = Path(__file__).with_name("tableau.html")
LIBELLES = {"Element": "Élément"}
COLONNES_NUMERIQUES = {"Rareté", "Note"}
COLONNES_CACHEES = {"Rang", "Photo"}   # servent à l'affichage d'une autre colonne


@lru_cache(maxsize=1)
def _modele() -> str:
    return MODELE.read_text(encoding="utf-8")


def valeur_de_tri(colonne: str, valeur) -> str:
    """Valeur utilisée pour trier une cellule (nombre ou texte ; vide = toujours en bas)."""
    if pd.isna(valeur) or valeur == "":
        return ""
    if colonne == "Rareté":
        return str(valeur)[:1]
    if colonne == "Note":
        return f"{float(valeur):.1f}"
    return str(valeur)


def _contenu(colonne: str, perso, t: Theme) -> str:
    if colonne == "Note":
        return badge_rang(perso["Note"], perso["Rang"])
    if colonne == "Nom":
        photo = perso.get("Photo", "")
        return (f'<span class="nom">{portrait(perso["Nom"], photo, couleur_element(perso["Element"]), 26)}'
                f'{html.escape(str(perso["Nom"]))}</span>')
    return cellule(colonne, perso[colonne], t)


def tableau_triable(persos: pd.DataFrame, t: Theme, hauteur: int) -> None:
    colonnes = [c for c in persos.columns if c not in COLONNES_CACHEES]
    entete = "".join(
        f'<th data-type="{"num" if c in COLONNES_NUMERIQUES else "txt"}"'
        f'{" class=asc" if c == "Nom" else ""}>{html.escape(LIBELLES.get(c, c))}<span class="arrow"></span></th>'
        for c in colonnes)
    lignes = "".join(
        "<tr>" + "".join(f'<td data-v="{html.escape(valeur_de_tri(c, p[c]))}">{_contenu(c, p, t)}</td>'
                         for c in colonnes) + "</tr>"
        for _, p in persos.iterrows())

    variables = {**variables_css(t), "hauteur": f"{hauteur}px",
                 "entete-survol": mix(t.primary, t.accent, .3),
                 "trait-clair": mix(t.line, "#ffffff", .4),
                 "zebre": mix(t.soft, "#ffffff", .45)}
    document = (_modele()
                .replace("/*VARIABLES*/", " ".join(f"--{k}: {v};" for k, v in variables.items()))
                .replace("<!--ENTETE-->", entete)
                .replace("<!--LIGNES-->", lignes))
    if hasattr(st, "iframe"):
        st.iframe(document, height=hauteur)
    else:
        components.html(document, height=hauteur)
