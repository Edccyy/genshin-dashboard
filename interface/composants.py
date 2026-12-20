"""Composants d'affichage réutilisables : cartes, titres, pastilles, bandeau, KPI.

Les fonctions qui renvoient une chaîne produisent un fragment HTML à insérer ailleurs ;
celles qui ne renvoient rien affichent directement dans la page.
"""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from interface.couleurs import GRIS, RANG_COLORS, Theme, couleur_element, mix

ICONES_SPECIALITE = {"Lunar": "☾", "Stellar": "✦", "Hexe": "⬡"}
LIBELLES_SPECIALITE = {"Lunar": "Lunar", "Stellar": "Stellar", "Hexe": "Hexerei"}


def md(cible, corps: str, **_options) -> None:
    """Affiche du HTML protégé de la traduction automatique du navigateur."""
    cible.markdown(f'<div translate="no" class="notranslate">{corps}</div>', unsafe_allow_html=True)


# ───────────────────────────── Cartes ─────────────────────────────
def reinitialiser_cartes() -> None:
    """À appeler au début de chaque affichage : renumérote les cartes à partir de 1."""
    st.session_state["_nb_cartes"] = 0


def carte(taille: str = "free"):
    """Carte blanche. taille : 'free' (hauteur libre), 'cell' (case de grille),
    'tall' (2 cases de haut) ou 'pair' (Rôles / Détails).

    La taille est inscrite dans la clé du conteneur, ce qui permet de la styler en CSS.
    """
    st.session_state["_nb_cartes"] = st.session_state.get("_nb_cartes", 0) + 1
    return st.container(key=f"card_{taille}_{st.session_state['_nb_cartes']}")


def titre_carte(titre: str, sous_titre: str = "") -> None:
    sous = f'<div class="card-sub">{html.escape(sous_titre)}</div>' if sous_titre else ""
    md(st, f'<div class="card-head"><div class="card-title">{html.escape(titre)}</div>{sous}</div>')


def bandeau(surtitre: str, titre: str, possedes: int | None = None, total: int | None = None) -> None:
    """Bandeau de page, avec compteur et barre de progression si possedes/total sont donnés."""
    droite = ""
    if possedes is not None and total:
        pct = 100 * possedes / total
        droite = (f'<div class="cnt"><div class="num">{possedes} <span>/ {total}</span></div>'
                  f'<div class="lbl">personnages possédés · {pct:.0f} %</div>'
                  f'<div class="bar"><i style="width:{pct:.1f}%"></i></div></div>')
    md(st, f'<div class="hdr"><div><div class="eyebrow">{html.escape(surtitre)}</div>'
           f'<div class="ttl">{html.escape(titre)}</div></div>{droite}</div>')


def kpi_specialite(cible, specialite: str, possedes: int, total: int | None = None) -> None:
    part = f'<span class="share">{possedes} / {total}</span>' if total else ""
    md(cible, f'<div class="kpi"><div class="ico">{ICONES_SPECIALITE[specialite]}</div>'
              f'<div><div class="label">{LIBELLES_SPECIALITE[specialite]}</div>'
              f'<div class="value">{possedes}</div></div>{part}</div>')


def kpi_top3(cible, top: pd.DataFrame) -> None:
    medailles = ["🥇", "🥈", "🥉"]
    lignes = "".join(
        f'<div class="top-row"><span>{medailles[i]} {portrait(p["Nom"], p.get("Photo", ""), couleur_element(p["Element"]), 20)}'
        f'<b>{html.escape(p["Nom"])}</b></span>'
        f'{badge_rang(p["Note"], p["Rang"])}</div>'
        for i, (_, p) in enumerate(top.iterrows()))
    md(cible, f'<div class="kpi top"><div class="label">Top 3 personnages</div>'
              f'{lignes or "<div class=label>Aucun</div>"}</div>')


# ───────────────────────────── Fragments HTML ─────────────────────────────
def portrait(nom: str, photo: str, couleur: str, taille: int, classe: str = "") -> str:
    """Rond avec la photo du personnage, ou son initiale sur fond de couleur.

    Si la photo ne charge pas, le CSS affiche l'initiale à sa place (pseudo-élément
    ::after, que le navigateur ne dessine que pour une image cassée).
    """
    initiale = html.escape(str(nom)[:1].upper())
    fond = f"background:linear-gradient(135deg,{couleur},{mix(couleur, '#000000', .25)})"
    image = (f'<img src="{html.escape(photo, quote=True)}" alt="" loading="lazy" referrerpolicy="no-referrer" '
             f'data-initiale="{initiale}">' if photo else initiale)
    return (f'<span class="portrait {classe}" style="{fond};width:{taille}px;height:{taille}px;'
            f'font-size:{taille * 0.44:.0f}px">{image}</span>')



def pastille(texte: str, couleur: str, pleine: bool = False) -> str:
    style = (f"background:{couleur};color:#fff" if pleine
             else f"background:{mix(couleur, '#ffffff', .85)};color:{mix(couleur, '#000000', .25)}")
    return f'<span class="pill" style="{style}">{html.escape(texte)}</span>'


def badge_rang(note, rang: str, grand: bool = False) -> str:
    if pd.isna(note):
        return ""
    classe = "grade big" if grand else "grade"
    return (f'<span class="{classe}"><i style="background:{RANG_COLORS.get(rang, GRIS)}">{rang}</i>'
            f'<span>{note:.1f}<small>/10</small></span></span>')


def etoiles(rarete: str) -> str:
    """« 5 étoiles » -> ★★★★★ en couleur."""
    return (f'<span class="star{rarete[0]}">{"★" * int(rarete[0])}</span>' if rarete[:1].isdigit()
            else html.escape(rarete))


def element(nom: str) -> str:
    """Nom de l'élément précédé d'une pastille de sa couleur."""
    return f'<span class="dot" style="background:{couleur_element(nom)}"></span>{html.escape(nom)}'


def specialites(valeur: str, t: Theme) -> str:
    return "".join(pastille(f"{ICONES_SPECIALITE.get(s.strip(), '')} {s.strip()}", t.accent)
                   for s in valeur.split("/") if s.strip())


def cellule(colonne: str, valeur, t: Theme) -> str:
    """Contenu HTML d'une cellule du tableau, mis en forme selon la colonne."""
    texte = "" if pd.isna(valeur) else str(valeur)
    if colonne == "Element":
        return element(texte)
    if colonne == "Rareté":
        return etoiles(texte)
    if colonne == "Spécialité":
        return specialites(texte, t)
    return html.escape(texte)
