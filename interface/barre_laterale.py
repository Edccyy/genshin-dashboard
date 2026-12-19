"""Barre latérale : marque, connexion / choix du profil, navigation, actions et filtres."""
from __future__ import annotations

import html
from collections.abc import Callable

import pandas as pd
import streamlit as st

from interface.composants import md
from noyau import connexion
from noyau.donnees import SPECIALITES

CLES_FILTRES = ("f_rarete", "f_elem", "f_arme", "f_role", "f_spec", "f_const")


def section(cible, titre: str) -> None:
    md(cible, f'<div class="side-sec">{html.escape(titre)}</div>')


def entete(environnement: str = "") -> None:
    """Bandeau d'environnement (ex. RECETTE) puis logo et nom de l'application."""
    if environnement:
        md(st.sidebar, f'<div class="env-badge">⚠ {html.escape(environnement.upper())}</div>')
    md(st.sidebar, '<div class="side-brand"><div class="logo">✦</div><div><b>Genshin Dashboard</b>'
                   '<small>Suivi de collection</small></div></div>')


# ───────────────────────────── Connexion et profil ─────────────────────────────
def _se_connecter(codes: dict[str, str]) -> None:
    profil = connexion.verifier(st.session_state.get("login_name", ""),
                                st.session_state.get("login_code", ""), codes)
    if profil:
        st.session_state.update(user=profil, login_error="", page="Global",
                                profile="Global" if profil == connexion.ADMIN else profil)
    else:
        st.session_state["login_error"] = "Profil ou code incorrect."  # message volontairement vague
    st.session_state.update(login_name="", login_code="")


def se_deconnecter() -> None:
    st.session_state.update(user=None, profile="Global", page="Global")


def choix_profil(profils: list[str], codes: dict[str, str]) -> None:
    """Sans codes configurés : liste libre de tous les profils.
    Avec codes : formulaire de connexion, puis liste des seuls profils autorisés."""
    sb = st.sidebar
    section(sb, "Profil")
    if not codes:
        sb.selectbox("Profil", profils, label_visibility="collapsed", key="profile")
        return
    utilisateur = st.session_state.get("user")
    if not utilisateur:
        with sb.form("login", border=False):
            st.text_input("Profil", key="login_name", placeholder="Nom du profil",
                          label_visibility="collapsed")
            st.text_input("Code", key="login_code", type="password", placeholder="Code d'accès",
                          label_visibility="collapsed")
            st.form_submit_button("Se connecter", type="primary", width="stretch",
                                  on_click=_se_connecter, args=(codes,))
        if st.session_state.get("login_error"):
            md(sb, f'<div class="login-err">{st.session_state["login_error"]}</div>')
        md(sb, '<div class="login-hint">Sans connexion : vue Global uniquement.</div>')
    else:
        joueurs = [p for p in profils if p != "Global"]
        nom = "Administrateur" if utilisateur == connexion.ADMIN else utilisateur
        md(sb, f'<div class="who">👤 Connecté : <b>{html.escape(nom)}</b></div>')
        sb.selectbox("Profil", connexion.profils_autorises(utilisateur, joueurs),
                     label_visibility="collapsed", key="profile")


def navigation(profil: str) -> str:
    """Bouton de passage Vue globale ⇄ Fiche personnage. Renvoie la page à afficher."""
    st.session_state.setdefault("page", "Global")
    if profil == "Global":
        return "Global"
    page = st.session_state["page"]
    section(st.sidebar, "Page")
    cible = "Personnage" if page == "Global" else "Global"
    libelle = "Fiche personnage  →" if cible == "Personnage" else "←  Vue globale"
    st.sidebar.button(libelle, key="switch_page", type="primary", width="stretch",
                      on_click=lambda: st.session_state.update(page=cible))
    return page


def actions(actualiser: Callable[[], None], connecte: bool) -> None:
    st.sidebar.divider()
    if st.sidebar.button("↻  Actualiser", width="stretch"):
        actualiser()
        st.rerun()
    if connecte:
        st.sidebar.button("⎋  Se déconnecter", width="stretch", on_click=se_deconnecter)


# ───────────────────────────── Filtres ─────────────────────────────
def _reinitialiser_filtres() -> None:
    for cle in CLES_FILTRES:
        st.session_state[cle] = []


def filtres(persos: pd.DataFrame) -> tuple[pd.DataFrame, set[int]]:
    """Filtres de la vue globale (une sélection vide = « Tout »).

    Renvoie les personnages filtrés et les constellations choisies, qui ne s'appliquent
    qu'aux personnages possédés.
    """
    sb = st.sidebar
    section(sb, "Filtres")
    raretes = sb.multiselect("Raretés", sorted(persos["Rareté"].unique(), reverse=True),
                             placeholder="Tout", key="f_rarete")
    elements = sb.multiselect("Éléments", sorted(persos["Element"].unique()), placeholder="Tout", key="f_elem")
    armes = sb.multiselect("Armes", sorted(persos["Arme"].unique()), placeholder="Tout", key="f_arme")
    roles = sb.multiselect("Rôles", sorted(persos["Roles_list"].explode().dropna().unique()),
                           placeholder="Tout", key="f_role")
    specialites = sb.multiselect("Spécialités", SPECIALITES, placeholder="Tout", key="f_spec")
    constellations = []
    if "Constellation" in persos.columns:  # profils joueurs uniquement
        constellations = sb.multiselect("Constellations", [f"C{i}" for i in range(7)], placeholder="Tout",
                                        key="f_const")
    sb.button("Réinitialiser les filtres", on_click=_reinitialiser_filtres)

    garde = pd.Series(True, index=persos.index)
    if raretes:
        garde &= persos["Rareté"].isin(raretes)
    if elements:
        garde &= persos["Element"].isin(elements)
    if armes:
        garde &= persos["Arme"].isin(armes)
    if roles:
        garde &= persos["Roles_list"].apply(lambda rs: any(r in roles for r in rs))
    if specialites:
        garde &= persos["Spécialité"].apply(lambda s: any(x in s for x in specialites))
    return persos[garde], {int(c[1]) for c in constellations}
