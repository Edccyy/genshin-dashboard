"""Fiche personnage : sélection, fiche détaillée, jauges et objectifs à atteindre."""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from interface import graphiques
from interface.composants import (badge_rang, bandeau, carte, element, etoiles, md, pastille,
                                  specialites, titre_carte)
from interface.couleurs import PRIORITY_COLORS, PRIORITY_LABELS, GRIS, Theme, couleur_element, mix
from noyau import notation

COULEUR_NIVEAU = "#6b7280"


def _choisir_personnage(possedes: pd.DataFrame) -> pd.Series:
    """Boutons C0 à C6 pour filtrer, puis liste déroulante des personnages."""
    choix = st.pills("Constellations", [f"C{i}" for i in range(7)], selection_mode="multi",
                     key="perso_const", label_visibility="collapsed")
    liste = possedes
    if choix:
        liste = possedes[possedes["Constellation"].isin({int(c[1]) for c in choix})]
    if liste.empty:
        md(st, '<div class="empty-list">Aucun personnage avec ces constellations.</div>')
        liste = possedes
    constellation = dict(zip(liste["Nom"], liste["Constellation"]))
    nom = st.selectbox("Personnage", liste["Nom"], label_visibility="collapsed",
                       format_func=lambda n: f"{n}  ·  C{int(constellation[n])}"
                       if pd.notna(constellation[n]) else n)
    return possedes[possedes["Nom"] == nom].iloc[0]


def _fiche(perso: pd.Series, t: Theme) -> str:
    couleur = couleur_element(perso["Element"], t.accent)
    roles = "".join(pastille(r, t.primary) for r in perso["Roles_list"])
    specs = specialites(perso["Spécialité"], t) if perso["Spécialité"] else ""
    niveau = "–" if pd.isna(perso["Niveau"]) else int(perso["Niveau"])
    constellation = "–" if pd.isna(perso["Constellation"]) else f"C{int(perso['Constellation'])}"
    pts_niveau, pts_talents = notation.detail_note(perso)
    atteints, total, progression = notation.progression(perso)
    return (
        f'<div class="fiche"><div class="avatar" style="background:linear-gradient(135deg,{couleur},'
        f'{mix(couleur, "#000000", .25)})">{html.escape(perso["Nom"][:1])}</div>'
        f'<div class="name">{html.escape(perso["Nom"])}</div>'
        f'<div class="note-box">{badge_rang(perso["Note"], perso["Rang"], grand=True)}</div>'
        f'<div class="sub">{element(perso["Element"])} · {html.escape(str(perso["Arme"]))} · '
        f'{etoiles(str(perso["Rareté"]))}</div>'
        f'<div>{roles}{specs}</div>'
        f'<div class="stats"><div><b>{niveau}</b><span>Niveau</span></div>'
        f'<div><b>{constellation}</b><span>Constellation</span></div></div>'
        f'<div class="progress-block"><div class="lbl"><span>Progression des objectifs</span>'
        f'<b>{atteints} / {total} atteints</b></div>'
        f'<div class="pbar"><i style="width:{progression:.0f}%"></i></div></div>'
        f'<div class="split"><div><b>{pts_niveau:.1f}<small> / 3</small></b><span>Note niveau</span></div>'
        f'<div><b>{pts_talents:.1f}<small> / 7</small></b><span>Note talents</span></div></div></div>')


def _a_ameliorer(perso: pd.Series) -> str:
    """Objectifs non atteints ; liseré et barre à la couleur de la priorité."""
    restants = notation.objectifs_restants(perso)
    if not restants:
        return '<div class="ok">✓ Tous les objectifs sont atteints</div>'
    lignes = ""
    for o in restants:
        couleur = COULEUR_NIVEAU if o["priorite"] == "Niveau" else PRIORITY_COLORS[o["priorite"]]
        pct = 100 * (o["actuel"] - 1) / (o["cible"] - 1)
        lignes += (f'<li style="border-left:4px solid {couleur}"><div class="todo-top">'
                   f'<b>{html.escape(o["nom"])}</b>'
                   f'<span class="todo-lvl">{o["actuel"]} → <b>{o["cible"]}</b></span></div>'
                   f'<div class="todo-bar"><i style="width:{max(pct, 3):.0f}%;background:{couleur}"></i></div></li>')
    return f"<ul>{lignes}</ul>"


def _pied(contenu: str) -> None:
    md(st, f'<div class="foot">{contenu}</div>')


def afficher(profil: str, persos: pd.DataFrame, t: Theme) -> None:
    possedes = persos[persos["Possédé"]].sort_values("Nom").reset_index(drop=True)
    bandeau("Fiche personnage", profil)
    if possedes.empty:
        st.info("Aucun personnage possédé.")
        return

    gauche, droite = st.columns([1, 3])
    with gauche, carte("tall"):
        titre_carte("Personnage")
        perso = _choisir_personnage(possedes)
        md(st, _fiche(perso, t))

    with droite:
        for col, (talent, niveau_col) in zip(st.columns(3), notation.TALENTS):
            priorite = str(perso[talent])
            objectif = notation.OBJECTIFS_TALENT.get(priorite)
            with col, carte("cell"):
                titre_carte(talent, f"Talent · objectif {objectif}" if objectif else "Talent · pas d'objectif")
                graphiques.afficher(graphiques.jauge(perso[niveau_col], 1, 10, t, hauteur=160), f"g_{talent}")
                _pied(pastille(PRIORITY_LABELS.get(priorite, priorite), PRIORITY_COLORS.get(priorite, GRIS),
                               pleine=True))

        col_const, col_niveau, col_objectifs = st.columns(3)
        constellation = "–" if pd.isna(perso["Constellation"]) else f"C{int(perso['Constellation'])}"
        with col_const, carte("cell"):
            titre_carte("Constellations", "De C0 à C6")
            graphiques.afficher(graphiques.jauge(perso["Constellation"], 0, 6, t, hauteur=160), "g_const")
            _pied(pastille(constellation, t.accent))
        with col_niveau, carte("cell"):
            titre_carte("Niveau", f"Objectif {notation.NIVEAU_MAX}")
            graphiques.afficher(graphiques.jauge(perso["Niveau"], 1, notation.NIVEAU_MAX, t, hauteur=160),
                                "g_level")
            au_max = pd.notna(perso["Niveau"]) and perso["Niveau"] >= notation.NIVEAU_MAX
            _pied(pastille("Niveau max ✓" if au_max else f"Encore {notation.NIVEAU_MAX - int(perso['Niveau'])} niveaux",
                           "#16a34a" if au_max else t.accent))
        with col_objectifs, carte("cell"):
            titre_carte("À améliorer", "Couleur = priorité du talent")
            md(st, f'<div class="todo">{_a_ameliorer(perso)}</div>')
