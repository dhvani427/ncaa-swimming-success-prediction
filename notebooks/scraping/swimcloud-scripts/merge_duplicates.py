#!/usr/bin/env python3
"""Merge identities that matched the same SwimCloud profile. Run after sc_build.py and extend_offline.py.

Merge only if same gender, same grad year, compatible names and at least one time-verified match.
The lowest identity_id is kept; per-row files keep the old id in original_identity_id.
"""
import os
import pandas as pd
from build_identities import norm
import sc_build as B

path = lambda f: os.path.join(B.OUTDIR, f)
read = lambda f: pd.read_csv(path(f), low_memory=False)
S = read("swimmers_college.csv")

remap, skipped = {}, 0
for sid, g in S[S.swimcloud_id.notna()].groupby("swimcloud_id"):
    if len(g) < 2:
        continue
    toks = [set(norm(n).split()) for n in g["name"]]
    base = min(toks, key=len)
    if not (g.gender.nunique() == 1 and g.grad_year.nunique() == 1
            and all(base <= t for t in toks) and (g.match_status == "time_verified").any()):
        skipped += 1
        continue
    keep = int(g.identity_id.min())
    remap.update({int(i): keep for i in g.identity_id if i != keep})

for f in ("usaswimming_full_2016_2022_with_college.csv", "usaswimming_hs_top_times_2016_2022_with_college.csv"):
    d = read(f)
    d["original_identity_id"] = d.identity_id
    d["identity_id"] = d.identity_id.replace(remap)
    d.to_csv(path(f), index=False)
    if f.startswith("usaswimming_full"):
        full = d

E_ = read("event_bests.csv")
E_[~E_.identity_id.isin(remap)].to_csv(path("event_bests.csv"), index=False)

kept = set(remap.values())
S = S[~S.identity_id.isin(remap)].copy()
join = lambda s: "|".join(sorted(set(s.dropna().astype(str))))
for i in kept:                                   # usa_* summaries now cover both halves
    r, m = full[full.identity_id == i], S.identity_id == i
    for col, val in (("usa_lscs", join(r.lsc)), ("usa_clubs", join(r.club)), ("usa_seasons", join(r.season)),
                     ("usa_ages", join(r.age)), ("usa_n_rows", len(r)), ("usa_n_events", r.event.nunique()),
                     ("usa_best_rank_hs", r.rank_hs.min())):
        S.loc[m, col] = val
S["merged_identity"] = S.identity_id.isin(kept)
S["swimcloud_id_shared"] = S.swimcloud_id.notna() & S.duplicated("swimcloud_id", keep=False)
S.to_csv(path("swimmers_college.csv"), index=False)
print(f"merged away {len(remap)} duplicate ids into {len(kept)}; groups skipped {skipped}; "
      f"swimmers now {len(S)}; still shared {int(S.swimcloud_id_shared.sum())}")
