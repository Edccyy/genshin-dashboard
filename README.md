# Genshin Dashboard (Streamlit)

Suivi de collection Genshin Impact, un profil par joueur.
Les données sont lues en direct depuis un Google Sheet privé, via un compte de service Google
(lecture seule). L'identifiant du Sheet et la clé du compte ne sont jamais dans le code :
ils sont dans les secrets (voir secrets.example.toml).

## Lancer en local
    pip install -r requirements.txt
    streamlit run app.py

## Mise en ligne
Hébergé sur Streamlit Community Cloud (https://share.streamlit.io) à partir de ce dépôt GitHub, fichier principal : app.py.
Chaque modification envoyée sur GitHub met l'app en ligne à jour automatiquement.

## Personnaliser
- Couleurs des profils : secrets, section [themes] (sinon thèmes par défaut de themes.py)
- Joueurs : détectés automatiquement (onglets du Sheet ayant une colonne « Possédé »)
- Note des personnages : data.py (WEIGHT_LEVEL, WEIGHT_TALENTS, PRIORITY_WEIGHTS)
- Google Sheet et compte de service : secrets (sheet_id, gcp_service_account)

## Recette et prod
Deux dossiers sur le PC :
- `C:\genshin_dashboard\recette` : version de test, lancée en local. Ses secrets contiennent
  `environment = "recette"`, ce qui affiche un bandeau orange « RECETTE » dans l'app.
- `C:\genshin_dashboard\prod` : copie exacte de ce dépôt GitHub, donc de l'app en ligne.

Cycle : modification dans recette → test en local (`streamlit run app.py`) → validation →
copie vers prod → envoi sur GitHub → mise à jour automatique de l'app Streamlit Cloud.
