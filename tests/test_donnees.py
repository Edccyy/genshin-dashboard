"""Tests du nettoyage des données et de la détection des joueurs."""
import pandas as pd

from interface.couleurs import couleur_element
from noyau import donnees
from noyau.texte import cle, cle_colonne

REFERENTIEL = pd.DataFrame({
    "Nom": ["Aino", "Diluc"], "Rareté": ["4 étoiles", "5 étoiles"], "Element": ["Hydro", "Pyro"],
    "Arme": ["Claymore", "Claymore"], "Rôles": ["Support", "MDPS / Sub - DPS"],
    "Attaque": ["N/A", "Prioritaire"], "Compétence": ["Optionel", "Secondaire"],
    "Déchaînement": ["Optionel", "Secondaire"],
    "Stellar": ["Non", "Non"], "Lunar": ["Oui", "Non"], "Hexe": ["Non", "Non"],
})
JOUEUR = pd.DataFrame({
    "Possédé": ["Oui", "Non"], "Perso": ["Aino", "Diluc"], "Niveau": [90, None],
    "Niv.Attaque": [2, None], "Niv.Compétence": [6, None], "Niv.Déchaînement": [8, None],
    "Constelation": [6, None],
})


def test_cles_de_texte():
    assert cle(" Électro ") == "electro"
    assert cle_colonne("Niv.Déchaînement") == "nivdechainement"


def test_colonnes_reconnues_malgre_les_variantes():
    brut = pd.DataFrame(columns=["Unnamed: 0", "niv attaque", "CONSTELATION", "Possédé"])
    df = donnees.renommer_colonnes(brut, donnees.COLONNES_JOUEUR)
    assert list(df.columns) == ["Niv.Attaque", "Constellation", "Possédé"]


def test_detection_des_onglets_joueurs():
    onglets = {"Perso": REFERENTIEL, "Joueur1": JOUEUR, "Armes": pd.DataFrame({"Nom": []})}
    assert donnees.onglets_joueurs(onglets) == ["Joueur1"]


def test_assemblage():
    profils = donnees.assembler({"Perso": REFERENTIEL, "Joueur1": JOUEUR})
    assert list(profils) == ["Global", "Joueur1"]
    joueur = profils["Joueur1"].set_index("Nom")
    assert joueur.loc["Aino", "Possédé"] and not joueur.loc["Diluc", "Possédé"]
    assert joueur.loc["Aino", "Spécialité"] == "Lunar"
    assert joueur.loc["Diluc", "Roles_list"] == ["MDPS", "Sub - DPS"]
    assert joueur.loc["Aino", "Rang"] in {"S", "A", "B", "C", "D"}
    assert pd.isna(joueur.loc["Diluc", "Note"])


def test_couleur_des_elements_malgre_l_orthographe():
    assert couleur_element("Elecro") == couleur_element("Électro")
    assert couleur_element("Inconnu") == "#9ca3af"


def test_adresse_photo():
    assert donnees.adresse_photo(" https://exemple.fr/a.webp ") == "https://exemple.fr/a.webp"
    assert donnees.adresse_photo("javascript:alert(1)") == ""
    assert donnees.adresse_photo(float("nan")) == ""
    assert donnees.adresse_photo("") == ""


def test_colonne_photo_absente():
    profils = donnees.assembler({"Perso": REFERENTIEL, "Joueur1": JOUEUR})
    assert (profils["Global"]["Photo"] == "").all()
