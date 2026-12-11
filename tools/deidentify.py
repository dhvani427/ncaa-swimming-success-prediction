"""Write de-identified copies of every data file.

The repo is public, so the files committed in data/raw/ and data/processed/ are the
output of this script. The original files (with names) are not committed: on a team
member's machine they live in data/original/ (git-ignored). To rebuild data/:

    python tools/deidentify.py [SOURCE_DATA_DIR] [OUTPUT_DIR]

Defaults: read data/original/, write data/. Needs pandas. The scraping and linking
steps produce the original files, so run them with their output in data/original/
and then run this script.

What changes, by column:
- Names (`name`, `name_key`) become a pseudonym such as "Swimmer KQBD", so code that
  selects, displays or matches on the column still runs. The same name gets the same
  pseudonym in every file. Spellings that normalize to the same name share the letters
  and differ only by a digit suffix, so name matching gives the same result as before.
- Clubs and college teams (`club`, `usa_clubs`, `latest_club`, `college_team`,
  `college_team_id`, `college_teams_all`) become consistent codes (`club_0001`,
  `team_0001`, ...). "Unattached" is kept, because it is a status, not a club.
  The same club gets the same code in every file, so club-based models give the
  same results.
- Meet names (`meet`, `hs_pb_meet`, `college_pb_meet`, `conf_final_meet`) become a
  meet type: "NCAA or college conference meet", "championship or invitational meet"
  or "other meet". Meet names often contain club or school names.
- SwimCloud links and IDs (`swimcloud_url`, `swimcloud_id*`, `match_evidence`) are
  blanked; the True/False flag `swimcloud_id_shared` is kept.
- NISCA lists: `swimmers`, `school` and `city` are dropped (they hold names and schools),
  and `state` is blanked where it isn't a two-letter state (shifted 2019-2022 rows put
  the school name there).

Kept: identity_id, gender, graduation year, region (LSC/state), events, times, dates,
FINA points, college division/conference, and every modeling target.
"""
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "original"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data"

NAME_COLS = {"name", "name_key"}
CLUB_COLS = {"club", "usa_clubs", "latest_club"}
TEAM_COLS = {"college_team", "college_team_id", "college_teams_all"}
MEET_COLS = {"meet", "hs_pb_meet", "college_pb_meet", "conf_final_meet"}
BLANK_COLS = {"swimcloud_url", "match_evidence"}
NISCA_DROP = {"swimmers", "school", "city"}

COLLEGE_MEET = re.compile(r"NCAA|\bDI\b|B1G|Big Ten|Big 12|\bSEC\b|\bACC\b|PAC.?12|Ivy|Conference|\bAAC\b|American Ath",
                          re.I)
BIG_MEET = re.compile(r"champ|invit", re.I)


def meet_type(m):
    if pd.isna(m):
        return m
    if COLLEGE_MEET.search(m):
        return "NCAA or college conference meet"
    if BIG_MEET.search(m):
        return "championship or invitational meet"
    return "other meet"


def name_key(n):
    """Same normalization as notebooks/eda.py and the preliminary notebook."""
    n = unicodedata.normalize("NFKD", str(n)).encode("ascii", "ignore").decode("ascii").lower()
    return " ".join(re.sub(r"[^a-z ]", "", n).split())


def letters(i):
    s = ""
    for _ in range(4):
        i, r = divmod(i, 26)
        s = chr(65 + r) + s
    return s


class NameCoder:
    """Each normalized name gets a letter code ("Swimmer KQBD"); other spellings of the same
    normalized name get a digit suffix ("Swimmer KQBD 2"), which the normalization strips.
    So name-based matching (eda.py tracks swimmers across seasons this way) and the count
    of distinct names come out exactly as with the real names."""

    def __init__(self):
        self.keys, self.spellings = {}, {}

    def __call__(self, v):
        if pd.isna(v):
            return v
        k = name_key(v)
        code = self.keys.setdefault(k, letters(len(self.keys)))
        variants = self.spellings.setdefault(k, {})
        n = variants.setdefault(str(v), len(variants))
        return f"Swimmer {code}" + (f" {n + 1}" if n else "")

    def key(self, v):
        if pd.isna(v):
            return v
        return name_key(self(v))


class Coder:
    """Same value -> same code, across every file."""

    def __init__(self, prefix, keep=()):
        self.prefix, self.keep, self.codes = prefix, set(keep), {}

    def one(self, v):
        v = str(v).strip()
        if v in self.keep or v == "":
            return v
        if v not in self.codes:
            self.codes[v] = f"{self.prefix}_{len(self.codes) + 1:04d}"
        return self.codes[v]

    def __call__(self, v, sep="|"):
        if pd.isna(v):
            return v
        return sep.join(self.one(x) for x in str(v).split(sep))


clubs, teams, names = Coder("club", keep={"Unattached"}), Coder("team"), NameCoder()


def is_swimcloud_id(c):
    return c.startswith("swimcloud_id") and c != "swimcloud_id_shared"


def clean(df):
    df = df.copy()
    for c in df.columns:
        if c == "name":
            df[c] = df[c].map(names)
        elif c == "name_key":
            df[c] = df[c].map(names.key)
        elif c in CLUB_COLS:
            df[c] = df[c].map(clubs)
        elif c in TEAM_COLS:
            df[c] = df[c].map(lambda v: teams(str(int(v)) if isinstance(v, float) and v == v and c == "college_team_id" else v))
        elif c in MEET_COLS:
            df[c] = df[c].map(meet_type)
        elif c in BLANK_COLS or is_swimcloud_id(c):
            df[c] = pd.NA
    if "swimmers" in df.columns and "state" in df.columns:
        # NISCA 2019-2022 rows have shifted fields: "state" sometimes holds the school name.
        df["state"] = df["state"].where(df["state"].astype(str).str.fullmatch(r"[A-Z]{2}"))
    return df.drop(columns=[c for c in NISCA_DROP if c in df.columns])


def main():
    # Sort so codes are assigned the same way on every run.
    files = sorted(p for p in SRC.rglob("*") if p.is_file() and (p.name.endswith(".csv") or p.name.endswith(".csv.gz"))
                   and not {"original", "deidentified"} & set(p.relative_to(SRC).parts))
    for f in files:
        rel = f.relative_to(SRC)
        df = pd.read_csv(f, low_memory=False)
        out = clean(df)
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(dst, index=False)
        print(f"{rel}: {len(out):,} rows x {out.shape[1]} columns")
    print(f"\n{len(names.keys):,} names, {len(clubs.codes):,} clubs and {len(teams.codes):,} college teams coded. Wrote {OUT}")


if __name__ == "__main__":
    main()
