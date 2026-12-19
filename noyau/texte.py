"""Normalisation de texte, pour comparer des libellés malgré les accents et la casse."""
from __future__ import annotations

import unicodedata


def sans_accents(texte) -> str:
    return unicodedata.normalize("NFKD", str(texte)).encode("ascii", "ignore").decode()


def cle(texte) -> str:
    """Clé de comparaison : 'Électro ' -> 'electro'."""
    return sans_accents(texte).lower().strip()


def cle_colonne(texte) -> str:
    """Clé d'un nom de colonne, sans ponctuation : 'Niv.Déchaînement' -> 'nivdechainement'."""
    return "".join(ch for ch in sans_accents(texte).lower() if ch.isalnum())
