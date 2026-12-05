# Journal de bord

Une entrée par étape : ce qu'on a fait, pourquoi, et les questions que le jury peut poser.
Ce journal sert de base au document de démarche (2 pages) et à la préparation de l'oral.

---

## Étape 0 — Mise en place du projet

**Ce qu'on a fait**
- Arborescence : `data/raw`, `data/processed`, `notebooks`, `src`, `app`, `docs`.
- Environnement virtuel `.venv` + `requirements.txt` avec versions figées.
- `.gitignore` : on exclut `.venv/`, les caches Python/Jupyter et les données.
- Dépôt git initialisé sur la branche `main`.

**Pourquoi**
- Séparer `raw` et `processed` : on ne modifie jamais les données brutes ; tout le nettoyage est refait par script → reproductible.
- Environnement virtuel : les librairies du projet sont isolées de celles du système, et chacun a les mêmes versions.
- On ne versionne pas les données : elles se re-téléchargent avec un script, et git n'est pas fait pour stocker de gros fichiers.

**Questions possibles du jury**
- *Pourquoi un environnement virtuel ?* → Isoler les dépendances et garantir les mêmes versions pour tous.
- *Comment relancer votre projet sur une autre machine ?* → Suivre le README : créer le venv, `pip install -r requirements.txt`, lancer les scripts.

---

## Étape 1 — Téléchargement des données

**Ce qu'on a fait**
- `src/telechargement.py` télécharge 3 fichiers depuis GitHub dans `data/raw/` : `results.csv` (49 940 matchs), `shootouts.csv` (700 séances de tirs au but) et `former_names.csv` (36 anciens noms de pays).
- Chaque fichier est relu après téléchargement pour vérifier qu'il n'est pas vide.
- En cas de coupure internet ou d'erreur du serveur, le script s'arrête avec un message clair.

**Pourquoi**
- Un script plutôt qu'un téléchargement à la main : tout le monde récupère exactement les mêmes données avec une seule commande.
- Le fichier n'est écrit qu'une fois le téléchargement terminé : une coupure ne peut pas abîmer la version précédente.

**Questions possibles du jury**
- *D'où viennent vos données ?* → Du dépôt public martj42/international_results : tous les matchs internationaux masculins depuis 1872, mis à jour régulièrement.
- *Comment gérez-vous les pays qui ont changé de nom ?* → Dans `results.csv`, les équipes portent déjà leur nom actuel (« DR Congo » dès 1948). Seule la colonne `country` (pays du stade) garde l'ancien nom, et on ne s'en sert pas pour les variables.

---

## Étape 2 — Nettoyage

**Ce qu'on a fait**
- `src/nettoyage.py` lit `results.csv` et produit `data/processed/matches.csv`.
- Dates converties en vraies dates, matchs sans score retirés, doublons supprimés, matchs triés du plus ancien au plus récent.
- Ajout de 3 colonnes : `year`, `goal_diff` (écart de buts) et `result` (`home_win`, `draw` ou `away_win`).
- Contrôles : pas de score négatif, pas d'équipe qui joue contre elle-même, pas de match dans le futur.
- Sur notre version des données, rien n'a été retiré : 49 940 matchs gardés sur 49 940.

**Pourquoi**
- On garde les contrôles même si les données sont propres aujourd'hui : la source peut ajouter des matchs prévus, sans score, et le nettoyage est refait à chaque relance.
- Le tri chronologique est indispensable pour l'étape 3 : chaque variable ne doit utiliser que les matchs passés.

**Questions possibles du jury**
- *Vos données avaient-elles des erreurs ?* → Pas sur cette version, mais les contrôles le vérifient automatiquement à chaque relance.
- *Pourquoi garder les matchs amicaux ?* → Ils représentent 18 258 matchs, soit plus d'un tiers des données. L'Elo leur donne simplement moins de poids qu'un match officiel.

---

## Étape 3 — Création des variables

**Ce qu'on a fait**
- `src/creation_features.py` lit `matches.csv`, ajoute 11 variables et produit `matches_features.csv` (49 940 matchs, 23 colonnes) et `elo_actuel.csv` (note actuelle des 337 équipes).
- **Elo** : chaque équipe démarre à 1500. Après chaque match, le gagnant prend des points au perdant. Le nombre de points dépend de la surprise (battre une équipe plus forte rapporte plus), de l'importance du match (de 20 pour un amical à 60 pour la Coupe du monde) et de l'écart de buts. L'équipe qui joue chez elle a un bonus de 100 points dans le calcul.
- **Forme récente** : moyenne des points (3/1/0), des buts marqués et des buts encaissés sur les 5 derniers matchs.
- **Lieu** : `home_advantage` vaut 1 si l'équipe à domicile joue chez elle, 0 sur terrain neutre.
- Contrôles : aucun match perdu, aucune note Elo vide, et le premier match de l'histoire n'utilise aucune information.

**Résultats**
- Depuis 2000, sur les matchs sans nul, l'équipe qui a le meilleur Elo gagne **74,7 %** des matchs, celle qui a la meilleure forme 64,9 %, et l'équipe à domicile 62,7 %. L'Elo est notre variable la plus utile.
- Elo actuel : Espagne 2354, Argentine 2252, Angleterre 2217, France 2174, Portugal 2119.
- 337 valeurs de forme sont vides : le premier match de chaque équipe, qui n'a pas encore de passé.

**Pourquoi**
- Pas de triche sur le futur : la note Elo est enregistrée *avant* d'être mise à jour, et la forme exclut le match en cours (`shift(1)`).
- Elo plutôt que le classement FIFA : on peut le calculer nous-mêmes depuis 1872 (le classement FIFA n'existe que depuis 1992), et il tient compte de la force de l'adversaire.
- Paramètres Elo inspirés du World Football Elo Ratings (eloratings.net), avec un classement des tournois simplifié.
- Une séance de tirs au but compte comme un nul : on garde le score à la fin du temps de jeu.

**Questions possibles du jury**
- *C'est quoi l'Elo ?* → Une note de force : le gagnant prend des points au perdant, d'autant plus que la victoire était inattendue et que le match était important.
- *Comment être sûr que le modèle ne triche pas ?* → Chaque variable n'utilise que les matchs joués avant. Vérifié : le premier match de l'histoire a 1500 partout et une forme vide.
- *Pourquoi 5 matchs pour la forme ?* → Assez pour lisser un mauvais résultat isolé, assez court pour refléter le moment. C'est un paramètre (`N_LAST`) qu'on peut tester.