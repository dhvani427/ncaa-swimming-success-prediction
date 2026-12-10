#!/usr/bin/env python3
"""Build one row per distinct swimmer from usaswimming_hs_top_times_2016_2022.csv.

Identity = (normalized name, gender, birth-cohort cluster), split by LSC only when
two rows prove two different people (same season + event + age, different LSC).

birth cohort c = season - age (USA age during season S). A swimmer aged A in season
S (Sep 1 S-1 .. Aug 31 S) graduated high school in [c+17, c+19]; the age-18 lists
also contain college freshmen, so the low end matters. The identity's feasible
grad window is the intersection over its rows.

Output: crawler/identities.csv
"""
import os, re, unicodedata
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "usaswimming_hs_top_times_2016_2022.csv")
OUT = os.path.join(HERE, "identities.csv")


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z ]", " ", s).split())


def cluster_cohorts(vals):
    """Group sorted cohort values so each group spans <= 1 year."""
    groups, cur = [], []
    for v in sorted(set(vals)):
        if cur and v - cur[0] > 1:
            groups.append(cur); cur = []
        cur.append(v)
    if cur:
        groups.append(cur)
    return groups


def main():
    d = pd.read_csv(SRC)
    d["nn"] = d["name"].map(norm)
    d["cohort"] = d["season"] - d["age"]
    rows, row_map = [], []
    for (nn, g), grp in d.groupby(["nn", "gender"], sort=True):
        for coh in cluster_cohorts(grp["cohort"].tolist()):
            sub = grp[grp["cohort"].isin(coh)]
            # two people with the same name/cohort: same season+event+age twice
            dup = sub.duplicated(["season", "event", "age"], keep=False)
            parts = [sub] if not dup.any() else [s for _, s in sub.groupby("lsc")]
            for p in parts:
                row_map += [(ix, len(rows) + 1) for ix in p.index]
                lo, hi = int(p["cohort"].max()) + 17, int(p["cohort"].min()) + 19
                best = p.sort_values("rank_hs").iloc[0]
                rows.append(dict(
                    nn=nn, name=p["name"].mode().iloc[0], gender=g,
                    grad_lo=lo, grad_hi=hi,
                    lscs="|".join(sorted(p["lsc"].dropna().astype(str).unique())),
                    clubs="|".join(sorted(p["club"].dropna().astype(str).unique())),
                    n_rows=len(p),
                    n_events=p["event"].nunique(),
                    seasons="|".join(map(str, sorted(p["season"].unique()))),
                    ages="|".join(map(str, sorted(p["age"].unique()))),
                    best_rank_hs=int(p["rank_hs"].min()),
                    # verification anchor: the swimmer's best-ranked USA row
                    v_event=best["event"], v_season=int(best["season"]),
                    v_time=float(best["time_seconds"]), v_meet=best["meet"],
                    # all USA anchors as event:season:seconds, used as fallbacks
                    anchors="|".join(f"{r.event}:{r.season}:{r.time_seconds}" for r in p.sort_values("rank_hs").itertuples()),
                    split_by_lsc=int(len(parts) > 1),
                ))
    out = pd.DataFrame(rows)
    out.insert(0, "identity_id", range(1, len(out) + 1))
    out.to_csv(OUT, index=False)
    pd.DataFrame(row_map, columns=["row_index", "identity_id"]).sort_values("row_index") \
        .to_csv(os.path.join(HERE, "identity_rows.csv"), index=False)
    print("identities:", len(out), "| split by LSC:", int(out.split_by_lsc.sum()),
          "| from name+gender groups:", d.groupby(["nn", "gender"]).ngroups)
    print(out.groupby("gender").size().to_dict())


if __name__ == "__main__":
    main()
