#!/usr/bin/env python3
"""Attach already-collected SwimCloud data to the larger 2016-2022 USA file. NO network.

Writes new files only; existing outputs and identity ids are left untouched.
"""
import glob, json, os
import pandas as pd
import sc_build as B
from build_identities import norm

NEW = os.path.join(B.ROOT, "incoming", "usaswimming_hs_top_times_2016_2022 (1).csv")
OUT = os.path.join(B.OUTDIR, "usaswimming_full_2016_2022_with_college.csv")
KEY = ["season", "gender", "event", "course", "age_filter", "age", "name", "time", "meet"]

n = pd.read_csv(NEW)
old = pd.read_csv(os.path.join(B.OUTDIR, "usaswimming_hs_top_times_2016_2022_with_college.csv"))
S = pd.read_csv(os.path.join(B.OUTDIR, "swimmers_college.csv"))
idents = pd.read_csv(os.path.join(B.HERE, "identities.csv")).set_index("identity_id", drop=False)

assert not old.duplicated(KEY).any()
exact = n[KEY].merge(old[KEY + ["identity_id"]], on=KEY, how="left")["identity_id"]
assert len(exact) == len(n)

old["c"] = old.season - old.age
cohorts = old.groupby("identity_id").c.agg(["min", "max"])
grad = S.set_index("identity_id").grad_year
lscs = old.groupby("identity_id").lsc.agg(set)
people = {}
for i, r in idents[idents.index.isin(cohorts.index)].iterrows():   # run-1 ids only
    people.setdefault((r.nn, r.gender), []).append(i)

ids, how = [], []
for r, e in zip(n.itertuples(), exact):
    if pd.notna(e):
        ids.append(int(e)); how.append("original_row"); continue
    c = r.season - r.age
    cands = []
    for i in people.get((norm(r.name), r.gender), []):
        lo, hi = cohorts.loc[i]
        g = grad.get(i)
        if (17 <= g - c <= 19) if pd.notna(g) else (max(hi, c) - min(lo, c) <= 1):
            cands.append(i)
    same = [i for i in cands if r.lsc in lscs[i]]
    pick = same if same else cands
    if len(pick) == 1:
        ids.append(pick[0]); how.append("name_cohort_lsc" if same else "name_cohort_other_lsc")
    else:
        ids.append(None); how.append("ambiguous" if pick else "new_swimmer")
rmf = os.path.join(B.HERE, "identity_rows_full_new.csv")
if os.path.exists(rmf):                      # swimmers added for run 2
    for x in pd.read_csv(rmf).itertuples():
        ids[x.row_index], how[x.row_index] = x.identity_id, "run2_identity"
n["identity_id"] = pd.array(ids, dtype="Int64")
n["link_method"] = how

recs = {}
for p in glob.glob(os.path.join(B.HERE, "sc_out", "*.json")):
    r = json.load(open(p)); recs[r["identity_id"]] = r
B.calibrate_points(recs, idents)
B.resolve_team_divisions(recs)
need = set(n.identity_id.dropna())
ctx = {i: B.derive(idents.loc[i].to_dict(), recs[i])[2] for i in need if i in recs}

added = [c for c in old.columns if c not in n.columns and c not in
         ("c", "sc_swim_date", "sc_swim_orgcode", "usa_time_swum_after_hs", "is_hs_time")]
cols = ["identity_id"] + [c for c in added if c in S.columns]
S2 = S[cols].astype({"identity_id": "Int64"})
a = n.merge(S2, on="identity_id", how="left")
a["match_status"] = a.match_status.fillna("not_yet_searched")

date, org, post = [], [], []
for r in a.itertuples():
    c = ctx.get(r.identity_id) if pd.notna(r.identity_id) else None
    hit = None
    if c and c.get("idx"):
        d, s = r.event.split()
        for x in c["idx"].get((int(d), B.STROKE_CODE[s]), []):
            if x.get("seconds") is not None and abs(x["seconds"] - r.time_seconds) <= 0.011 \
                    and f"{r.season-1}-09-01" <= x["dateofswim"] <= f"{r.season}-08-31":
                hit = x; break
    date.append(hit and hit["dateofswim"]); org.append(hit and hit.get("orgcode"))
    post.append(None if not hit else B.d_(hit["dateofswim"]) >= c["cutoff"])
a["sc_swim_date"], a["sc_swim_orgcode"], a["usa_time_swum_after_hs"] = date, org, post
pf = a.usa_time_swum_after_hs
a["is_hs_time"] = (a.age <= 16) | ((a.age == 17) & (pf != True)) | ((a.age == 18) & (pf == False))
a.to_csv(OUT, index=False)

# swimmers still needing college data
rest = a[a.identity_id.isna()]
todo = (rest.groupby(["name", "gender"]).agg(
    seasons=("season", lambda s: "|".join(map(str, sorted(set(s))))),
    clubs=("club", lambda s: "|".join(sorted(set(s.dropna().astype(str))))),
    n_rows=("season", "size"), link_method=("link_method", "first")).reset_index())
todo.to_csv(os.path.join(B.OUTDIR, "swimmers_still_needed.csv"), index=False)

print(a.shape)
print(a.link_method.value_counts())
print("match_status", a.match_status.value_counts().to_dict())
k = a[a.link_method.str.startswith("name_")]
print("swim confirmed on SwimCloud, by link:", k.groupby("link_method").sc_swim_date.apply(lambda s: round(s.notna().mean(), 3)).to_dict())
print("rows with college flag", int(a.competed_college.eq(True).sum()), "| still needed name+gender:", len(todo))
