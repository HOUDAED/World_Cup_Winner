# WORLD CUP WINNER — Qui va gagner la Coupe du monde 2030 ?

Projet de machine learning de 9 jours (sujet 2).

**Question :** une équipe nationale va-t-elle gagner son match ?
On entraîne un modèle sur ~50 000 matchs internationaux depuis 1872, puis on s'en sert pour pronostiquer la Coupe du monde 2030.

## Données

- Source : [martj42/international_results](https://github.com/martj42/international_results) (libre accès)
- Les données sont **téléchargées automatiquement** par un script, elles ne sont pas versionnées dans git.

| Fichier | Contenu |
|---|---|
| `results.csv` | 49 940 matchs internationaux (30/11/1872 → 06/10/2026) : équipes, score, tournoi, lieu |
| `shootouts.csv` | vainqueurs des séances de tirs au but |
| `former_names.csv` | anciens noms des pays (ex. Zaïre → RD Congo) |

## Installation

```bash
git clone https://github.com/HOUDAED/World_Cup_Winner.git
cd World_Cup_Winner
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

## Lancer le projet

Depuis la racine du projet, environnement activé, lancer les scripts **dans cet ordre** :

```bash
python -m src.telechargement     # 1. télécharge les données dans data/raw/
python -m src.nettoyage          # 2. nettoie -> data/processed/matches.csv
python -m src.creation_features  # 3. variables -> data/processed/matches_features.csv et elo_actuel.csv
```

Chaque script vérifie son résultat et s'arrête avec un message clair en cas de problème.

> Entraînement et dashboard : à compléter.

## Variables créées

Les variables d'un match sont calculées **uniquement avec les matchs joués avant lui** : le modèle ne voit jamais le résultat qu'il doit prédire.

| Variable | Signification |
|---|---|
| `home_elo`, `away_elo` | note Elo de chaque équipe avant le match (départ à 1500) |
| `elo_diff` | `home_elo - away_elo` : positif si l'équipe à domicile est la plus forte |
| `home_form_points`, `away_form_points` | points moyens sur les 5 derniers matchs (victoire 3, nul 1, défaite 0) |
| `home_form_goals_for`, `away_form_goals_for` | buts marqués en moyenne sur les 5 derniers matchs |
| `home_form_goals_against`, `away_form_goals_against` | buts encaissés en moyenne sur les 5 derniers matchs |
| `form_diff` | `home_form_points - away_form_points` |
| `home_advantage` | 1 si l'équipe à domicile joue chez elle, 0 sur terrain neutre |

- La forme est vide pour le premier match de chaque équipe (aucun passé).
- `home_score`, `away_score`, `goal_diff` et `result` décrivent le résultat du match : ce sont des réponses, **jamais des variables d'entrée** du modèle.
- `elo_actuel.csv` donne la note Elo de chaque équipe après son dernier match : c'est le point de départ de la simulation 2030.

## Arborescence

```
World_Cup_Winner/
├── data/
│   ├── raw/          # données brutes téléchargées (jamais modifiées à la main)
│   └── processed/    # données nettoyées produites par nos scripts
├── notebooks/        # exploration des données (graphiques commentés)
├── src/
│   ├── telechargement.py      # étape 1 : téléchargement
│   ├── nettoyage.py           # étape 2 : nettoyage
│   └── creation_features.py   # étape 3 : variables (Elo, forme, lieu)
├── app/              # dashboard Streamlit
├── docs/             # document de démarche, journal de bord
├── requirements.txt  # librairies et versions exactes
└── README.md
```

## Équipe et rôles

Chaque membre pilote une partie, mais tout le monde doit savoir expliquer l'ensemble du projet.

| Rôle | Membre | Responsable de |
|---|---|---|
| Data Engineer | Edvige | Collecte, nettoyage, variables (forme récente, lieu, Elo), pipeline, git |
| Data Analyst | Kerem | Notebook d'exploration, dashboard Streamlit, support de soutenance |
| Data Scientist | Quochuy | Modèle naïf, modèles de ML, validation, simulation 2030 |