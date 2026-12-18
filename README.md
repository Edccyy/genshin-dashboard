# Genshin Dashboard

Tableau de bord web de suivi de collection pour un groupe de joueurs de *Genshin Impact*.
Projet personnel : migration d'un rapport **Power BI** vers une application **Python / Streamlit**
déployée en ligne, alimentée en direct par un **Google Sheet** privé.

![Vue globale d'un joueur](docs/vue-globale.png)

> Captures réalisées sur le **profil de démonstration TEST** de l'application en ligne.
> Un jeu de données entièrement fictif peut aussi être généré avec
> [`scripts/generate_demo.py`](scripts/generate_demo.py).

---

## En bref

| | |
|---|---|
| **Problème** | Un rapport Power BI partagé entre amis : licence nécessaire, pas d'accès web simple, mesures DAX difficiles à faire évoluer. |
| **Solution** | Une application web gratuite, accessible par simple lien, qui lit le Google Sheet en direct et protège chaque profil par un code. |
| **Stack** | Python · Streamlit · Plotly · pandas · API Google Drive (compte de service) · GitHub · Streamlit Community Cloud |
| **Données** | 1 onglet référentiel (124 personnages) + 1 onglet par joueur (possession, niveaux, talents, constellations) |

## Fonctionnalités

**Vue globale** (par joueur)
- Compteur de collection avec barre de progression (personnages possédés / total).
- KPI par spécialité (Lunar, Stellar, Hexerei) et **top 3** des personnages les mieux montés.
- Répartitions par élément, constellation, rareté et arme (graphiques en anneau).
- Répartition des rôles (un personnage compte dans chacun de ses rôles).
- Tableau détaillé **triable** en cliquant sur les en-têtes.
- Filtres combinables : rareté, élément, arme, rôle, spécialité, constellation.

**Fiche personnage**

![Fiche personnage](docs/fiche-personnage.png)

- Jauges des 3 talents, de la constellation et du niveau.
- Priorité de chaque talent (Prioritaire / Secondaire / Optionnel / Inutile) issue du référentiel.
- **Note sur 10** et rang (S à D) calculés à partir du niveau et des talents pondérés par leur priorité.
- Liste « À améliorer » : objectifs non atteints, triés par importance, avec progression.

**Accès et confidentialité**

![Écran de connexion](docs/connexion.png)

- Sans connexion : vue globale du référentiel uniquement, aucun nom de joueur visible.
- Connexion par **nom de profil + code** ; un code administrateur ouvre tous les profils.
- Message d'erreur volontairement générique (on ne peut pas deviner les profils existants).

## Architecture

```mermaid
flowchart LR
    GS[(Google Sheet privé)] -- "API Drive<br/>lecture seule" --> DATA[data.py<br/>chargement, nettoyage,<br/>calcul des notes]
    SEC[[Secrets Streamlit<br/>ID du Sheet · clé du compte de service<br/>codes d'accès · couleurs]] --> DATA
    SEC --> APP
    DATA -- "cache 5 min" --> APP[app.py<br/>interface Streamlit + Plotly]
    TH[themes.py<br/>thèmes de couleurs] --> APP
    APP --> U((Navigateur))
```

| Fichier | Rôle |
|---|---|
| `app.py` | Interface : connexion, navigation, pages *Vue globale* et *Fiche personnage*, graphiques, tableau triable |
| `data.py` | Lecture du Sheet (compte de service ou lien public), normalisation des colonnes, détection des joueurs, calcul des notes |
| `themes.py` | Système de couleurs : 2 couleurs par profil, toutes les teintes en sont dérivées |
| `make_secrets.py` | Convertit la clé JSON Google en secrets Streamlit, sans l'envoyer nulle part |
| `scripts/generate_demo.py` | Génère un classeur de démonstration aux données fictives |

## Choix techniques

- **Aucune donnée sensible dans le code** : identifiant du Sheet, clé du compte de service,
  codes d'accès et couleurs des profils sont dans les *secrets* (hors dépôt, `.gitignore`).
- **Joueurs détectés automatiquement** : chaque onglet ayant une colonne « Possédé » devient un profil.
  Ajouter un joueur ne demande aucune modification du code.
- **Compte de service Google en lecture seule** : le Sheet reste privé, partagé uniquement avec ce compte.
- **Noms de colonnes tolérants** (accents, casse, ponctuation) pour résister aux modifications du Sheet.
- **Cache versionné** : les données sont rechargées automatiquement quand leur structure change.
- **Recette / prod** : un dossier de test local (bandeau « RECETTE ») et une version de production
  identique au dépôt ; rien n'est mis en ligne sans validation.

### Calcul de la note (sur 10)

```
note = 3 × (niveau − 1) / 89  +  7 × moyenne pondérée des talents
       talent = (niveau du talent − 1) / 9, pondéré : Prioritaire ×3, Secondaire ×2, Optionnel ×1, N/A ×0
rang : S ≥ 9 · A ≥ 7,5 · B ≥ 6 · C ≥ 4 · D sinon
```

## Lancer le projet

```bash
pip install -r requirements.txt
python scripts/generate_demo.py source.xlsx Genshin_Demo.xlsx   # facultatif : données fictives
GENSHIN_XLSX=Genshin_Demo.xlsx streamlit run app.py              # lecture d'un fichier local
```

Pour lire un Google Sheet, copier `secrets.example.toml` vers `.streamlit/secrets.toml` et le compléter
(ou utiliser `python make_secrets.py chemin/vers/cle.json`).

## Déploiement

Hébergé sur **Streamlit Community Cloud** à partir de ce dépôt (fichier principal `app.py`).
Chaque mise à jour de la branche `main` redéploie l'application automatiquement.
Le même dépôt peut alimenter plusieurs applications (production, démonstration) avec des secrets différents.

---

*Projet réalisé par [Edccyy](https://github.com/Edccyy) — Data Analyst / Data Scientist.*
