"""Tests des règles de connexion."""
from noyau import connexion

CODES = {"Hélène": "lune-42", "Marc": "soleil-7", "admin": "cle-maitre"}


def test_bon_code():
    assert connexion.verifier("Marc", "soleil-7", CODES) == "Marc"


def test_nom_insensible_aux_accents_et_majuscules():
    assert connexion.verifier("HELENE", "lune-42", CODES) == "Hélène"


def test_espaces_autour_du_code_ignores():
    assert connexion.verifier("marc", "  soleil-7 ", CODES) == "Marc"


def test_mauvais_code_ou_profil_inconnu():
    assert connexion.verifier("Marc", "lune-42", CODES) is None
    assert connexion.verifier("Inconnu", "soleil-7", CODES) is None
    assert connexion.verifier("Marc", "", CODES) is None


def test_profils_autorises():
    joueurs = ["Marc", "Hélène"]
    assert connexion.profils_autorises(None, joueurs) == ["Global"]
    assert connexion.profils_autorises("Hélène", joueurs) == ["Global", "Hélène"]
    assert connexion.profils_autorises("admin", joueurs) == ["Global", "Marc", "Hélène"]
