"""Règles de connexion par nom de profil + code (sans dépendance à l'affichage)."""
from __future__ import annotations

import hmac

from noyau.texte import cle

ADMIN = "admin"


def verifier(nom: str, code: str, codes: dict[str, str]) -> str | None:
    """Profil correspondant si le code est bon, sinon None.

    Le nom est insensible aux accents et aux majuscules (« helene » = « Hélène »).
    La comparaison du code se fait à temps constant.
    """
    code = str(code).strip()
    profil = next((p for p in codes if cle(p) == cle(nom)), None)
    if profil and code and hmac.compare_digest(code, codes[profil]):
        return profil
    return None


def profils_autorises(utilisateur: str | None, joueurs: list[str]) -> list[str]:
    """Profils visibles : Global pour tous, son propre profil, ou tous pour l'admin."""
    if utilisateur == ADMIN:
        return ["Global", *joueurs]
    return ["Global", *([utilisateur] if utilisateur in joueurs else [])]
