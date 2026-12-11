Live report: https://dhvani427.github.io/ncaa-swimming-success-prediction/

# From Pool Deck to D1: Predicting NCAA Swimming Success

**Team Data Divers** · DATA 3301, Cal Poly, Fall 2026

## Project Overview

This project explores whether high-school swimming performance can predict future success in NCAA collegiate swimming. Using data from NISCA, USA Swimming, and SwimCloud, we look for patterns in swimmers' performance, rankings, and improvement over time. We scraped high-school and club results, linked each swimmer to their SwimCloud profile and college outcome, and built models for five questions:

1. D1 participation
2. D1 Championship qualification
3. College best time in the primary event
4. College improvement
5. Whether club and region add to D1 prediction

The report is a website in `site/`, and the analysis is in Google Colab notebooks in `notebooks/`.

## Data Sources

- **NISCA:** High School All-America swimming records, 2011–2022
- **USA Swimming:** Top Times rankings for ages 14–18, seasons 2016–2022
- **SwimCloud:** swimmer profiles, performance records, and collegiate outcomes

## What each file does

```
notebooks/
  scraping/nisca_scraper.ipynb   Downloads the NISCA All-America lists (2011–2022) and cleans them into one table.
  scraping/usaswimming-scripts/  Browser-console collector for the USA Swimming top-100 lists, and combine.py (see its README).
  scraping/swimcloud-scripts/    Links USA Swimming swimmers to SwimCloud and builds data/processed/ (see its README).
  eda.py                         Exploratory data analysis for the EDA page; writes aggregates to site/src/data/eda.json.
  master_data.ipynb              Loads the linked data, feature engineering, and Questions 1–4.
  q5_club_region.ipynb           Question 5: do high-school club and region add to D1 prediction beyond performance?
explorations/                    Code for approaches we tried and dropped (see its README).
data/
  raw/usa_swimming/              USA Swimming Top Times, ages 14–18, seasons 2016–2022 (98,000 rows).
  raw/nisca/                     NISCA All-America lists, 2011–2022 (25,423 rows).
  raw/swimcloud/                 (empty: SwimCloud data is already merged into data/processed/)
  processed/                     Linked tables produced from the raw data:
    usaswimming_hs_top_times_2016_2022_with_college.csv   one swim, with the swimmer's college outcome (98,000 × 47)
    swimmers_college.csv                                  one swimmer: SwimCloud match and college outcome (15,130 × 115)
    event_bests.csv                                       one swimmer in one event: HS bests by grade, college best (57,566 × 27)
    swimmer_data_combined.csv                             one swimmer: all sources joined; used by Q1, Q2, Q5 (15,130 × 129)
    event_data_combined.csv.gz                            one swimmer in one event: all sources joined; used by Q3, Q4, Q5 (57,566 × 155)
tools/deidentify.py              Writes the de-identified data/ files from the originals (see Privacy).
site/                            The report website (Observable Framework).
requirements.txt                 Python libraries the notebooks need.
```

`event_data_combined.csv` is stored gzipped because it's 61 MB. `pandas.read_csv("event_data_combined.csv.gz")` reads it directly.

## Order to run

All notebooks were run in **Google Colab**, which has every library in `requirements.txt` preinstalled. They read data from the team's shared Google Drive folder `MyDrive/3301 Project/`, and Colab asks for permission to mount Drive on the first cell. To run them from this repo instead, upload the matching files from `data/` to that Drive folder, or change the paths in the load cells.

1. **`notebooks/scraping/nisca_scraper.ipynb`** → produces `data/raw/nisca/`.
2. **`notebooks/scraping/usaswimming-scripts/`** → produces `data/raw/usa_swimming/`. The collector runs in a signed-in browser, not Python; see that folder's README.
   Then **`notebooks/scraping/swimcloud-scripts/`** → links swimmers to SwimCloud and produces every file in `data/processed/`.
3. **`python notebooks/eda.py`** (from the repo root; needs pandas and numpy). It reruns the exploratory analysis on `data/` and writes the numbers the EDA page shows.
4. **`notebooks/master_data.ipynb`**: run top to bottom. It loads the processed tables, engineers features, then answers Questions 1–4.
5. **`notebooks/q5_club_region.ipynb`**: run top to bottom for Question 5.

Steps 3–5 only need the files in `data/processed/`, so you can skip the scraping steps (which took about 36 hours).

> **Known gap:** the second "Question 3" section of `master_data.ipynb` reads `event_best.csv` and `people.csv` from the Colab working folder. Those files aren't in `data/`. Either add them, or point that section at `event_bests.csv` / `swimmers_college.csv`.

## Running locally (optional)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt jupyter
```

The second line is for Windows; on Mac or Linux use `source .venv/bin/activate`.

## Privacy

- **The files in `data/` are de-identified.** This repo is public, so names are replaced by pseudonyms (`Swimmer KQBD`), clubs and college teams by codes (`club_0001`, `team_0001`; `Unattached` is kept), and meet names by a meet type. SwimCloud IDs and links, NISCA names and schools, and the verifying-swim evidence are removed. Every analysis in the report gives the same results on these files (Q5's club model with C = 10 differs in the third decimal; the page doesn't report it).
- The original files, with names, are needed only to rerun the linking. They are **not committed**: keep them in `data/original/` (git-ignored) and rebuild `data/` with `python tools/deidentify.py`.
- The scraping and linking steps below write the original files; point their output at `data/original/` and then run `tools/deidentify.py`.
- **Never put names, clubs, schools, or SwimCloud IDs or URLs in `site/src/data/` or in saved notebook outputs.** The website and the notebooks are public. Identify swimmers only by `identity_id`.

## The website

Requires Node.js 18+.

```bash
cd site
npm install
npm run dev      # live preview at http://127.0.0.1:3000
npm run build    # static site written to site/dist/
```

Notebook exports for the site, such as predictions and metric tables, go in `site/src/data/` as CSV or JSON.

### Report sections → site pages

| Rubric section | Page |
|---|---|
| 1. Title, 2. Introduction | `site/src/index.md` |
| 3. Data | `site/src/data.md` |
| 4. Exploratory Data Analysis | `site/src/eda.md` |
| 5. Predictive questions | `site/src/q1-d1-participation.md`, `q2-ncaa-qualification.md`, `q3-collegiate-times.md`, `q4-collegiate-improvement.md`, `q5-club-region.md` |
| 7. Decisions and reflection | `site/src/decisions.md` |
| 8. Discussion and conclusions | `site/src/discussion.md` |
| 9. Appendix | `site/src/appendix.md` |
