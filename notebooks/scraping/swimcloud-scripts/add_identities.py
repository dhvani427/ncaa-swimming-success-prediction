#!/usr/bin/env python3
"""Append identities for rows of the full file that no run-1 identity covers. Ids 1-6665 unchanged."""
import os, tempfile
import pandas as pd
import build_identities as I

H = I.HERE
a = pd.read_csv(os.path.join(H, "..", "swimcloud_outputs", "usaswimming_full_2016_2022_with_college.csv"))
full = pd.read_csv(os.path.join(H, "..", "incoming", "usaswimming_hs_top_times_2016_2022 (1).csv"))
old = pd.read_csv(os.path.join(H, "identities.run1.bak.csv"))
rest = full[a.identity_id.isna()]
with tempfile.TemporaryDirectory() as t:
    rest.to_csv(os.path.join(t, "src.csv"), index=False)
    I.SRC, I.OUT, I.HERE = os.path.join(t, "src.csv"), os.path.join(t, "ids.csv"), t
    I.main()
    new = pd.read_csv(I.OUT)
    rm = pd.read_csv(os.path.join(t, "identity_rows.csv"))
off = int(old.identity_id.max())
new["identity_id"] += off
rm["identity_id"] += off
rm["row_index"] = rest.index.to_numpy()[rm.row_index]
pd.concat([old, new]).to_csv(os.path.join(H, "identities.csv"), index=False)
rm.to_csv(os.path.join(H, "identity_rows_full_new.csv"), index=False)
print("added", len(new), "rows mapped", len(rm), "of", len(rest))
