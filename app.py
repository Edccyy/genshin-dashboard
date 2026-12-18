"""Dashboard Genshin : version Python (Streamlit + Plotly) du rapport Power BI."""
from __future__ import annotations

import hmac
import html
import unicodedata

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import data
from themes import (ELEMENT_COLORS, PRIORITY_COLORS, PRIORITY_LABELS, RARETE_COLORS, build_themes,
                    Theme, mix, rgba)

st.set_page_config(page_title="Genshin Dashboard", page_icon="✦", layout="wide",
                   initial_sidebar_state="expanded")

FONT = "Inter, 'Segoe UI', system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif"
PLOT_CFG = {"displayModeBar": False}
FILTER_KEYS = ("f_rarete", "f_elem", "f_arme", "f_role", "f_spec", "f_const")
SPEC_ICONS = {"Lunar": "☾", "Stellar": "✦", "Hexe": "⬡"}
SPEC_LABELS = {"Lunar": "Lunar", "Stellar": "Stellar", "Hexe": "Hexerei"}
GRADE_COLORS = {"S": "#e9a23b", "A": "#16a34a", "B": "#3b82f6", "C": "#f97316", "D": "#ef4444"}


def _k(text) -> str:
    """Clé sans accents ni casse : 'Électro' -> 'electro'."""
    return unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower().strip()


ELEM_COLORS = {_k(k): v for k, v in ELEMENT_COLORS.items()}
ELEM_COLORS["electro"] = ELEM_COLORS["elecro"]
ELEM_COLORS["anemo"] = ELEM_COLORS["anemo"]


@st.cache_data(ttl=300, show_spinner="Chargement des données…")
def _load(version: str) -> dict[str, pd.DataFrame]:
    return data.load_all()


def get_data() -> dict[str, pd.DataFrame]:
    out = _load(data.DATA_VERSION)
    # Sécurité : si un ancien cache n'a pas la note, on recharge.
    if any("Note" not in df.columns for name, df in out.items() if name != "Global"):
        _load.clear()
        out = _load(data.DATA_VERSION)
    return out


