"""Note des personnages et objectifs de progression (fonctions pures, testables).

Note sur 10 = 30 % niveau + 70 % talents pondérés par leur priorité.
Les échelles du jeu commencent à 1 (niveau 1 → 90, talent 1 → 10) : on retranche 1
pour que le minimum du jeu vaille 0 point et le maximum la note complète.
"""
from __future__ import annotations

import pandas as pd

# Talents : (nom = colonne de priorité dans « Perso », colonne de niveau dans l'onglet joueur)
TALENTS = [("Attaque", "Niv.Attaque"), ("Compétence", "Niv.Compétence"),
           ("Déchaînement", "Niv.Déchaînement")]

POIDS_PRIORITE = {"Prioritaire": 3, "Secondaire": 2, "Optionel": 1, "Optionnel": 1, "N/A": 0}
POIDS_NIVEAU = 0.30       # part du niveau dans la note
POIDS_TALENTS = 0.70      # part des talents dans la note

NIVEAU_MAX = 90
OBJECTIFS_TALENT = {"Prioritaire": 10, "Secondaire": 9, "Optionel": 6}   # niveau visé selon la priorité
ORDRE_OBJECTIFS = {"Prioritaire": 0, "Niveau": 1, "Secondaire": 2, "Optionel": 3}


def _ratio(valeur, minimum: float, maximum: float) -> float:
    """Position de valeur entre minimum et maximum, bornée à [0, 1]."""
    return min(max((valeur - minimum) / (maximum - minimum), 0), 1)


def _niveau_et_talents(perso) -> tuple[float, float]:
    """(part du niveau, part des talents), chacune entre 0 et 1."""
    niveau = _ratio(perso["Niveau"], 1, NIVEAU_MAX) if pd.notna(perso["Niveau"]) else 0.0
    somme = poids_total = 0.0
    for priorite_col, niveau_col in TALENTS:
        poids = POIDS_PRIORITE.get(str(perso[priorite_col]), 0)
        talent = 1 if pd.isna(perso[niveau_col]) else perso[niveau_col]
        somme += poids * _ratio(talent, 1, 10)
        poids_total += poids
    talents = somme / poids_total if poids_total else 1.0   # aucun talent utile : rien à monter
    return niveau, talents


def detail_note(perso) -> tuple[float, float]:
    """(points de niveau sur 3, points de talents sur 7) qui composent la note sur 10."""
    niveau, talents = _niveau_et_talents(perso)
    return 10 * POIDS_NIVEAU * niveau, 10 * POIDS_TALENTS * talents


def note(perso) -> float:
    """Note sur 10, arrondie au dixième ; NaN si le personnage n'est pas possédé."""
    if not perso["Possédé"] or pd.isna(perso["Niveau"]):
        return float("nan")
    niveau, talents = _niveau_et_talents(perso)
    return round(10 * (POIDS_NIVEAU * niveau + POIDS_TALENTS * talents), 1)


def rang(valeur: float) -> str:
    """Rang S à D correspondant à une note."""
    if pd.isna(valeur):
        return ""
    return ("S" if valeur >= 9 else "A" if valeur >= 7.5 else "B" if valeur >= 6
            else "C" if valeur >= 4 else "D")


def objectifs(perso) -> list[dict]:
    """Tous les objectifs du personnage : niveau 90 + talents ayant une priorité utile."""
    liste = [{"nom": "Niveau", "priorite": "Niveau", "actuel": perso["Niveau"], "cible": NIVEAU_MAX}]
    for priorite_col, niveau_col in TALENTS:
        priorite = str(perso[priorite_col])
        if priorite in OBJECTIFS_TALENT:
            liste.append({"nom": priorite_col, "priorite": priorite, "actuel": perso[niveau_col],
                          "cible": OBJECTIFS_TALENT[priorite]})
    return liste


def progression(perso) -> tuple[int, int, float]:
    """(objectifs atteints, nombre d'objectifs, progression moyenne en %)."""
    ratios = [_ratio(1 if pd.isna(o["actuel"]) else o["actuel"], 1, o["cible"]) for o in objectifs(perso)]
    return sum(r >= 1 for r in ratios), len(ratios), 100 * sum(ratios) / len(ratios)


def objectifs_restants(perso) -> list[dict]:
    """Objectifs non atteints, du plus important au moins important."""
    restants = []
    for o in objectifs(perso):
        if o["priorite"] == "Niveau" and pd.isna(o["actuel"]):
            continue
        actuel = 1 if pd.isna(o["actuel"]) else int(o["actuel"])
        if actuel < o["cible"]:
            restants.append({**o, "actuel": actuel})
    return sorted(restants, key=lambda o: ORDRE_OBJECTIFS[o["priorite"]])
