"""Exploratory data analysis for the report's EDA page.

Reruns the analyses from our preliminary USA Swimming data notebook
(Project_Data_Notebook_DATA3301_USASwimming.ipynb, which used an early 32,500-row
copy covering 2016-2018) on the full 2016-2022 file, and adds summaries of the
linked swimmer table and the NISCA All-America lists.

Writes aggregate numbers only (no names, clubs, or schools) to
site/src/data/eda.json, which the EDA page charts.

Run from the repo root:
    python notebooks/eda.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_USA = ROOT / "data/raw/usa_swimming/usaswimming_hs_top_times_2016_2022.csv"
RAW_NISCA = ROOT / "data/raw/nisca/nisca_all_america_2011_2022.csv"
SWIMMERS = ROOT / "data/processed/swimmer_data_combined.csv"
OUT = ROOT / "site/src/data/eda.json"

EVENT_ORDER = ["50 FR", "100 FR", "200 FR", "500 FR", "1000 FR", "1650 FR", "100 BK", "200 BK",
               "100 BR", "200 BR", "100 FL", "200 FL", "200 IM", "400 IM"]


def r(x, n=3):
    return None if pd.isna(x) else round(float(x), n)


out = {}

# ---------------------------------------------------------------- USA Swimming top times
swim = pd.read_csv(RAW_USA)
out["usa_overview"] = {
    "rows": int(len(swim)),
    "columns": int(swim.shape[1]),
    "seasons": sorted(int(s) for s in swim["season"].unique()),
    "missing_cells": int(swim.isna().sum().sum()),
    "duplicate_rows": int(swim.duplicated().sum()),
    "rows_per_season_gender": {f"{s}|{g}": int(n) for (s, g), n in swim.groupby(["season", "gender"]).size().items()},
    "distinct_names": int(swim["name"].nunique()),
}

# Same cleaning as the preliminary notebook (Part 2.2).
swim["name_key"] = (swim["name"].str.normalize("NFKD").str.encode("ascii", "ignore").str.decode("ascii")
                    .str.lower().str.replace(r"[^a-z ]", "", regex=True).str.split().str.join(" "))
swim["unattached"] = swim["club"].eq("Unattached")
college = r"NCAA|\bDI\b|B1G|Big Ten|Big 12|\bSEC\b|\bACC\b|PAC.?12|Ivy|Conference|\bAAC\b|American Ath"
swim["college_meet"] = swim["meet"].str.contains(college, case=False, regex=True)
swim["z_time"] = swim.groupby(["season", "gender", "event", "age"])["time_seconds"] \
    .transform(lambda s: (s - s.mean()) / s.std())

out["usa_flags"] = {
    "unattached_rows": int(swim["unattached"].sum()),
    "unattached_share": r(swim["unattached"].mean()),
    "college_meet_rows": int(swim["college_meet"].sum()),
    "college_meet_rows_age18": int(swim.loc[swim["age"] == 18, "college_meet"].sum()),
    "relay_leadoff_rows": int(swim["relay_leadoff"].sum()),
    "lsc_US_rows": int((swim["lsc"] == "US").sum()),
    "time_standard_counts": {k: int(v) for k, v in swim["time_standard"].value_counts().head(6).items()},
}

# 100 free histogram (Part 3.2), binned at 0.25 s.
f100 = swim[swim["event"] == "100 FR"].copy()
f100["bin"] = (np.floor(f100["time_seconds"] / 0.25) * 0.25).round(2)
out["hist_100fr"] = [{"gender": g, "bin": float(b), "count": int(n)}
                     for (g, b), n in f100.groupby(["gender", "bin"]).size().items()]

# Season-to-season pairs (Part 2.4).
best = swim.sort_values("time_seconds").drop_duplicates(["name_key", "gender", "event", "season"])
nxt = best[["name_key", "gender", "event", "season", "age", "time_seconds"]].copy()
nxt["season"] -= 1
pairs = best.merge(nxt, on=["name_key", "gender", "event", "season"], suffixes=("", "_next"))
pairs["age_gap"] = pairs["age_next"] - pairs["age"]
age_gap = pairs["age_gap"].value_counts().sort_index()
n_matched = len(pairs)
pairs = pairs[pairs["age_gap"].between(0, 2) & (pairs["age"] <= 17)].copy()
pairs["time_drop"] = pairs["time_seconds"] - pairs["time_seconds_next"]
pairs["pct_improvement"] = pairs["time_drop"] / pairs["time_seconds"] * 100

desc = pairs["pct_improvement"].describe()
out["pairs"] = {
    "matched": int(n_matched),
    "age_gap_counts": {int(k): int(v) for k, v in age_gap.items()},
    "kept": int(len(pairs)),
    "mean": r(desc["mean"], 2), "median": r(desc["50%"], 2), "sd": r(desc["std"], 2),
    "min": r(desc["min"], 2), "max": r(desc["max"], 2),
    "share_slower": r((pairs["pct_improvement"] < 0).mean()),
    "mean_by_gender": {g: r(v, 2) for g, v in pairs.groupby("gender")["pct_improvement"].mean().items()},
    "mean_drop_100fr_seconds": {g: r(v, 2) for g, v in
                                pairs[pairs["event"] == "100 FR"].groupby("gender")["time_drop"].mean().items()},
}

by_age = (pairs.groupby(["gender", "age"])["pct_improvement"]
          .agg(mean="mean", median="median", sd="std", n="count", share_faster=lambda s: (s > 0).mean())
          .reset_index())
out["improvement_by_age"] = [{"gender": d.gender, "age": int(d.age), "mean": r(d["mean"]), "median": r(d["median"]),
                              "sd": r(d.sd), "n": int(d.n), "share_faster": r(d.share_faster)}
                             for _, d in by_age.iterrows()]

by_event = pairs.groupby(["event", "gender"])["pct_improvement"].agg(["mean", "size"]).reset_index()
out["improvement_by_event"] = [{"event": d.event, "gender": d.gender, "mean": r(d["mean"]), "n": int(d["size"])}
                               for _, d in by_event.iterrows()]
out["event_order"] = EVENT_ORDER

cols = ["age", "z_time", "rank_in_age", "time_seconds", "relay_leadoff", "unattached"]
corr = pairs[cols].astype(float).corrwith(pairs["pct_improvement"])
out["improvement_correlations"] = {k: r(v) for k, v in corr.items()}

# Retention (Part 5.2): share of a season's top-100 swimmers (age 14-17) in next season's list, same event.
last_season = swim["season"].max()
start = best[(best["age"] <= 17) & (best["season"] < last_season)].copy()
kept_keys = set(map(tuple, pairs[["name_key", "gender", "event", "season"]].values))
start["retained"] = [k in kept_keys for k in map(tuple, start[["name_key", "gender", "event", "season"]].values)]
ret = start.groupby(["gender", "age"])["retained"].agg(["mean", "size"]).reset_index()
out["retention"] = [{"gender": d.gender, "age": int(d.age), "share": r(d["mean"]), "n": int(d["size"])}
                    for _, d in ret.iterrows()]
out["retention_overall"] = r(start["retained"].mean())

# ---------------------------------------------------------------- linked swimmer table
sw = pd.read_csv(SWIMMERS, low_memory=False)
out["linked_match_status"] = {k: int(v) for k, v in sw["match_status"].value_counts().items()}
ok = sw[(sw["match_status"] == "time_verified") & (sw["merged_profile_suspected"] != True)
        & (sw["grad_year"] <= 2022)]
college_div = ok.loc[ok["competed_college"] == True, "college_division"].fillna("unknown").value_counts()
d1 = ok[ok["competed_ncaa_d1"] == True]
out["linked_outcomes"] = {
    "swimmers": int(len(ok)),
    "competed_college_share": r((ok["competed_college"] == True).mean()),
    "college_division_counts": {k: int(v) for k, v in college_div.items()},
    "d1_share": r((ok["competed_ncaa_d1"] == True).mean()),
    "d1_swimmers": int(len(d1)),
    "d1_champs_share_of_d1": r((d1["ncaa_d1_champs_individual"] == True).mean()),
}
by_class = ok.groupby("grad_year").agg(n=("identity_id", "size"),
                                      d1=("competed_ncaa_d1", lambda s: (s == True).mean()))
out["linked_by_class"] = [{"grad_year": int(y), "n": int(d.n), "d1_share": r(d.d1)} for y, d in by_class.iterrows()]

# ---------------------------------------------------------------- NISCA All-America lists
nisca = pd.read_csv(RAW_NISCA)
indiv = nisca[~nisca["event"].str.contains("rel", case=False)].copy()
med = indiv.groupby(["gender", "event", "year"])["time_seconds"].median().reset_index()
base = med[med["year"] == med["year"].min()].set_index(["gender", "event"])["time_seconds"]
med["pct_faster_than_first_year"] = (1 - med["time_seconds"] / med.set_index(["gender", "event"]).index.map(base)) * 100
trend = med.groupby(["gender", "year"])["pct_faster_than_first_year"].mean().reset_index()
out["nisca_overview"] = {
    "rows": int(len(nisca)),
    "years": [int(nisca["year"].min()), int(nisca["year"].max())],
    "individual_rows": int(len(indiv)),
    "relay_rows": int(len(nisca) - len(indiv)),
    "events_individual": sorted(indiv["event"].unique().tolist()),
}
out["nisca_trend"] = [{"gender": d.gender, "year": int(d.year), "pct": r(d.pct_faster_than_first_year, 2)}
                      for _, d in trend.iterrows()]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k not in ("hist_100fr", "nisca_trend", "improvement_by_event")}, indent=1))
