"""Tests du calcul des notes, des rangs et des objectifs."""
import math

import pytest

from noyau import notation


def perso(niveau=90, attaque=10, competence=10, dechainement=10,
          prio=("Prioritaire", "Secondaire", "Optionel"), possede=True):
    """Personnage de test : niveaux et priorités des trois talents."""
    return {"Possédé": possede, "Niveau": niveau,
            "Attaque": prio[0], "Compétence": prio[1], "Déchaînement": prio[2],
            "Niv.Attaque": attaque, "Niv.Compétence": competence, "Niv.Déchaînement": dechainement}


class TestNote:
    def test_tout_au_maximum_vaut_10(self):
        assert notation.note(perso()) == 10.0

    def test_rien_de_monte_vaut_0(self):
        assert notation.note(perso(niveau=1, attaque=1, competence=1, dechainement=1)) == 0.0

    def test_niveau_seul_au_maximum_vaut_3(self):
        assert notation.note(perso(niveau=90, attaque=1, competence=1, dechainement=1)) == 3.0

    def test_un_talent_inutile_ne_compte_pas(self):
        # Attaque en N/A au niveau 1 : la note reste maximale
        p = perso(attaque=1, prio=("N/A", "Secondaire", "Optionel"))
        assert notation.note(p) == 10.0

    def test_les_talents_sont_ponderes_par_priorite(self):
        # Seul le talent prioritaire (poids 3 sur 6) est au minimum : on perd la moitié des 7 points
        p = perso(attaque=1)
        assert notation.note(p) == pytest.approx(3 + 3.5)

    def test_aucun_talent_utile_donne_tous_les_points_de_talents(self):
        p = perso(attaque=1, competence=1, dechainement=1, prio=("N/A", "N/A", "N/A"))
        assert notation.note(p) == 10.0

    def test_personnage_non_possede_na_pas_de_note(self):
        assert math.isnan(notation.note(perso(possede=False)))

    def test_detail_de_la_note(self):
        assert notation.detail_note(perso(niveau=1)) == pytest.approx((0.0, 7.0))


@pytest.mark.parametrize("valeur, attendu", [
    (10, "S"), (9, "S"), (8.9, "A"), (7.5, "A"), (7.4, "B"), (6, "B"), (5.9, "C"), (4, "C"), (3.9, "D"), (0, "D"),
])
def test_rang(valeur, attendu):
    assert notation.rang(valeur) == attendu


def test_rang_sans_note():
    assert notation.rang(float("nan")) == ""


class TestObjectifs:
    def test_objectifs_selon_la_priorite(self):
        cibles = {o["nom"]: o["cible"] for o in notation.objectifs(perso())}
        assert cibles == {"Niveau": 90, "Attaque": 10, "Compétence": 9, "Déchaînement": 6}

    def test_talent_inutile_sans_objectif(self):
        noms = [o["nom"] for o in notation.objectifs(perso(prio=("N/A", "Secondaire", "Optionel")))]
        assert "Attaque" not in noms

    def test_tous_atteints(self):
        assert notation.objectifs_restants(perso(competence=9, dechainement=6)) == []
        assert notation.progression(perso(competence=9, dechainement=6)) == (4, 4, 100.0)

    def test_objectifs_restants_tries_par_importance(self):
        p = perso(niveau=50, attaque=5, competence=5, dechainement=2)
        assert [o["nom"] for o in notation.objectifs_restants(p)] == \
            ["Attaque", "Niveau", "Compétence", "Déchaînement"]

    def test_depasser_un_objectif_le_rend_atteint(self):
        # Optionnel visé à 6 : un talent à 8 est atteint
        assert all(o["nom"] != "Déchaînement" for o in notation.objectifs_restants(perso(dechainement=8)))
