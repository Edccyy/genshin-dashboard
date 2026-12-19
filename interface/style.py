"""Injection de la feuille de style et protection contre la traduction automatique."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from interface.couleurs import RARETE_COLORS, Theme, mix, rgba

POLICE = "Inter, 'Segoe UI', system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif"
FICHIER_CSS = Path(__file__).with_name("style.css")


@lru_cache(maxsize=1)
def _feuille_de_style() -> str:
    return FICHIER_CSS.read_text(encoding="utf-8")


def variables_css(t: Theme) -> dict[str, str]:
    """Couleurs du thème, exposées au CSS sous forme de variables."""
    return {
        "police": POLICE,
        "fond": t.bg,
        "primaire": t.primary,
        "primaire-sombre": mix(t.primary, "#000000", 0.25),
        "accent": t.accent,
        "accent-clair": mix(t.accent, "#ffffff", 0.35),
        "accent-doux": mix(t.accent, "#ffffff", 0.3),
        "accent-survol": mix(t.accent, "#ffffff", 0.15),
        "accent-halo": rgba(t.accent, .45),
        "texte": t.text,
        "texte-discret": t.muted,
        "bandeau-debut": t.header_from,
        "bandeau-fin": t.header_to,
        "ombre-bandeau": rgba(t.primary, .25),
        "ombre-carte": rgba(t.primary, .06),
        "trait": t.line,
        "pastel": t.soft,
        "etoile5": RARETE_COLORS["5 étoiles"],
        "etoile4": RARETE_COLORS["4 étoiles"],
    }


def injecter_style(t: Theme) -> None:
    """Applique la feuille de style avec les couleurs du profil affiché."""
    variables = "".join(f"--{nom}: {valeur}; " for nom, valeur in variables_css(t).items())
    st.markdown(f"<style>:root {{ {variables}}}\n{_feuille_de_style()}</style>", unsafe_allow_html=True)


def bloquer_traduction() -> None:
    """Déclare la page en français et non traduisible.

    La traduction automatique du navigateur modifie le texte de la page, ce qui empêche
    Streamlit de le mettre à jour (noms superposés, compteurs figés).
    """
    script = ("<script>const d = window.parent.document;"
              "d.documentElement.lang = 'fr'; d.documentElement.setAttribute('translate', 'no');"
              "d.documentElement.classList.add('notranslate');"
              "if (!d.querySelector('meta[name=google]')) { const m = d.createElement('meta');"
              "m.name = 'google'; m.content = 'notranslate'; d.head.appendChild(m); }</script>")
    with st.sidebar:  # dans la barre latérale, masqué : ne décale rien
        if hasattr(st, "iframe"):          # Streamlit récent
            st.iframe(script, height=1)
        else:                              # Streamlit plus ancien
            components.html(script, height=0)
