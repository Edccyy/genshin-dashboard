"""Génère un classeur de démonstration avec des joueurs fictifs.

Reprend l'onglet « Perso » (données publiques du jeu) d'un classeur existant et crée
des onglets joueurs aux progressions aléatoires mais réalistes : les talents
« Prioritaire » sont plus montés, les 4★ ont plus de constellations, etc.

Utilisation :
    python scripts/generate_demo.py chemin/vers/classeur_source.xlsx Genshin_Demo.xlsx
"""
import random
import sys

import openpyxl
from openpyxl.styles import Font

PLAYERS = [  # (nom fictif, taux de possession, profil de joueur)
    ("Camille", 0.92, "vétéran"),
    ("Hugo", 0.74, "régulier"),
    ("Léa", 0.52, "régulier"),
    ("Yanis", 0.33, "débutant"),
]
TALENT_RANGE = {"Prioritaire": (7, 10), "Secondaire": (5, 9), "Optionel": (1, 7), "N/A": (1, 3)}
INVEST_CURVE = {"vétéran": 0.6, "régulier": 1.2, "débutant": 2.2}  # exposant : plus grand = moins investi
HEADERS = ["Possédé", "Perso", "Niveau", "Niv.Attaque", "Niv.Compétence", "Niv.Déchaînement", "Constelation"]


def main(src: str, dst: str, seed: int = 2026) -> None:
    random.seed(seed)
    perso = openpyxl.load_workbook(src)["Perso"]
    header = [c.value for c in perso[2]]
    rows = [r for r in perso.iter_rows(min_row=3, values_only=True) if r[1]]

    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    ws = wb.create_sheet("Perso")
    for col, value in enumerate(header, 1):
        ws.cell(2, col, value)
    for i, row in enumerate(rows, 3):
        for col, value in enumerate(row, 1):
            ws.cell(i, col, value)

    for name, rate, kind in PLAYERS:
        sheet = wb.create_sheet(name)
        for col, value in enumerate(HEADERS, 2):
            sheet.cell(2, col, value)
        for i, row in enumerate(rows, 3):
            nom, rarete = row[1], row[2]
            owned = random.random() < (rate * 1.15 if rarete == "4 étoiles" else rate * 0.9)
            sheet.cell(i, 2, "Oui" if owned else "Non")
            sheet.cell(i, 3, nom)
            if not owned:
                continue
            invest = random.random() ** INVEST_CURVE[kind]
            level = (random.choice([20, 40, 50, 60, 70, 80, 90]) if invest < 0.35
                     else random.choice([70, 80, 90, 90, 90]))
            sheet.cell(i, 4, level)
            for col, prio_idx in ((5, 6), (6, 7), (7, 8)):
                lo, hi = TALENT_RANGE.get(row[prio_idx] or "N/A", (1, 3))
                value = 1 if invest < 0.2 else round(lo + (hi - lo) * min(1, invest * random.uniform(.8, 1.25)))
                sheet.cell(i, col, max(1, min(10, value)))
            rate_c = 1.2 if rarete == "4 étoiles" else 3.0
            sheet.cell(i, 8, min(6, int(random.expovariate(rate_c) * (2 if kind == "vétéran" else 1))))

    for sheet in wb.worksheets:
        for cell in sheet[2]:
            if cell.value:
                cell.font = Font(bold=True)
    wb.save(dst)
    print(f"Classeur de démonstration écrit : {dst}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage : python scripts/generate_demo.py source.xlsx sortie.xlsx")
    main(sys.argv[1], sys.argv[2])
