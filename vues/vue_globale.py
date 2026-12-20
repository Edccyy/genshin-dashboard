"""Vue globale : KPI, top 3, répartitions, rôles et tableau détaillé."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from interface import barre_laterale, graphiques
from interface.composants import bandeau, carte, kpi_specialite, kpi_top3, titre_carte
from interface.couleurs import RARETE_COLORS, Theme, couleur_element
from interface.tableau import tableau_triable
from noyau.donnees import SPECIALITES


def _nombre_specialite(persos: pd.DataFrame, specialite: str) -> int:
    return int((persos[specialite].astype(str).str.lower() == "oui").sum())


def _repartitions(possedes: pd.DataFrame, t: Theme, est_joueur: bool) -> list[tuple]:
    """(titre, effectifs, couleurs) de chaque graphique en anneau."""
    par_element = possedes["Element"].value_counts()
    par_rarete = possedes["Rareté"].value_counts().reindex(["5 étoiles", "4 étoiles"]).dropna().astype(int)
    par_arme = possedes["Arme"].value_counts()
    graphes = [("Éléments", par_element, [couleur_element(e, t.accent) for e in par_element.index])]
    if est_joueur:
        par_const = (possedes["Constellation"].dropna().astype(int).value_counts()
                     .reindex(range(7), fill_value=0))
        par_const = par_const[par_const > 0]
        degrade = t.ramp(7)
        couleurs = [degrade[i] for i in par_const.index]
        par_const.index = [f"C{i}" for i in par_const.index]
        graphes.append(("Constellations", par_const, couleurs))
    graphes += [("Raretés", par_rarete, [RARETE_COLORS.get(r, t.accent) for r in par_rarete.index]),
                ("Armes", par_arme, t.palette)]
    return graphes


def afficher(profil: str, persos: pd.DataFrame, t: Theme) -> None:
    filtres, constellations = barre_laterale.filtres(persos)
    possedes = filtres[filtres["Possédé"]]
    est_joueur = profil != "Global"
    if est_joueur and constellations:
        possedes = possedes[possedes["Constellation"].isin(constellations)]
    bandeau("Vue globale" if est_joueur else "Base de données",
            profil if est_joueur else "Tous les personnages", len(possedes), len(filtres))

    # KPI des spécialités (+ top 3 pour les joueurs)
    colonnes = st.columns([1, 1, 1, 1.35] if est_joueur else 3)
    for col, specialite in zip(colonnes, SPECIALITES):
        total = _nombre_specialite(filtres, specialite) if est_joueur else None
        kpi_specialite(col, specialite, _nombre_specialite(possedes, specialite), total)
    if est_joueur:
        top = possedes.dropna(subset=["Note"]).sort_values(["Note", "Constellation", "Nom"],
                                                           ascending=[False, False, True]).head(3)
        kpi_top3(colonnes[3], top)

    # Répartitions
    graphes = _repartitions(possedes, t, est_joueur)
    for col, (titre, effectifs, couleurs) in zip(st.columns(len(graphes)), graphes):
        with col, carte():
            titre_carte(titre)
            if effectifs.empty:
                st.caption("Aucune donnée")
            else:
                graphiques.afficher(graphiques.anneau(effectifs, couleurs, t), f"donut_{titre}")

    # Rôles et tableau détaillé
    gauche, droite = st.columns([1, 2])
    with gauche, carte("pair"):
        titre_carte("Rôles", "Un personnage compte dans chacun de ses rôles")
        graphiques.afficher(graphiques.barres_roles(possedes, t), "roles")
    with droite, carte("pair"):
        titre_carte("Détails", f"{len(possedes)} personnages · clic sur un en-tête pour trier")
        colonnes_tableau = ["Nom", "Element", "Rôles", "Arme", "Spécialité", "Rareté", "Photo"]
        if est_joueur:
            colonnes_tableau += ["Note", "Rang"]
        tableau_triable(possedes.sort_values("Nom")[colonnes_tableau], t, hauteur=372)
