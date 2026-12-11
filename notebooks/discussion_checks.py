"""Checks behind two claims on the Discussion & Conclusions page.

1. Does a model beat simply sorting swimmers by high-school speed (best FINA points)?
2. Why does the 1000 free get slower in college? (Where college bests were swum.)

Run from the repository root:  python notebooks/discussion_checks.py
Uses the same processed files as the question notebooks. Population: time-verified SwimCloud
matches, no suspected merged profile, graduated 2022 or earlier; train = 2014-2020 classes,
test = 2021-2022 classes. These filters are close to, but not identical with, the Q1/Q2 pages,
so the comparison with their numbers is approximate.
"""
import re

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

D = "data/processed/"
e = pd.read_csv(D + "event_bests.csv")
p = pd.read_csv(D + "swimmers_college.csv", low_memory=False)

# ---------------------------------------------------------------- 1. sorting by speed
people = p[(p.match_status == "time_verified") & (p.merged_profile_suspected != True) & (p.grad_year <= 2022)]
best = e.groupby("identity_id").hs_pb_fina.max().rename("max_fina")
s = people[["identity_id", "gender", "grad_year", "competed_ncaa_d1", "ncaa_d1_champs_individual"]].merge(
    best, on="identity_id").dropna(subset=["max_fina"])
s["d1"] = (s.competed_ncaa_d1 == True).astype(int)
s["champs"] = (s.ncaa_d1_champs_individual == True).astype(int)
tr, te = s[s.grad_year <= 2020], s[s.grad_year >= 2021]

# Q1-style rule: "D1 if best FINA >= cutoff", one cutoff per sex, chosen on the training classes only
pred = pd.Series(0, index=te.index)
for g in ["Female", "Male"]:
    a, b = tr[tr.gender == g], te[te.gender == g]
    cuts = np.quantile(a.max_fina, np.linspace(0.05, 0.95, 91))
    cut = max(cuts, key=lambda c: f1_score(a.d1, (a.max_fina >= c).astype(int), average="macro"))
    pred[b.index] = (b.max_fina >= cut).astype(int)
print("Sorting rule for D1, test macro F1:", round(f1_score(te.d1, pred, average="macro"), 3),
      "| always-D1 baseline:", round(f1_score(te.d1, np.ones(len(te)), average="macro"), 3))

# Q2-style ranking: among test D1 swimmers, NCAA qualification rate by fifth of best FINA (within sex)
d1 = te[te.d1 == 1].copy()
d1["fifth"] = d1.groupby("gender").max_fina.transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False)) + 1
print("\nNCAA qualification rate by speed fifth (5 = fastest), test D1 swimmers:")
print(d1.groupby("fifth").champs.agg(["size", "mean"]).round(3).to_string())

# ---------------------------------------------------------------- 2. the 1000 free
pairs = e.merge(p[["identity_id", "match_status", "merged_profile_suspected", "grad_year", "college_division"]],
                on="identity_id")
pairs = pairs[(pairs.match_status == "time_verified") & (pairs.merged_profile_suspected != True)
              & (pairs.grad_year <= 2020) & pairs.college_division.isin(["D1", "D2", "D3"])
              & pairs.improvement_pct.between(-15, 15)]
big_meet = re.compile(r"champ|ncaa|conference|invit", re.I)   # approximate: classified by meet name
dist = pairs[pairs.event.isin(["200 FR", "500 FR", "1000 FR", "1650 FR"])]
print("\nFreestyle events, training classes:")
print(dist.groupby("event").apply(lambda g: pd.Series({
    "pairs": len(g),
    "median_improvement_pct": g.improvement_pct.median(),
    "share_faster": (g.improvement_pct > 0).mean(),
    "college_best_at_championship_or_invitational": g.college_pb_meet.fillna("").str.contains(big_meet).mean(),
    "hs_best_at_championship_or_invitational": g.hs_pb_meet.fillna("").str.contains(big_meet).mean(),
})).round(2).to_string())
both = pairs[pairs.event.isin(["1000 FR", "1650 FR"])].pivot_table(
    index="identity_id", columns="event", values="improvement_pct").dropna()
print(f"\nSwimmers with both a 1000 and a 1650 pair: {len(both)}; median improvement:")
print(both.median().round(2).to_string())
