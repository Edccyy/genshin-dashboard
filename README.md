# Genshin Dashboard

Tableau de bord web de suivi de collection pour un groupe de joueurs de *Genshin Impact*.
Projet personnel : migration d'un rapport **Power BI** vers une application **Python / Streamlit**
déployée en ligne, alimentée en direct par un **Google Sheet** privé.

**[▶ Voir la démo en ligne](https://genshin-dashboard-vlqnk88pq5j2g2zgrwocc4.streamlit.app)** — se connecter avec le profil `TEST` (code communiqué sur demande)
<br><sub>L'application peut mettre une trentaine de secondes à se réveiller si elle n'a pas été ouverte récemment.</sub>

![Vue globale d'un joueur](docs/vue-globale.png)

> Captures réalisées sur le **profil de démonstration TEST** de l'application en ligne.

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

Pourquoi `(niveau − 1) / 89` et non `niveau / 90` : dans le jeu, le niveau d'un personnage va de 1 à 90
et celui d'un talent de 1 à 10, jamais de 0. Retrancher 1 fait correspondre le minimum du jeu à 0 point
et le maximum à la note complète. Avec `niveau / 90` et `talent / 10`, un personnage jamais monté
(niveau 20, talents à 1) obtiendrait déjà 1,4/10 au lieu de 0,6/10, dont 0,7 point « offert »
simplement parce qu'un talent commence au niveau 1.

## Lancer le projet

```bash
pip install -r requirements.txt
streamlit run app.py
# ou, pour lire un classeur Excel local au lieu du Google Sheet :
GENSHIN_XLSX=classeur.xlsx streamlit run app.py
```

Pour lire un Google Sheet, copier `secrets.example.toml` vers `.streamlit/secrets.toml` et le compléter
(ou utiliser `python make_secrets.py chemin/vers/cle.json`).

## Déploiement

Hébergé sur **Streamlit Community Cloud** à partir de ce dépôt (fichier principal `app.py`).
Chaque mise à jour de la branche `main` redéploie l'application automatiquement.

---

*Projet réalisé par [Edccyy](https://github.com/Edccyy) — Data Analyst / Data Scientist.*
