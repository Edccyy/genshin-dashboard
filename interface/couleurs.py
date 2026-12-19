"""Thèmes de couleurs : une couleur principale (foncée) + une couleur d'accent par profil.

Toutes les autres teintes (fonds, dégradés, palettes des graphiques) en sont dérivées,
ce qui garantit un rendu cohérent. Pour changer l'ambiance d'un joueur, il suffit de
renseigner ses deux couleurs dans les secrets (section [themes]).

Contient aussi les couleurs fixes : éléments, raretés, priorités des talents, rangs.
"""
from __future__ import annotations

from dataclasses import dataclass

from noyau.texte import cle


def _rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1: str, c2: str, t: float) -> str:
    """Mélange c1 -> c2 (t = 0 : c1, t = 1 : c2)."""
    a, b = _rgb(c1), _rgb(c2)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def rgba(hex_color: str, alpha: float) -> str:
    r, g, b = _rgb(hex_color)
    return f"rgba({r},{g},{b},{alpha})"


@dataclass(frozen=True)
class Theme:
    primary: str   # foncé : barre latérale, en-têtes de tableau
    accent: str    # vif : barres, jauges, chiffres clés

    @property
    def header_from(self) -> str: return self.primary
    @property
    def header_to(self) -> str: return mix(self.primary, self.accent, 0.55)
    @property
    def bg(self) -> str: return mix(self.accent, "#ffffff", 0.95)
    @property
    def soft(self) -> str: return mix(self.accent, "#ffffff", 0.90)
    @property
    def line(self) -> str: return mix(self.primary, "#ffffff", 0.86)
    @property
    def text(self) -> str: return mix(self.primary, "#111827", 0.35)
    @property
    def muted(self) -> str: return "#6b7280"

    def ramp(self, n: int) -> list[str]:
        """n teintes de l'accent, du plus clair au plus foncé (échelles ordonnées)."""
        if n <= 1:
            return [self.accent]
        stops = [mix(self.accent, "#ffffff", 0.78), self.accent, mix(self.primary, "#000000", 0.15)]
        out = []
        for i in range(n):
            x = i / (n - 1) * 2
            j = min(int(x), 1)
            out.append(mix(stops[j], stops[j + 1], x - j))
        return out

    @property
    def palette(self) -> list[str]:
        """5 couleurs catégorielles bien distinctes, dans la famille du thème."""
        return [self.primary, self.accent, mix(self.accent, "#ffffff", 0.55),
                mix(self.primary, self.accent, 0.5), mix(self.primary, "#ffffff", 0.7)]


GLOBAL_THEME = Theme(primary="#1e293b", accent="#6366f1")   # ardoise + indigo

# Thèmes attribués aux joueurs dans l'ordre des onglets du Sheet (aucun nom ici).
DEFAULT_PLAYER_THEMES = [
    Theme(primary="#3b2a8c", accent="#8b5cf6"),   # violet
    Theme(primary="#1e2a6b", accent="#e0457b"),   # bleu nuit + framboise
    Theme(primary="#7c2d12", accent="#f08a24"),   # terre cuite + ambre
    Theme(primary="#6b1022", accent="#e5485f"),   # bordeaux + rose corail
    Theme(primary="#064e3b", accent="#10b981"),   # vert sapin + émeraude
    Theme(primary="#0c4a6e", accent="#0ea5e9"),   # bleu océan + ciel
]


def build_themes(players: list[str], overrides: dict | None = None) -> dict[str, Theme]:
    """Thème de chaque profil. Couleurs personnalisables dans les secrets :

        [themes]
        "NomDuJoueur" = { primary = "#1e2a6b", accent = "#e0457b" }
    """
    overrides = overrides or {}
    themes = {"Global": GLOBAL_THEME}
    for i, name in enumerate(players):
        o = overrides.get(name)
        themes[name] = (Theme(primary=o["primary"], accent=o["accent"]) if o
                        else DEFAULT_PLAYER_THEMES[i % len(DEFAULT_PLAYER_THEMES)])
    return themes


# Couleurs proches de celles du jeu, adoucies pour l'écran
ELEMENT_COLORS = {
    "Pyro": "#ef7a35", "Hydro": "#3fa9f5", "Anémo": "#4fc6a5", "Elecro": "#a77fd6",
    "Dendro": "#8cc63f", "Cryo": "#8fd3e8", "Géo": "#f2b53a",
}
RARETE_COLORS = {"5 étoiles": "#e9a23b", "4 étoiles": "#9b7fd4"}

PRIORITY_COLORS = {
    "N/A": "#9ca3af", "Optionel": "#60a5fa", "Secondaire": "#f59e0b", "Prioritaire": "#16a34a",
}
PRIORITY_LABELS = {"N/A": "Inutile", "Optionel": "Optionnel", "Secondaire": "Secondaire",
                   "Prioritaire": "Prioritaire"}
RANG_COLORS = {"S": "#e9a23b", "A": "#16a34a", "B": "#3b82f6", "C": "#f97316", "D": "#ef4444"}
GRIS = "#9ca3af"


def couleur_element(element: str, defaut: str = GRIS) -> str:
    """Couleur d'un élément, malgré les variantes d'écriture (« Elecro », « Électro »…)."""
    return _COULEURS_ELEMENTS.get(cle(element), defaut)


_COULEURS_ELEMENTS = {cle(k): v for k, v in ELEMENT_COLORS.items()}
_COULEURS_ELEMENTS["electro"] = _COULEURS_ELEMENTS["elecro"]
