# SwimCloud linking and collection

These scripts link every swimmer in the USA Swimming top-times file to a SwimCloud profile, download
that profile's dated short-course-yards swim history and college team, and build the tables in
`data/processed/`. Run by Samson Chang, November 12 – December 5, 2026.

## Files, in run order

| Step | File | What it does |
|---|---|---|
| 1 | `build_identities.py` | Groups the USA Swimming rows into swimmers (same normalized name, sex and birth year within one year; split by region when two people clearly share a name). Writes `identities.csv` and `identity_rows.csv`. |
| 2 | `sc_collect.py` (run via `run_collect.sh`) | For each swimmer: search SwimCloud by name and sex, rank candidates, **verify** a candidate by finding one of the swimmer's USA times (same event, within 0.01 s, same season) in their history, then download every swim in their events and their college teams' divisions. One JSON checkpoint per swimmer in `sc_out/`; resumable. Uses `sc_stealth.py` for all requests. |
| – | `sc_stealth.py` | HTTP client: one headless browser session gets Cloudflare clearance, then plain HTTP requests reuse it. One shared rate limiter for all workers (1.2–8 s between requests, slows down on every "too many requests" reply). Every response is cached in `sc_cache/`, so nothing is fetched twice. A 403 on a team page is accepted as refused and not retried. |
| 3 | `sc_build.py` | Turns the checkpoints into `swimmers_college.csv`, `event_bests.csv` and the USA file with college columns. Sets the high-school / college cutoff (August 1 of graduation year), drops relay legs, disqualifications and flagged swims, and flags merged profiles. |
| 4 | `add_identities.py`, `extend_offline.py` | For the larger 2016–2022 USA file (98,000 rows): link new rows to swimmers already searched (name, birth year, region), and add identities for the rest so step 2 can search them. |
| 5 | `merge_duplicates.py` | Merges identities that turned out to be the same SwimCloud swimmer (86 cases). |
| – | `rebuild.sh` | Runs steps 3–5 again from the saved checkpoints, with no network access. |

## Libraries

Besides `requirements.txt`: `scrapling` (with its patchright browser), `curl_cffi`, and `pandas`.
The run took about 2 days in two parts (1 worker, later 4 workers sharing one rate limiter).

## Not in the repo

- `sc_cache/` (3 GB, every raw response) and `sc_out/` (1.4 GB, one checkpoint per swimmer) are too
  large for GitHub. The tables they produce are in `data/processed/`.
- Paths in the scripts assume the original working folder: the scripts in `crawler/`, the USA file one
  level up, and outputs written to `../swimcloud_outputs/`.

Early approaches we abandoned (a polite client that was blocked, a Selenium probe, a recruiting-rankings
matcher) are in `explorations/swimcloud_early_attempts/`.
