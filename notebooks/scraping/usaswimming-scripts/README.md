# USA Swimming scrapers

These scripts collected `data/raw/usa_swimming/usaswimming_hs_top_times_2016_2022.csv` from the [USA Swimming Top Times leaderboard](https://data.usaswimming.org/leaderboards/top-times).

| Step | File | What it does |
|---|---|---|
| 1 | `usaswimming_hs_collector.js` | Downloads every top-100 list for seasons 2016–2022, both genders, 14 short-course-yards events, and single ages 14–18 (980 lists). Saves one CSV per season and gender. |
| 2 | `combine.py` | Joins the 14 CSVs into the raw file and adds `time_seconds` and `rank_hs`. |
| – | `usaswimming_college_collector.js` | The same collector for ages 19–22, seasons 2017–2023. **Not used in the analysis:** college outcomes come from SwimCloud instead, and its output isn't in `data/`. |

## How the collectors work

They are not Python. Each is pasted into the browser's developer console on a `data.usaswimming.org` page while signed in to a USA Swimming account; the full top-100 lists are only shown to signed-in users.

- **One list per request.** For each season, gender, event and age, the script opens the leaderboard URL (`eventId`, `course=SCY`, `competitionGenderTypeId`, `seasonKey`, `minAge` = `maxAge` = the age) in a hidden frame, waits until the table stops changing, and reads its rows.
- **Fields saved:** the list's season, gender, event and age; and for each row the rank, name, age, LSC, club, time, relay lead-off flag (a trailing `r` on the time), time standard, meet, and Team USA eligibility.
- **Polite pacing.** It waits 60 seconds between lists, so a full run takes at least 16 hours. If the site says "Too many requests" or a page times out, it pauses for 30 minutes (5 for a time-out in the college script) and stops after four pauses in a row. It also stops if the account is signed out.
- **Resumable.** Every finished list is stored in the browser's IndexedDB (`swimScrape` or `swimCollege`), so pasting the script again continues where it stopped. Progress is in `window.__swim3` / `window.__swimC`.
- **Output.** When a season and gender is complete, the browser downloads `usaswimming_hs_<season>_<gender>.csv`.

## Run

1. Sign in at data.usaswimming.org, open the Top Times page, open the developer console, paste `usaswimming_hs_collector.js`, and leave the tab open.
2. Put the downloaded CSVs in one folder, then from the repo root:

   ```
   python notebooks/scraping/usaswimming-scripts/combine.py <that folder>
   ```

   It prints how many lists don't have exactly 100 rows (should be 0).

`python notebooks/scraping/usaswimming-scripts/combine.py --check` recomputes the two added columns from the committed raw file and confirms they match.

The collected file holds swimmers' names and clubs, so the copy committed here is de-identified by `tools/deidentify.py` (names become pseudonyms, clubs become codes, meet names become a meet type). The website only shows aggregates and `identity_id`s.
