"""Combine the per-season, per-gender CSVs from usaswimming_hs_collector.js into one file.

Adds two columns the collector doesn't write:
  time_seconds  the time as a number ("1:45.32" -> 105.32)
  rank_hs       rank of the time among all ages 14-18 in the same season, gender and event (1-500)

Usage (from the repo root):
    python notebooks/scraping/usaswimming-scripts/combine.py <folder with usaswimming_hs_*.csv>
    python notebooks/scraping/usaswimming-scripts/combine.py --check
The second form rebuilds the two added columns from the committed raw file and checks they match.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/raw/usa_swimming/usaswimming_hs_top_times_2016_2022.csv"
COLLECTED = ["season", "season_start", "season_end", "gender", "event", "course", "age_filter", "rank_in_age",
             "name", "age", "lsc", "club", "time", "relay_leadoff", "time_standard", "meet", "team_usa_eligible"]


def to_seconds(t: str) -> float:
    m, _, s = str(t).rpartition(":")
    return round((int(m) * 60 if m else 0) + float(s), 2)


def add_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df[COLLECTED].copy()
    df["time_seconds"] = df["time"].map(to_seconds)
    df["rank_hs"] = df.groupby(["season", "gender", "event"])["time_seconds"].rank(method="min").astype(int)
    return df.sort_values(["season", "gender", "event", "age_filter", "rank_in_age"], ascending=[True, True, True, False, True])


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        raw = pd.read_csv(OUT, dtype={"time": str})
        rebuilt = add_columns(raw)
        same = (rebuilt.sort_index()[["time_seconds", "rank_hs"]] == raw[["time_seconds", "rank_hs"]]).all()
        print(f"{len(raw):,} rows; added columns match the committed file: {same.to_dict()}")
        sys.exit(0 if same.all() else 1)

    files = sorted(Path(sys.argv[1]).glob("usaswimming_hs_*.csv"))
    df = add_columns(pd.concat([pd.read_csv(f, dtype={"time": str}) for f in files], ignore_index=True))
    counts = df.groupby(["season", "gender", "event", "age_filter"]).size()
    print(f"{len(files)} files, {len(df):,} rows, {len(counts)} lists; lists without 100 rows: {(counts != 100).sum()}")
    df.to_csv(OUT, index=False)
    print("wrote", OUT.relative_to(ROOT))
