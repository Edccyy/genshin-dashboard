"""Graphiques Plotly : anneaux (donuts), barres des rôles, jauges."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from interface.couleurs import Theme, mix
from interface.style import POLICE

CONFIG_PLOTLY = {"displayModeBar": False}


def _mise_en_page(fig: go.Figure, hauteur: int, **options) -> go.Figure:
    fig.update_layout(height=hauteur, font=dict(family=POLICE, color="#374151"),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      hoverlabel=dict(font_family=POLICE, bgcolor="#fff"), **options)
    return fig


def anneau(comptes: pd.Series, couleurs: list[str], t: Theme, legende_centre: str = "persos") -> go.Figure:
    """Graphique en anneau, total au centre, légende à droite."""
    fig = go.Figure(go.Pie(
        labels=[str(k) for k in comptes.index], values=comptes.values, hole=0.62, sort=False,
        direction="clockwise", marker=dict(colors=couleurs, line=dict(color="#fff", width=3)),
        textinfo="value", textposition="outside", textfont=dict(color=t.text, size=13),
        hovertemplate="<b>%{label}</b><br>%{value} personnages · %{percent}<extra></extra>",
    ))
    fig.add_annotation(
        text=f"<b>{int(comptes.sum())}</b><br><span style='font-size:11px;color:#6b7280'>{legende_centre}</span>",
        x=0.5, y=0.5, showarrow=False, font=dict(size=24, color=t.text))
    return _mise_en_page(fig, 235, margin=dict(l=30, r=10, t=22, b=22),
                         legend=dict(orientation="v", y=0.5, x=1.02, xanchor="left", yanchor="middle",
                                     font=dict(size=11), itemwidth=30))


def barres_roles(persos: pd.DataFrame, t: Theme) -> go.Figure:
    """Nombre de personnages par rôle (un personnage compte dans chacun de ses rôles)."""
    comptes = persos["Roles_list"].explode().dropna().value_counts()
    couleurs = [t.accent if i < 3 else mix(t.accent, "#ffffff", 0.45) for i in range(len(comptes))]
    fig = go.Figure(go.Bar(
        x=comptes.values, y=comptes.index, orientation="h", marker=dict(color=couleurs, cornerradius=5),
        text=comptes.values, textposition="outside", cliponaxis=False,
        textfont=dict(size=12, color=t.text), hovertemplate="%{y} : %{x}<extra></extra>",
    ))
    return _mise_en_page(fig, 372, margin=dict(l=5, r=30, t=5, b=5), bargap=0.28,
                         yaxis=dict(autorange="reversed", tickfont=dict(size=12, color="#374151")),
                         xaxis=dict(visible=False))


def jauge(valeur, minimum: float, maximum: float, t: Theme, hauteur: int = 200) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=None if pd.isna(valeur) else float(valeur),
        number=dict(font=dict(size=42, color=t.text, family=POLICE), valueformat=".0f"),
        gauge=dict(
            axis=dict(range=[minimum, maximum], tickvals=[minimum, maximum],
                      tickfont=dict(size=11, color="#9ca3af"), ticks=""),
            bar=dict(color=t.accent, thickness=1), bgcolor=t.soft, borderwidth=0,
        ),
    ))
    return _mise_en_page(fig, hauteur, margin=dict(l=30, r=30, t=15, b=5))


def afficher(fig: go.Figure, cle: str) -> None:
    st.plotly_chart(fig, width="stretch", config=CONFIG_PLOTLY, key=cle)
