"""Write de-identified copies of every data file for the submission zip.

The assignment says: "Remove names and any other information that identifies people
before you submit." The files in data/ keep names (needed to link sources); this script
writes copies without identifying columns to data/deidentified/ (git-ignored).

Run from the repo root (standard library only, no installs needed):
    python tools/deidentify.py

Removed: swimmer names, SwimCloud profile IDs/URLs, match evidence, clubs, high
schools, cities, college teams, and meet names (which often contain club names).
Kept: the random `identity_id`, gender, graduation year, region (LSC/state), events,
times, FINA points, college division/conference, and all modeling targets.
Note: Q6's club features cannot be rebuilt from these copies; region (LSC) can.
"""
import csv
import gzip
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "deidentified"

# Exact column names to drop, plus any column whose name contains one of these fragments.
DROP_EXACT = {
    "name", "name_key", "swimmers", "school", "city",
    "swimcloud_url", "match_evidence",
    "club", "usa_clubs", "latest_club",
    "college_team", "college_team_id", "college_teams_all",
    "meet",
}
DROP_FRAGMENTS = ("swimcloud_id", "_meet")


def is_identifying(col: str) -> bool:
    if col == "swimcloud_id_shared":  # a True/False data-quality flag, not an ID
        return False
    return col in DROP_EXACT or any(f in col for f in DROP_FRAGMENTS)


def open_text(path: Path, mode: str):
    if path.suffix == ".gz":
        return gzip.open(path, mode + "t", encoding="utf-8", newline="")
    return open(path, mode, encoding="utf-8", newline="")


def deidentify(src: Path) -> None:
    rel = src.relative_to(DATA)
    dst = OUT / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    with open_text(src, "r") as fin, open_text(dst, "w") as fout:
        reader = csv.reader(fin)
        header = next(reader)
        keep = [i for i, c in enumerate(header) if not is_identifying(c)]
        dropped = [c for c in header if is_identifying(c)]
        writer = csv.writer(fout)
        writer.writerow([header[i] for i in keep])
        n = 0
        for row in reader:
            writer.writerow([row[i] if i < len(row) else "" for i in keep])
            n += 1
    print(f"{rel}: {n:,} rows, kept {len(keep)} of {len(header)} columns; dropped {dropped}")


def main() -> int:
    csv.field_size_limit(10**9)
    sources = sorted(p for p in DATA.rglob("*") if p.is_file()
                     and (p.name.endswith(".csv") or p.name.endswith(".csv.gz"))
                     and OUT not in p.parents)
    if not sources:
        print("No CSV files found under data/.")
        return 1
    for src in sources:
        deidentify(src)
    print(f"\nWrote de-identified copies to {OUT.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