# ───────────────────────────── Style ─────────────────────────────
def inject_css(t: Theme) -> None:
    st.markdown(
        f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, .stApp, .stApp p, .stApp span, .stApp div, .stApp label, .stApp input {{ font-family: {FONT}; }}
.stApp {{ background: {t.bg}; }}
.stApp [data-testid="stIconMaterial"], .stApp .material-symbols-rounded {{
    font-family: "Material Symbols Rounded" !important; }}
header[data-testid="stHeader"], footer, #MainMenu {{ display: none; }}
section[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(iframe),
section[data-testid="stSidebar"] .element-container:has(iframe) {{ display: none; }}
.block-container {{ padding: 0 1.75rem 2rem 1.75rem; max-width: 1680px; }}
[data-testid="stVerticalBlock"], [data-testid="stHorizontalBlock"] {{ gap: 1.1rem; }}

/* ── Barre latérale ── */
section[data-testid="stSidebar"] {{ background: linear-gradient(180deg, {t.primary} 0%, {mix(t.primary, "#000000", 0.25)} 100%); }}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] {{ display: none; }}
section[data-testid="stSidebar"] > div {{ padding-top: 0; }}
section[data-testid="stSidebar"] label p, section[data-testid="stSidebar"] [role="radiogroup"] p {{
    color: rgba(255,255,255,.92) !important; font-size: .92rem; font-weight: 500; }}
.side-brand {{ display: flex; align-items: center; gap: .7rem; padding: 1.4rem 0 .4rem 0; }}
.side-brand .logo {{ width: 38px; height: 38px; border-radius: 10px; display: grid; place-items: center;
    background: linear-gradient(135deg, {t.accent}, {mix(t.accent, "#ffffff", 0.35)}); color: #fff;
    font-size: 1.2rem; box-shadow: 0 4px 12px {rgba(t.accent, .45)}; }}
.side-brand b {{ color: #fff; font-size: 1.08rem; font-weight: 700; display: block; line-height: 1.15; }}
.side-brand small {{ color: rgba(255,255,255,.6); font-size: .74rem; }}
.side-sec {{ color: rgba(255,255,255,.5); font-size: .68rem; font-weight: 700; letter-spacing: .14em;
    text-transform: uppercase; margin: 1.3rem 0 .15rem 0; }}
section[data-testid="stSidebar"] [data-baseweb="select"] > div {{ background: #fff; border: none; border-radius: 9px; }}
section[data-testid="stSidebar"] [data-baseweb="tag"] {{ background: {t.accent} !important; border-radius: 6px; }}
section[data-testid="stSidebar"] [data-baseweb="tag"] span {{ color: #fff !important; }}
section[data-testid="stSidebar"] .stButton button[kind="primary"] {{ background: {t.accent}; border-color: {t.accent};
    font-weight: 700; padding: .55rem; }}
section[data-testid="stSidebar"] .stButton button[kind="primary"]:hover {{ background: {mix(t.accent, "#ffffff", .15)}; }}
section[data-testid="stSidebar"] hr {{ border-color: rgba(255,255,255,.15); margin: .9rem 0 .5rem 0; }}
section[data-testid="stSidebar"] .stButton button {{ background: rgba(255,255,255,.08); color: #fff;
    border: 1px solid rgba(255,255,255,.22); border-radius: 9px; width: 100%; font-weight: 500;
    transition: all .15s; }}
section[data-testid="stSidebar"] .stButton button:hover {{ background: {t.accent}; border-color: {t.accent}; color: #fff; }}
section[data-testid="stSidebar"] .stButton button p {{ color: #fff !important; }}
section[data-testid="stSidebar"] [role="radiogroup"] label div:first-child {{ border-color: rgba(255,255,255,.55); }}

.env-badge {{ margin-top: 1rem; background: #f59e0b; color: #111827; font-weight: 800; font-size: .8rem;
    letter-spacing: .08em; text-align: center; padding: .45rem; border-radius: 9px; }}

.login-err {{ color: #fecaca; font-weight: 600; font-size: .85rem; margin-top: -.3rem; }}
.login-hint {{ color: rgba(255,255,255,.5); font-size: .75rem; margin-top: .2rem; }}
.who {{ color: rgba(255,255,255,.85); font-size: .85rem; margin-bottom: .35rem; }}
.who b {{ color: #fff; }}
section[data-testid="stSidebar"] [data-testid="stForm"] {{ padding: 0; }}
section[data-testid="stSidebar"] [data-testid="stTextInput"] input {{ background: #fff; border-radius: 9px; }}
section[data-testid="stSidebar"] button[kind="primaryFormSubmit"] {{ background: {t.accent}; border-color: {t.accent};
    font-weight: 700; width: 100%; }}
section[data-testid="stSidebar"] button[kind="primaryFormSubmit"] p {{ color: #fff !important; }}
.empty-list {{ color: #dc2626; font-size: .8rem; font-weight: 600; text-align: center; }}
[class*="st-key-card_tall_"] [data-testid="stButtonGroup"] {{ margin-top: .45rem; }}
[class*="st-key-card_tall_"] [data-testid="stButtonGroup"] button {{ padding: 0 .55rem; min-height: 1.75rem; }}
[class*="st-key-card_tall_"] [data-testid="stButtonGroup"] button[aria-pressed="true"],
[class*="st-key-card_tall_"] [data-testid="stButtonGroup"] button[kind="pillsActive"] {{
    background: {t.accent}; border-color: {t.accent}; color: #fff; }}
[class*="st-key-card_tall_"] [data-testid="stButtonGroup"] button[aria-pressed="true"] *,
[class*="st-key-card_tall_"] [data-testid="stButtonGroup"] button[kind="pillsActive"] * {{ color: #fff; }}
.lock {{ text-align: center; padding: 1.2rem 0 .4rem 0; }}
.lock-ico {{ font-size: 2.4rem; }}
.lock-t {{ font-size: 1.25rem; font-weight: 800; color: {t.text}; margin-top: .3rem; }}
.lock-s {{ color: {t.muted}; font-size: .9rem; margin-top: .2rem; }}
.lock-err {{ color: #dc2626; text-align: center; font-weight: 600; font-size: .9rem; padding-bottom: .6rem; }}
[class*="st-key-card_"] [data-testid="stForm"] {{ padding: 0 1rem .6rem 1rem; }}
[class*="st-key-card_"] .stButton button[kind="primaryFormSubmit"], [class*="st-key-card_"] button[kind="primaryFormSubmit"] {{
    background: {t.accent}; border-color: {t.accent}; font-weight: 700; }}

/* ── Bandeau ── */
.hdr {{ background: linear-gradient(110deg, {t.header_from} 0%, {t.header_to} 100%); color: #fff;
    margin: .9rem 0 1rem 0; padding: .85rem 1.6rem; border-radius: 16px;
    display: flex; justify-content: space-between; align-items: center;
    box-shadow: 0 10px 30px {rgba(t.primary, .25)}; position: relative; overflow: hidden; }}
.hdr::after {{ content: ""; position: absolute; right: -60px; top: -80px; width: 260px; height: 260px;
    border-radius: 50%; background: rgba(255,255,255,.07); }}
.hdr .eyebrow {{ font-size: .72rem; letter-spacing: .16em; text-transform: uppercase; opacity: .7; font-weight: 600; }}
.hdr .ttl {{ font-size: 1.7rem; font-weight: 800; line-height: 1.15; letter-spacing: -.01em; }}
.hdr .cnt {{ text-align: right; min-width: 250px; position: relative; z-index: 1; }}
.hdr .cnt .num {{ font-size: 1.7rem; font-weight: 800; line-height: 1.1; }}
.hdr .cnt .num span {{ font-size: 1.1rem; font-weight: 500; opacity: .7; }}
.hdr .cnt .lbl {{ font-size: .78rem; opacity: .8; }}
.hdr .bar {{ height: 7px; background: rgba(255,255,255,.22); border-radius: 4px; margin-top: .45rem; }}
.hdr .bar i {{ display: block; height: 100%; background: #fff; border-radius: 4px; }}

/* ── Cartes ── */
[class*="st-key-card_"] {{ background: #fff !important; border: 1px solid {t.line} !important;
    border-radius: 16px !important; padding: 1rem 1.1rem .6rem 1.1rem;
    box-shadow: 0 1px 2px rgba(16,24,40,.04), 0 4px 14px {rgba(t.primary, .06)}; }}
[class*="st-key-card_"], [class*="st-key-card_"] [data-testid="stVerticalBlock"] {{ gap: .5rem; }}
.stApp .card-title {{ color: {t.text}; font-size: .98rem !important; font-weight: 700; margin: 0; display: flex;
    align-items: center; gap: .5rem; }}
.card-title::before {{ content: ""; width: 4px; height: 16px; border-radius: 2px; background: {t.accent}; }}
.stApp .card-sub {{ color: {t.muted}; font-size: .78rem !important; margin: .05rem 0 0 .78rem; line-height: 1.3; }}

.kpi {{ background: #fff; border: 1px solid {t.line}; border-radius: 16px; padding: .8rem 1.2rem; height: 96px; box-sizing: border-box;
    display: flex; align-items: center; gap: 1rem;
    box-shadow: 0 1px 2px rgba(16,24,40,.04), 0 4px 14px {rgba(t.primary, .06)}; margin-bottom: 1rem; }}
.kpi .ico {{ width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center;
    background: {t.soft}; color: {t.accent}; font-size: 1.35rem; flex: none; }}
.kpi .label {{ color: {t.muted}; font-size: .82rem; font-weight: 500; }}
.kpi .value {{ color: {t.text}; font-size: 1.65rem; font-weight: 800; line-height: 1.1; }}
.kpi .share {{ white-space: nowrap; margin-left: auto; color: {t.accent}; background: {t.soft}; font-size: .78rem;
    font-weight: 700; padding: 3px 10px; border-radius: 999px; }}

.kpi.top {{ flex-direction: column; align-items: stretch; justify-content: center; gap: .05rem; padding: .4rem 1.1rem; }}
.top-row {{ display: flex; justify-content: space-between; align-items: center; font-size: .86rem; line-height: 1.35; color: {t.text}; }}
.grade {{ display: inline-flex; align-items: center; gap: .4rem; font-weight: 700; color: {t.text}; white-space: nowrap; }}
.grade i {{ font-style: normal; color: #fff; width: 22px; height: 22px; border-radius: 6px; display: grid;
    place-items: center; font-size: .78rem; }}
.grade small {{ color: {t.muted}; font-weight: 500; font-size: .75em; }}
.grade.big {{ font-size: 1.5rem; gap: .6rem; }}
.grade.big i {{ width: 40px; height: 40px; border-radius: 11px; font-size: 1.3rem; }}
.note-box {{ display: flex; justify-content: center; margin: .2rem 0 .7rem 0; }}

/* ── Tableau ── */
.tbl {{ width: 100%; border-collapse: separate; border-spacing: 0; font-size: .88rem; color: #1f2937; }}
.tbl th {{ position: sticky; top: 0; background: {t.primary}; color: #fff; text-align: left;
    padding: 9px 12px; font-weight: 600; font-size: .78rem; letter-spacing: .04em; text-transform: uppercase; z-index: 1; }}
.tbl th:first-child {{ border-top-left-radius: 10px; }} .tbl th:last-child {{ border-top-right-radius: 10px; }}
.tbl td {{ padding: 8px 12px; border-bottom: 1px solid {mix(t.line, "#ffffff", .4)}; vertical-align: middle; }}
.tbl td:first-child {{ font-weight: 600; color: {t.text}; }}
.tbl td:nth-child(2), .tbl td:nth-child(4), .tbl td:nth-child(6), .tbl td:nth-child(7) {{ white-space: nowrap; }}
.tbl tr:nth-child(even) td {{ background: {mix(t.soft, "#ffffff", .45)}; }}
.tbl tr:hover td {{ background: {t.soft}; }}
.dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 7px; }}
.pill {{ display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: .74rem;
    font-weight: 600; margin: 1px 4px 1px 0; white-space: nowrap; }}
.star5 {{ color: {RARETE_COLORS["5 étoiles"]}; letter-spacing: 1px; }}
.star4 {{ color: {RARETE_COLORS["4 étoiles"]}; letter-spacing: 1px; }}

/* Streamlit met une marge négative sous les blocs de texte : on l'annule pour nos blocs */
[class*="st-key-card_"] [data-testid="stMarkdownContainer"]:has(> .notranslate) {{ margin-bottom: 0 !important; }}
[class*="st-key-card_pair_"] {{ height: 455px; min-height: 455px; flex: none; overflow: hidden; }}

/* ── Page Personnage : grille régulière ── */
[class*="st-key-card_cell_"] {{ height: 300px; min-height: 300px; flex: none; overflow: hidden; }}
[class*="st-key-card_cell_"] > div:has(.foot) {{ margin-top: auto; }}
[class*="st-key-card_tall_"] [data-testid="stSelectbox"] {{ margin-top: .45rem; }}
[class*="st-key-card_tall_"] {{ height: calc(600px + 1.1rem); min-height: calc(600px + 1.1rem); flex: none;
    overflow: hidden; }}
[data-testid="stColumn"]:has([class*="st-key-card_tall_"]) > div {{ height: auto !important; }}
.foot {{ height: 36px; display: flex; justify-content: center; align-items: center; margin-bottom: 10px; }}
.foot .pill {{ font-size: .85rem; padding: 4px 16px; }}
.progress-block {{ margin-top: .9rem; text-align: left; }}
.progress-block .lbl {{ display: flex; justify-content: space-between; font-size: .8rem; color: {t.muted}; margin-bottom: .3rem; }}
.progress-block .lbl b {{ color: {t.text}; }}
.pbar {{ height: 8px; background: {t.soft}; border-radius: 4px; overflow: hidden; }}
.pbar i {{ display: block; height: 100%; border-radius: 4px; background: linear-gradient(90deg, {mix(t.accent, "#ffffff", .3)}, {t.accent}); }}
.split {{ display: grid; grid-template-columns: 1fr 1fr; gap: .6rem; margin-top: .7rem; }}
.split div {{ border: 1px solid {t.line}; border-radius: 10px; padding: .45rem .6rem; text-align: center; }}
.split b {{ display: block; color: {t.text}; font-size: 1.05rem; }}
.split span {{ font-size: .72rem; color: {t.muted}; }}

/* ── Page Personnage ── */
.prio {{ text-align: center; }}
.prio .pill {{ font-size: .85rem; padding: 4px 16px; }}
.fiche {{ text-align: center; padding: .3rem 0 0 0; }}
.fiche .avatar {{ width: 64px; height: 64px; border-radius: 50%; margin: .4rem auto .4rem auto;
    display: grid; place-items: center; font-size: 1.9rem; font-weight: 800; color: #fff; }}
.fiche .name {{ font-size: 1.45rem; font-weight: 800; color: {t.text}; }}
.fiche .sub {{ color: {t.muted}; margin: .15rem 0 .7rem 0; font-size: .92rem; }}
.stats {{ display: grid; grid-template-columns: 1fr 1fr; gap: .6rem; margin-top: .3rem; }}
.stats div {{ background: {t.soft}; border-radius: 12px; padding: .55rem; text-align: center; }}
.stats b {{ display: block; font-size: 1.35rem; color: {t.text}; }}
.stats span {{ font-size: .75rem; color: {t.muted}; }}
.todo {{ color: #374151; font-size: .93rem; }}
.todo-top {{ display: flex; justify-content: space-between; align-items: center; font-size: .88rem; }}
.todo-top .pill {{ font-size: .66rem; padding: 1px 7px; margin-left: .3rem; vertical-align: 1px; }}
.todo-lvl {{ color: {t.muted}; white-space: nowrap; }} .todo-lvl b {{ color: {t.text}; }}
.todo-bar {{ height: 5px; background: #fff; border-radius: 3px; margin-top: .35rem; overflow: hidden; }}
.todo-bar i {{ display: block; height: 100%; background: {t.accent}; border-radius: 3px; }}
.todo ul {{ margin: .45rem 0 0 0; padding: 0; list-style: none; }}
.todo li {{ display: block; padding: .4rem .7rem .5rem .7rem;
    margin: .35rem 0; background: {t.soft}; border-radius: 10px; }}
.todo .ok {{ color: #16a34a; font-weight: 600; text-align: center; margin-top: 3.2rem; }}
.todo .none {{ color: {t.muted}; font-weight: 500; text-align: center; margin-top: 3.2rem; }}
[data-testid="stSelectbox"] [data-baseweb="select"] > div {{ border-radius: 10px; border-color: {t.line}; }}
</style>
""",
        unsafe_allow_html=True,
    )


def md(target, body: str, **_kw) -> None:
    """Affiche du HTML protégé de la traduction automatique du navigateur
    (la traduction casse la mise à jour du texte : noms superposés, compteurs figés)."""
    target.markdown(f'<div translate="no" class="notranslate">{body}</div>', unsafe_allow_html=True)


def block_translation() -> None:
    """Déclare la page en français et non traduisible (balise <html> de la page)."""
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


_card_n = 0


def card(size: str = "free"):
    """Carte blanche. size : 'free' (hauteur libre), 'cell' (case de grille), 'tall' (2 cases)."""
    global _card_n
    _card_n += 1
    return st.container(key=f"card_{size}_{_card_n}")


def card_title(text: str, sub: str = "") -> None:
    s = f'<div class="card-sub">{html.escape(sub)}</div>' if sub else ""
    md(st, f'<div class="card-head"><div class="card-title">{html.escape(text)}</div>{s}</div>',
       unsafe_allow_html=True)


def pill(text: str, color: str, solid: bool = False) -> str:
    style = (f"background:{color};color:#fff" if solid
             else f"background:{mix(color, '#ffffff', .85)};color:{mix(color, '#000000', .25)}")
    return f'<span class="pill" style="{style}">{html.escape(text)}</span>'


def grade_badge(note, rang: str, big: bool = False) -> str:
    if pd.isna(note):
        return ""
    c = GRADE_COLORS.get(rang, "#9ca3af")
    cls = "grade big" if big else "grade"
    return (f'<span class="{cls}"><i style="background:{c}">{rang}</i>'
            f'<span>{note:.1f}<small>/10</small></span></span>')


def header(eyebrow: str, title: str, owned: int | None = None, total: int | None = None) -> None:
    right = ""
    if owned is not None and total:
        pct = 100 * owned / total
        right = (f'<div class="cnt"><div class="num">{owned} <span>/ {total}</span></div>'
                 f'<div class="lbl">personnages possédés · {pct:.0f} %</div>'
                 f'<div class="bar"><i style="width:{pct:.1f}%"></i></div></div>')
    md(st, 
        f'<div class="hdr"><div><div class="eyebrow">{html.escape(eyebrow)}</div>'
        f'<div class="ttl">{html.escape(title)}</div></div>{right}</div>',
        unsafe_allow_html=True,
    )


# ───────────────────────────── Graphiques ─────────────────────────────
def _layout(fig: go.Figure, height: int, **kw) -> go.Figure:
    fig.update_layout(height=height, font=dict(family=FONT, color="#374151"),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      hoverlabel=dict(font_family=FONT, bgcolor="#fff"), **kw)
    return fig


def donut(counts: pd.Series, colors: list[str], t: Theme, center: str) -> go.Figure:
    fig = go.Figure(go.Pie(
        labels=[str(k) for k in counts.index], values=counts.values, hole=0.62, sort=False,
        direction="clockwise", marker=dict(colors=colors, line=dict(color="#fff", width=3)),
        textinfo="value", textposition="outside", textfont=dict(color=t.text, size=13),
        hovertemplate="<b>%{label}</b><br>%{value} personnages · %{percent}<extra></extra>",
    ))
    fig.add_annotation(text=f"<b>{int(counts.sum())}</b><br><span style='font-size:11px;color:#6b7280'>{center}</span>",
                       x=0.5, y=0.5, showarrow=False, font=dict(size=24, color=t.text))
    return _layout(fig, 235, margin=dict(l=30, r=10, t=22, b=22),
                   legend=dict(orientation="v", y=0.5, x=1.02, xanchor="left", yanchor="middle",
                               font=dict(size=11), itemwidth=30))


def roles_bar(df: pd.DataFrame, t: Theme) -> go.Figure:
    counts = df["Roles_list"].explode().dropna().value_counts()
    colors = [t.accent if i < 3 else mix(t.accent, "#ffffff", 0.45) for i in range(len(counts))]
    fig = go.Figure(go.Bar(
        x=counts.values, y=counts.index, orientation="h", marker=dict(color=colors, cornerradius=5),
        text=counts.values, textposition="outside", cliponaxis=False,
        textfont=dict(size=12, color=t.text), hovertemplate="%{y} : %{x}<extra></extra>",
    ))
    return _layout(fig, 372, margin=dict(l=5, r=30, t=5, b=5), bargap=0.28,
                   yaxis=dict(autorange="reversed", tickfont=dict(size=12, color="#374151")),
                   xaxis=dict(visible=False))


def gauge(value, lo: float, hi: float, t: Theme, height: int = 200) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=None if pd.isna(value) else float(value),
        number=dict(font=dict(size=42, color=t.text, family=FONT), valueformat=".0f"),
        gauge=dict(
            axis=dict(range=[lo, hi], tickvals=[lo, hi], tickfont=dict(size=11, color="#9ca3af"),
                      ticks=""),
            bar=dict(color=t.accent, thickness=1), bgcolor=t.soft, borderwidth=0,
        ),
    ))
    return _layout(fig, height, margin=dict(l=30, r=30, t=15, b=5))


def plot(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, width="stretch", config=PLOT_CFG, key=key)


# ───────────────────────────── Tableau ─────────────────────────────
def stars(v: str) -> str:
    return f'<span class="star{v[0]}">{"★" * int(v[0])}</span>' if v[:1].isdigit() else html.escape(v)


def elem(v: str) -> str:
    return f'<span class="dot" style="background:{ELEM_COLORS.get(_k(v), "#9ca3af")}"></span>{html.escape(v)}'


def spec_pills(v: str, t: Theme) -> str:
    return "".join(pill(f"{SPEC_ICONS.get(s.strip(), '')} {s.strip()}", t.accent) for s in v.split("/") if s.strip())


def cell(col: str, value, t: Theme) -> str:
    v = "" if pd.isna(value) else str(value)
    if col == "Element":
        return elem(v)
    if col == "Rareté":
        return stars(v)
    if col == "Spécialité":
        return spec_pills(v, t)
    return html.escape(v)


def html_table(df: pd.DataFrame, t: Theme) -> str:
    labels = {"Element": "Élément", "Spécialité": "Spécialité"}
    shown = [c for c in df.columns if c != "Rang"]
    head = "".join(f"<th>{html.escape(labels.get(c, c))}</th>" for c in shown)
    rows = "".join("<tr>" + "".join(
        f"<td>{grade_badge(r[c], r['Rang']) if c == 'Note' else cell(c, r[c], t)}</td>" for c in shown) + "</tr>"
        for _, r in df.iterrows())
    return f'<table class="tbl"><tr>{head}</tr>{rows}</table>'


def _sort_key(col: str, value) -> str:
    """Valeur utilisée pour le tri d'une cellule (nombre ou texte)."""
    if pd.isna(value) or value == "":
        return ""
    if col == "Rareté":
        return str(value)[:1]
    if col == "Note":
        return f"{float(value):.1f}"
    return str(value)


def sortable_table(df: pd.DataFrame, t: Theme, height: int) -> None:
    """Tableau triable : un clic sur un en-tête trie la colonne, un 2e clic inverse l'ordre."""
    labels = {"Element": "Élément"}
    shown = [c for c in df.columns if c != "Rang"]
    numeric = {"Rareté", "Note"}
    head = "".join(
        f'<th data-type="{"num" if c in numeric else "txt"}"'
        f'{" class=asc" if c == "Nom" else ""}>{html.escape(labels.get(c, c))}<span class="arrow"></span></th>'
        for c in shown)
    rows = "".join(
        "<tr>" + "".join(
            f'<td data-v="{html.escape(_sort_key(c, r[c]))}">'
            f'{grade_badge(r[c], r["Rang"]) if c == "Note" else cell(c, r[c], t)}</td>'
            for c in shown) + "</tr>"
        for _, r in df.iterrows())
    zebra = mix(t.soft, "#ffffff", .45)
    doc = f"""<!DOCTYPE html><html lang="fr" translate="no"><head><meta charset="utf-8">
<meta name="google" content="notranslate">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
html, body {{ margin: 0; font-family: {FONT}; background: #fff; }}
.wrap {{ height: {height}px; overflow-y: auto; }}
table {{ width: 100%; border-collapse: separate; border-spacing: 0; font-size: 14px; color: #1f2937; }}
th {{ position: sticky; top: 0; z-index: 1; background: {t.primary}; color: #fff; text-align: left;
    padding: 9px 12px; font-weight: 600; font-size: 12.5px; letter-spacing: .04em; text-transform: uppercase;
    cursor: pointer; user-select: none; white-space: nowrap; }}
th:hover {{ background: {mix(t.primary, t.accent, .3)}; }}
th:first-child {{ border-top-left-radius: 10px; }} th:last-child {{ border-top-right-radius: 10px; }}
th .arrow {{ display: inline-block; width: 12px; margin-left: 4px; opacity: .9; }}
th.asc .arrow::after {{ content: "▲"; font-size: 9px; }}
th.desc .arrow::after {{ content: "▼"; font-size: 9px; }}
td {{ padding: 8px 12px; border-bottom: 1px solid {mix(t.line, "#ffffff", .4)}; vertical-align: middle; }}
td:first-child {{ font-weight: 600; color: {t.text}; }}
td:nth-child(2), td:nth-child(4), td:nth-child(6), td:nth-child(7) {{ white-space: nowrap; }}
tbody tr:nth-child(even) td {{ background: {zebra}; }}
tbody tr:hover td {{ background: {t.soft}; }}
.dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 7px; }}
.pill {{ display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 600;
    margin: 1px 4px 1px 0; white-space: nowrap; }}
.star5 {{ color: {RARETE_COLORS["5 étoiles"]}; letter-spacing: 1px; }}
.star4 {{ color: {RARETE_COLORS["4 étoiles"]}; letter-spacing: 1px; }}
.grade {{ display: inline-flex; align-items: center; gap: 6px; font-weight: 700; color: {t.text}; white-space: nowrap; }}
.grade i {{ font-style: normal; color: #fff; width: 22px; height: 22px; border-radius: 6px; display: grid;
    place-items: center; font-size: 12px; }}
.grade small {{ color: {t.muted}; font-weight: 500; font-size: .75em; }}
</style></head><body><div class="wrap"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>
<script>
const ths = document.querySelectorAll("th");
const tbody = document.querySelector("tbody");
ths.forEach((th, i) => th.addEventListener("click", () => {{
  const num = th.dataset.type === "num";
  // 1er clic : A→Z pour le texte, du plus grand au plus petit pour les chiffres ; 2e clic : inverse
  const dir = th.classList.contains("asc") ? "desc" : th.classList.contains("desc") ? "asc" : (num ? "desc" : "asc");
  ths.forEach(h => h.classList.remove("asc", "desc"));
  th.classList.add(dir);
  const val = tr => tr.children[i].dataset.v;
  const name = tr => tr.children[0].dataset.v;
  const rows = [...tbody.rows].sort((a, b) => {{
    const x = val(a), y = val(b);
    if (x === "" && y !== "") return 1;          // cellules vides toujours en bas
    if (y === "" && x !== "") return -1;
    let c = num ? parseFloat(x) - parseFloat(y) : x.localeCompare(y, "fr", {{sensitivity: "base"}});
    if (dir === "desc") c = -c;
    return c !== 0 ? c : name(a).localeCompare(name(b), "fr");   // égalité : ordre alphabétique
  }});
  rows.forEach(r => tbody.appendChild(r));
}}));
</script></body></html>"""
    if hasattr(st, "iframe"):
        st.iframe(doc, height=height)
    else:
        components.html(doc, height=height)


# ───────────────────────────── Filtres ─────────────────────────────
def reset_filters() -> None:
    for k in FILTER_KEYS:
        st.session_state[k] = []


def sidebar_filters(base: pd.DataFrame) -> pd.DataFrame:
    """Filtres de la page Global. Une sélection vide = « Tout »."""
    sb = st.sidebar
    md(sb, '<div class="side-sec">Filtres</div>', unsafe_allow_html=True)
    sel_rarete = sb.multiselect("Raretés", sorted(base["Rareté"].unique(), reverse=True),
                                placeholder="Tout", key="f_rarete")
    sel_elem = sb.multiselect("Éléments", sorted(base["Element"].unique()), placeholder="Tout", key="f_elem")
    sel_arme = sb.multiselect("Armes", sorted(base["Arme"].unique()), placeholder="Tout", key="f_arme")
    sel_role = sb.multiselect("Rôles", sorted(base["Roles_list"].explode().dropna().unique()),
                              placeholder="Tout", key="f_role")
    sel_spec = sb.multiselect("Spécialités", data.SPECIALITES, placeholder="Tout", key="f_spec")
    sel_const = []
    if "Constellation" in base.columns:  # profils joueurs uniquement
        sel_const = sb.multiselect("Constellations", [f"C{i}" for i in range(7)], placeholder="Tout",
                                   key="f_const")
    sb.button("Réinitialiser les filtres", on_click=reset_filters)

    mask = pd.Series(True, index=base.index)
    if sel_rarete: mask &= base["Rareté"].isin(sel_rarete)
    if sel_elem: mask &= base["Element"].isin(sel_elem)
    if sel_arme: mask &= base["Arme"].isin(sel_arme)
    if sel_role: mask &= base["Roles_list"].apply(lambda rs: any(r in sel_role for r in rs))
    if sel_spec: mask &= base["Spécialité"].apply(lambda s: any(x in s for x in sel_spec))
    st.session_state["_const_filter"] = {int(c[1]) for c in sel_const}
    return base[mask]


# ───────────────────────────── Pages ─────────────────────────────
def page_global(profile: str, df_all: pd.DataFrame, t: Theme) -> None:
    filtered = sidebar_filters(df_all)
    owned = filtered[filtered["Possédé"]]
    wanted = st.session_state.get("_const_filter") if profile != "Global" else None
    if wanted:  # constellations : ne concerne que les personnages possédés
        owned = owned[owned["Constellation"].isin(wanted)]
    is_player = profile != "Global"
    header("Vue globale" if is_player else "Base de données", profile if is_player else "Tous les personnages",
           len(owned), len(filtered))

    # KPI spécialités (+ top 3 pour les joueurs)
    kcols = st.columns([1, 1, 1, 1.35] if is_player else 3)
    for col, spec in zip(kcols, data.SPECIALITES):
        n_owned = int((owned[spec].astype(str).str.lower() == "oui").sum())
        n_total = int((filtered[spec].astype(str).str.lower() == "oui").sum())
        share = f'<span class="share">{n_owned} / {n_total}</span>' if is_player and n_total else ""
        md(col, 
            f'<div class="kpi"><div class="ico">{SPEC_ICONS[spec]}</div>'
            f'<div><div class="label">{SPEC_LABELS[spec]}</div><div class="value">{n_owned}</div></div>{share}</div>',
            unsafe_allow_html=True)
    if is_player:
        top = owned.dropna(subset=["Note"]).sort_values(["Note", "Constellation", "Nom"],
                                                         ascending=[False, False, True]).head(3)
        medals = ["🥇", "🥈", "🥉"]
        items = "".join(
            f'<div class="top-row"><span>{medals[i]} <b>{html.escape(r["Nom"])}</b></span>'
            f'{grade_badge(r["Note"], r["Rang"])}</div>'
            for i, (_, r) in enumerate(top.iterrows()))
        md(kcols[3], f'<div class="kpi top"><div class="label">Top 3 personnages</div>'
                          f'{items or "<div class=label>Aucun</div>"}</div>', unsafe_allow_html=True)

    # Donuts
    elem_c = owned["Element"].value_counts()
    rar_c = owned["Rareté"].value_counts().reindex(["5 étoiles", "4 étoiles"]).dropna().astype(int)
    arm_c = owned["Arme"].value_counts()
    charts = [("Éléments", elem_c, [ELEM_COLORS.get(_k(k), t.accent) for k in elem_c.index], "persos")]
    if is_player:
        cons = owned["Constellation"].dropna().astype(int).value_counts().reindex(range(7), fill_value=0)
        cons = cons[cons > 0]
        cons.index = [f"C{i}" for i in cons.index]
        ramp = t.ramp(7)
        charts.append(("Constellations", cons, [ramp[int(i[1])] for i in cons.index], "persos"))
    charts += [("Raretés", rar_c, [RARETE_COLORS.get(k, t.accent) for k in rar_c.index], "persos"),
               ("Armes", arm_c, t.palette, "persos")]
    for col, (title, counts, colors, center) in zip(st.columns(len(charts)), charts):
        with col, card():
            card_title(title)
            if counts.empty:
                st.caption("Aucune donnée")
            else:
                plot(donut(counts, colors, t, center), f"donut_{title}")

    left, right = st.columns([1, 2])
    with left, card("pair"):
        card_title("Rôles", "Un personnage compte dans chacun de ses rôles")
        plot(roles_bar(owned, t), "roles")
    with right, card("pair"):
        card_title("Détails", f"{len(owned)} personnages · clic sur un en-tête pour trier")
        cols = ["Nom", "Element", "Rôles", "Arme", "Spécialité", "Rareté"] + (["Note"] if is_player else [])
        table = owned.sort_values("Nom")[cols + (["Rang"] if is_player else [])]
        sortable_table(table, t, height=372)


TARGETS = {"Prioritaire": 10, "Secondaire": 9, "Optionel": 6}
PRIO_ORDER = {"Prioritaire": 0, "Secondaire": 2, "Optionel": 3}


def goals_progress(row, talents) -> tuple[int, int, float]:
    """(objectifs atteints, nombre d'objectifs, progression moyenne en %)."""
    goals = [(row["Niveau"], 90)]
    goals += [(row[lvl], TARGETS[str(row[p])]) for _, lvl, p in talents if str(row[p]) in TARGETS]
    ratios = [min(max(((1 if pd.isna(c) else c) - 1) / (g - 1), 0), 1) for c, g in goals]
    return sum(r >= 1 for r in ratios), len(ratios), 100 * sum(ratios) / len(ratios)


def todo_list(row, talents) -> str:
    """Liste des objectifs non atteints : niveau du perso (90) + talents selon leur priorité."""
    items = []  # (ordre, libellé, badge, actuel, cible)
    if pd.notna(row["Niveau"]) and row["Niveau"] < 90:
        items.append((1, "Niveau", "#6b7280", int(row["Niveau"]), 90))
    for title, lvl_col, prio_col in talents:
        prio = str(row[prio_col])
        target = TARGETS.get(prio)
        lvl = 1 if pd.isna(row[lvl_col]) else int(row[lvl_col])
        if target and lvl < target:
            items.append((PRIO_ORDER[prio], title, PRIORITY_COLORS[prio], lvl, target))
    if not items:
        return '<div class="ok">✓ Tous les objectifs sont atteints</div>'
    rows = ""
    for _, label, color, cur, target in sorted(items, key=lambda x: x[0]):
        lo = 1
        pct = 100 * (cur - lo) / (target - lo) if target > lo else 100
        rows += (f'<li style="border-left:4px solid {color}"><div class="todo-top"><b>{html.escape(label)}</b>'
                 f'<span class="todo-lvl">{cur} → <b>{target}</b></span></div>'
                 f'<div class="todo-bar"><i style="width:{max(pct, 3):.0f}%;background:{color}"></i></div></li>')
    return f"<ul>{rows}</ul>"


def page_character(profile: str, df_all: pd.DataFrame, t: Theme) -> None:
    owned = df_all[df_all["Possédé"]].sort_values("Nom").reset_index(drop=True)
    header("Fiche personnage", profile)
    if owned.empty:
        st.info("Aucun personnage possédé.")
        return

    talents = [("Attaque", "Niv.Attaque", "Attaque"), ("Compétence", "Niv.Compétence", "Compétence"),
               ("Déchaînement", "Niv.Déchaînement", "Déchaînement")]
    left, right = st.columns([1, 3])
    with left:
        with card("tall"):
            card_title("Personnage")
            cons_sel = st.pills("Constellations", [f"C{i}" for i in range(7)], selection_mode="multi",
                                key="perso_const", label_visibility="collapsed")
            pool = owned
            if cons_sel:
                pool = owned[owned["Constellation"].isin({int(c[1]) for c in cons_sel})]
            if pool.empty:
                md(st, '<div class="empty-list">Aucun personnage avec ces constellations.</div>',
                   unsafe_allow_html=True)
                pool = owned
            cons_of = dict(zip(pool["Nom"], pool["Constellation"]))
            name = st.selectbox("Personnage", pool["Nom"], label_visibility="collapsed",
                                format_func=lambda n: f"{n}  ·  C{int(cons_of[n])}" if pd.notna(cons_of[n]) else n)
            row = owned[owned["Nom"] == name].iloc[0]
            ecol = ELEM_COLORS.get(_k(row["Element"]), t.accent)
            roles = "".join(pill(r, t.primary) for r in row["Roles_list"])
            spec = spec_pills(row["Spécialité"], t) if row["Spécialité"] else ""
            lvl = "–" if pd.isna(row["Niveau"]) else int(row["Niveau"])
            con = "–" if pd.isna(row["Constellation"]) else f"C{int(row['Constellation'])}"
            lvl_pts, tal_pts = data.note_parts(row)
            done, total, progress = goals_progress(row, talents)
            md(st,
                f'<div class="fiche"><div class="avatar" style="background:linear-gradient(135deg,{ecol},'
                f'{mix(ecol, "#000000", .25)})">{html.escape(row["Nom"][:1])}</div>'
                f'<div class="name">{html.escape(row["Nom"])}</div>'
                f'<div class="note-box">{grade_badge(row["Note"], row["Rang"], big=True)}</div>'
                f'<div class="sub">{elem(row["Element"])} · {html.escape(str(row["Arme"]))} · {stars(str(row["Rareté"]))}</div>'
                f'<div>{roles}{spec}</div>'
                f'<div class="stats"><div><b>{lvl}</b><span>Niveau</span></div>'
                f'<div><b>{con}</b><span>Constellation</span></div></div>'
                f'<div class="progress-block"><div class="lbl"><span>Progression des objectifs</span>'
                f'<b>{done} / {total} atteints</b></div><div class="pbar"><i style="width:{progress:.0f}%"></i></div></div>'
                f'<div class="split"><div><b>{lvl_pts:.1f}<small> / 3</small></b><span>Note niveau</span></div>'
                f'<div><b>{tal_pts:.1f}<small> / 7</small></b><span>Note talents</span></div></div></div>',
                unsafe_allow_html=True,
            )

    with right:
        for col, (title, lvl_col, prio_col) in zip(st.columns(3), talents):
            prio = str(row[prio_col])
            target = TARGETS.get(prio)
            with col, card("cell"):
                card_title(title, f"Talent · objectif {target}" if target else "Talent · pas d'objectif")
                plot(gauge(row[lvl_col], 1, 10, t, height=160), f"g_{title}")
                md(st, f'<div class="foot">{pill(PRIORITY_LABELS.get(prio, prio), PRIORITY_COLORS.get(prio, "#9ca3af"), solid=True)}</div>',
                   unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3)
        with c1, card("cell"):
            card_title("Constellations", "De C0 à C6")
            plot(gauge(row["Constellation"], 0, 6, t, height=160), "g_const")
            md(st, f'<div class="foot">{pill(con, t.accent)}</div>', unsafe_allow_html=True)
        with c2, card("cell"):
            card_title("Niveau", "Objectif 90")
            plot(gauge(row["Niveau"], 1, 90, t, height=160), "g_level")
            lv_ok = pd.notna(row["Niveau"]) and row["Niveau"] >= 90
            md(st, f'<div class="foot">{pill("Niveau max ✓" if lv_ok else f"Encore {90 - int(row["Niveau"])} niveaux", "#16a34a" if lv_ok else t.accent)}</div>',
               unsafe_allow_html=True)
        with c3, card("cell"):
            card_title("À améliorer", "Couleur = priorité du talent")
            md(st, f'<div class="todo">{todo_list(row, talents)}</div>', unsafe_allow_html=True)


# ───────────────────────────── Connexion ─────────────────────────────
def access_codes() -> dict[str, str]:
    """Codes définis dans les secrets, section [codes] (profil -> code, + 'admin')."""
    codes = data._secrets().get("codes", {}) or {}
    return {str(k): str(v) for k, v in dict(codes).items() if str(v).strip()}


def try_login(codes: dict[str, str]) -> None:
    """Connexion par nom de profil + code (nom insensible aux accents et majuscules)."""
    name = _k(st.session_state.get("login_name", ""))
    code = str(st.session_state.get("login_code", "")).strip()
    match = next((p for p in codes if _k(p) == name), None)
    if match and code and hmac.compare_digest(code, codes[match]):
        st.session_state.update(user=match, login_error="",
                                profile="Global" if match == "admin" else match, page="Global")
    else:
        st.session_state["login_error"] = "Profil ou code incorrect."  # message volontairement vague
    st.session_state.update(login_name="", login_code="")


def logout() -> None:
    st.session_state.update(user=None, profile="Global", page="Global")


def sidebar_account(sb, players: list[str], codes: dict[str, str]) -> list[str]:
    """Zone de connexion de la barre latérale. Renvoie les profils accessibles."""
    user = st.session_state.get("user")
    allowed = ["Global"] + (players if user == "admin" else [user] if user in players else [])
    md(sb, '<div class="side-sec">Profil</div>', unsafe_allow_html=True)
    if not user:
        with sb.form("login", border=False):
            st.text_input("Profil", key="login_name", placeholder="Nom du profil",
                          label_visibility="collapsed")
            st.text_input("Code", key="login_code", type="password", placeholder="Code d'accès",
                          label_visibility="collapsed")
            st.form_submit_button("Se connecter", type="primary", width="stretch",
                                  on_click=try_login, args=(codes,))
        if st.session_state.get("login_error"):
            md(sb, f'<div class="login-err">{st.session_state["login_error"]}</div>',
               unsafe_allow_html=True)
        md(sb, '<div class="login-hint">Sans connexion : vue Global uniquement.</div>',
           unsafe_allow_html=True)
    else:
        who = "Administrateur" if user == "admin" else user
        md(sb, f'<div class="who">👤 Connecté : <b>{html.escape(who)}</b></div>', unsafe_allow_html=True)
        sb.selectbox("Profil", allowed, label_visibility="collapsed", key="profile")
    return allowed


# ───────────────────────────── Main ─────────────────────────────
def main() -> None:
    global _card_n
    _card_n = 0
    try:
        all_data = get_data()
    except Exception as exc:  # noqa: BLE001
        st.error(f"Impossible de charger les données : {exc}")
        st.stop()

    codes = access_codes()
    players = [p for p in all_data if p != "Global"]
    secure = bool(codes)  # sans section [codes] dans les secrets : accès libre à tous les profils
    if secure:
        user = st.session_state.get("user")
        allowed = ["Global"] + (players if user == "admin" else [user] if user in players else [])
        if st.session_state.get("profile") not in allowed:
            st.session_state["profile"] = "Global"
    profile = st.session_state.get("profile", "Global")
    themes = build_themes(players, dict(data._secrets().get("themes", {}) or {}))
    t = themes.get(profile, themes["Global"])
    inject_css(t)

    sb = st.sidebar
    env = str(data._secrets().get("environment", "")).strip()
    if env:  # défini seulement dans les secrets du dossier de test
        md(sb, f'<div class="env-badge">⚠ {html.escape(env.upper())}</div>',
           unsafe_allow_html=True)
    md(sb, '<div class="side-brand"><div class="logo">✦</div><div><b>Genshin Dashboard</b>'
                '<small>Suivi de collection</small></div></div>', unsafe_allow_html=True)
    if secure:
        sidebar_account(sb, players, codes)
    else:
        md(sb, '<div class="side-sec">Profil</div>', unsafe_allow_html=True)
        sb.selectbox("Profil", list(all_data), label_visibility="collapsed", key="profile")
    st.session_state.setdefault("page", "Global")
    page = "Global"
    if profile != "Global":
        page = st.session_state["page"]
        md(sb, '<div class="side-sec">Page</div>', unsafe_allow_html=True)
        target = "Personnage" if page == "Global" else "Global"
        label = "Fiche personnage  →" if target == "Personnage" else "←  Vue globale"
        sb.button(label, key="switch_page", type="primary", width="stretch",
                  on_click=lambda: st.session_state.update(page=target))
    sb.divider()
    if sb.button("↻  Actualiser", width="stretch"):
        _load.clear()
        st.rerun()
    if secure and st.session_state.get("user"):
        sb.button("⎋  Se déconnecter", width="stretch", on_click=logout)

    block_translation()
    with st.container(key=f"view_{profile}_{page}"):  # remontage propre à chaque changement
        if page == "Global":
            page_global(profile, all_data[profile], t)
        else:
            page_character(profile, all_data[profile], t)


main()
