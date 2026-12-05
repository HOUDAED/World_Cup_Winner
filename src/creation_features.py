import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = ROOT / "data" / "processed" / "matches.csv"
OUTPUT_FILE = ROOT / "data" / "processed" / "matches_features.csv"
ELO_FILE = ROOT / "data" / "processed" / "elo_actuel.csv"


ELO_START = 1500        # note de départ d'une équipe qui n'a jamais joué
HOME_BONUS = 100        # avantage du terrain, en points Elo
CONTINENTAL_FINALS = {
    "UEFA Euro", "Copa América", "African Cup of Nations",
    "AFC Asian Cup", "Gold Cup", "OFC Nations Cup",
}


N_LAST = 5          


def load() -> pd.DataFrame:
    if not INPUT_FILE.exists():
        sys.exit("Erreur : data/processed/matches.csv introuvable. Lance d'abord : python -m src.nettoyage")
    df = pd.read_csv(INPUT_FILE, parse_dates=["date"])
    return df.sort_values("date", kind="stable").reset_index(drop=True)


def k_factor(tournament: str) -> int:
    """Poids du match : un match de Coupe du monde compte plus qu'un amical."""
    if tournament == "FIFA World Cup":
        return 60
    if tournament in CONTINENTAL_FINALS:
        return 50
    if "qualification" in tournament or "Nations League" in tournament:
        return 40
    if tournament == "Friendly":
        return 20
    return 30  # autres tournois


def goal_multiplier(goal_diff: int) -> float:
    """Une large victoire fait gagner plus de points qu'une victoire d'un but."""
    n = abs(goal_diff)
    if n <= 1:
        return 1.0
    if n == 2:
        return 1.5
    return (11 + n) / 8


def add_elo(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Note Elo de chaque équipe AVANT le match, puis mise à jour APRÈS le match.

    On parcourt les matchs dans l'ordre chronologique : la note utilisée pour un match
    ne dépend que des matchs précédents, jamais du résultat du match lui-même.
    """
    ratings = {} 
    home_elo, away_elo = [], []

    for row in df.itertuples(index=False):
        home = ratings.get(row.home_team, ELO_START)
        away = ratings.get(row.away_team, ELO_START)
        home_elo.append(home)  # on enregistre la note AVANT le match
        away_elo.append(away)

        # Probabilité de victoire attendue de l'équipe à domicile
        bonus = 0 if row.neutral else HOME_BONUS
        expected = 1 / (1 + 10 ** (-(home + bonus - away) / 400))
        # Résultat réel : 1 victoire, 0.5 nul, 0 défaite (vu de l'équipe à domicile)
        actual = 1.0 if row.goal_diff > 0 else 0.5 if row.goal_diff == 0 else 0.0

        change = k_factor(row.tournament) * goal_multiplier(row.goal_diff) * (actual - expected)
        ratings[row.home_team] = home + change  # ce que gagne l'un,
        ratings[row.away_team] = away - change  # l'autre le perd

    df["home_elo"] = np.round(home_elo, 1)
    df["away_elo"] = np.round(away_elo, 1)
    df["elo_diff"] = df["home_elo"] - df["away_elo"]

   
    elo_now = (
        pd.Series(ratings, name="elo").round(1)
        .rename_axis("team").reset_index()
        .sort_values("elo", ascending=False, ignore_index=True)
    )
    return df, elo_now


def add_form(df: pd.DataFrame) -> pd.DataFrame:
    """Forme récente : moyenne des points et des buts sur les N_LAST matchs précédents."""

    home = pd.DataFrame({
        "match_id": df.index, "side": "home", "date": df["date"], "team": df["home_team"],
        "goals_for": df["home_score"], "goals_against": df["away_score"],
    })
    away = pd.DataFrame({
        "match_id": df.index, "side": "away", "date": df["date"], "team": df["away_team"],
        "goals_for": df["away_score"], "goals_against": df["home_score"],
    })
    long = pd.concat([home, away]).sort_values(["date", "match_id"], kind="stable")
    long["points"] = np.select(
        [long["goals_for"] > long["goals_against"], long["goals_for"] == long["goals_against"]],
        [3, 1], default=0,
    )

   
    stats = {"points": "form_points", "goals_for": "form_goals_for", "goals_against": "form_goals_against"}
    for col, new_col in stats.items():
        long[new_col] = long.groupby("team")[col].transform(
            lambda s: s.shift(1).rolling(N_LAST, min_periods=1).mean()
        )


    for side in ["home", "away"]:
        part = long[long["side"] == side].set_index("match_id")[list(stats.values())]
        df = df.join(part.add_prefix(f"{side}_").round(2))

    df["form_diff"] = df["home_form_points"] - df["away_form_points"]
    return df


def add_venue(df: pd.DataFrame) -> pd.DataFrame:
    """Lieu : 1 si l'équipe à domicile joue vraiment chez elle, 0 en terrain neutre."""
    df["home_advantage"] = (~df["neutral"]).astype(int)
    return df


def check(df: pd.DataFrame, n_matches: int) -> None:
    """Contrôles de cohérence : arrête le programme si une règle n'est pas respectée."""
    if len(df) != n_matches:
        sys.exit("Erreur : des matchs ont été perdus ou dupliqués pendant la création des variables")
    if df[["home_elo", "away_elo"]].isna().any().any():
        sys.exit("Erreur : des notes Elo sont manquantes")

    first = df.iloc[0]
    if first["home_elo"] != ELO_START or not pd.isna(first["home_form_points"]):
        sys.exit("Erreur : le premier match utilise des informations du futur")
    n_missing = df["home_form_points"].isna().sum() + df["away_form_points"].isna().sum()
    print(f"Contrôles OK ({n_missing} forme(s) vide(s) : premier match d'une équipe, aucun passé)")


def main() -> None:
    df = load()
    n_matches = len(df)
    df, elo_now = add_elo(df)
    df = add_form(df)
    df = add_venue(df)
    check(df, n_matches)

    df.to_csv(OUTPUT_FILE, index=False)
    elo_now.to_csv(ELO_FILE, index=False)
    print(f"Enregistré : data/processed/matches_features.csv ({len(df)} matchs, {df.shape[1]} colonnes)")
    print("Enregistré : data/processed/elo_actuel.csv")
    print("Top 10 Elo actuel :")
    print(elo_now.head(10).to_string(index=False))


if __name__ == "__main__":
    main()