---
title: Appendix
---

# Appendix

## Data dictionaries

These are the datasets we built. In the copies in our repository, columns that identify a person are de-identified by `tools/deidentify.py`: names become pseudonyms (`Swimmer KQBD`), clubs and college teams become codes (`club_0001`, `team_0001`), meet names become a meet type, and SwimCloud IDs and links are removed. The same name, club or team gets the same code in every file, so every analysis gives the same results.

FINA points, used throughout, put times from different events on one scale: points = 1000 × (base time ÷ time)³, so faster times score higher. SwimCloud provides them for most swims; for the rest we computed them from a base time per gender and event, calibrated from swims that had points.

<span id="appendix-table-1"></span>

### A1. USA Swimming top times (`data/raw/usa_swimming/usaswimming_hs_top_times_2016_2022.csv`)

One row per swim on a top-100 list: one swimmer's best time in one event, season and age. 98,000 rows × 19 columns, no missing values.

| Column | Type | Meaning |
|---|---|---|
| `season` | integer | Season year, 2016–2022. The 2016 season runs from September 1, 2015 to August 31, 2016. |
| `season_start`, `season_end` | date | First and last day of the season. |
| `gender` | text | Female or Male. |
| `event` | text | Distance and stroke, e.g. `100 FR` (FR free, BK back, BR breast, FL fly, IM individual medley). 14 events. |
| `course` | text | Always `SCY` (short course yards). |
| `age_filter` | integer | The age list the row comes from, 14–18. |
| `rank_in_age` | integer | Place on that age list, 1–100. |
| `name` | text | Swimmer's name (a pseudonym in our repository). |
| `age` | integer | Swimmer's age at the swim. |
| `lsc` | text | Local Swimming Committee (USA Swimming region), e.g. `CA`. `US` appears for unattached swimmers. |
| `club` | text | Club (a code in our repository), or `Unattached`. |
| `time` | text | Time as shown, e.g. `1:45.32`. |
| `relay_leadoff` | true/false | Swum as the first leg of a relay. |
| `time_standard` | text | Highest USA Swimming standard met, e.g. `Winter Jrs`, `AAAA`, `Futures`. |
| `meet` | text | Meet name (in our repository, the meet type: NCAA or college conference, championship or invitational, or other). |
| `team_usa_eligible` | Yes/No | Eligible to represent the U.S. |
| `time_seconds` | number | `time` in seconds. |
| `rank_hs` | integer | Rank of the time among all ages 14–18 in the same season, gender and event, 1–500. |

**Table 1.** USA Swimming top-times columns.

<span id="appendix-table-2"></span>

### A2. Swimmer dataset (`data/processed/swimmer_data_combined.csv`)

One row per swimmer identity. 15,130 rows × 129 columns. Used by Q1, Q2 and Q5. "Missing" counts are out of 15,130; the 1,007 swimmers without an accepted SwimCloud match are missing every SwimCloud column.

| Column(s) | Meaning | Missing |
|---|---|---:|
| **Identity** | | |
| `identity_id` | Our ID for one swimmer, built from normalized name, gender and birth year. | 0 |
| `name`, `name_key` | Name, and the lowercase name without accents or punctuation used for matching (pseudonyms in our repository). | 0 |
| `gender` | Female or Male. | 0 |
| `merged_identity` | This ID absorbed duplicate IDs for the same person (86 duplicates merged). | 0 |
| **From USA Swimming** | | |
| `usa_lscs`, `usa_clubs` | Every LSC and club (coded) the swimmer appears under. | 0 |
| `usa_seasons`, `usa_ages` | Seasons and ages with a top-100 swim. | 0 |
| `usa_n_rows`, `usa_n_events` | Number of top-100 rows and distinct events. | 0 |
| `usa_best_rank_hs` | Best `rank_hs` (1–500) across all rows. | 0 |
| `usa_hs_rows`, `usa_hs_events`, `usa_best_rank_in_age` | The same counts and best age-list place, using only swims before high-school graduation. | 1,766 |
| `usa_hs_n_clubs`, `usa_hs_n_lscs` | Number of clubs and LSCs during high school. | 1,766 |
| `latest_lsc`, `latest_club` | LSC and club on the swimmer's most recent dated high-school swim. Missing if any high-school swim was undated or the latest date had two clubs. | 5,340 / 5,350 |
| **SwimCloud match** | | |
| `match_status` | `time_verified`, `attribute_match`, `ambiguous_or_unverified` or `not_found` (see [Data](./data)). | 0 |
| `swimcloud_id`, `swimcloud_url`, `match_evidence` | The matched profile, and the swim that verified it (empty in our repository). | 1,007+ |
| `n_search_candidates`, `search_saturated` | Number of SwimCloud profiles the search found, and whether a search returned the maximum 10 (so the right profile might have been cut off). | 0 |
| `swimcloud_id_shared` | Two of our identities matched the same profile. | 0 |
| `sc_gradhs`, `sc_gradcollege`, `sc_state`, `sc_country` | High-school and college graduation years, state and country listed on the profile. | 1,192+ |
| `grad_year` | High-school graduation year we used. | 1,007 |
| `grad_year_source` | Where `grad_year` came from: the profile (`swimcloud_gradhs`), the first college swim (`first_college_swim`), or the middle of the range implied by USA Swimming ages (`usa_age_midpoint`). | 1,007 |
| `hs_cutoff` | August 1 of `grad_year`. Swims before it count as high school; college swims on or after it count as college. | 1,007 |
| `n_swims_raw`, `n_swims_dropped_age_mismatch` | Swims on the profile, and swims dropped because the age didn't fit this swimmer. | 1,007 |
| `merged_profile_suspected` | More than 5% of the profile's swims were dropped for age, so it may mix two people. Most questions exclude these swimmers. | 1,007 |
| `n_college_swims_before_cutoff` | College-team swims dated before `hs_cutoff` (a data-quality check). | 1,007 |
| **College outcome** | | |
| `competed_college` | Has at least one college-team swim after `hs_cutoff`. | 1,007 |
| `college_team`, `college_team_id`, `college_teams_all` | Main college team (the one with the most swims) and all college teams (coded). | 2,853+ |
| `n_college_teams` | Number of college teams. | 1,007 |
| `college_division` | Main team's division: `D1`, `D2`, `D3`, `NAIA`, `NJCAA`, or missing if unknown. | 2,939 |
| `college_division_source` | Where the division came from: the team page, NCAA Championship results, or D1 conference meets. | 2,853 |
| `college_conference` | Main team's conference. | 3,194 |
| `competed_ncaa`, `competed_ncaa_d1` | Any college team was NCAA (D1–D3) / D1. **`competed_ncaa_d1` is the Q1 target.** | 1,007 |
| `college_first_season`, `college_last_season`, `n_college_seasons`, `n_college_swims` | Span and amount of college swimming. | 1,007+ |
| `ncaa_d1_champs_individual`, `ncaa_d2_champs_individual`, `ncaa_d3_champs_individual` | Swam an individual event at that division's NCAA Championships. **The D1 column is the Q2 target.** | 1,007 |
| `ncaa_champs_events`, `ncaa_champs_years` | Events and years swum at NCAA Championships. | 12,805 |
| `ncaa_cut_titles` | NCAA qualifying standards SwimCloud lists for the swimmer's college swims. | 8,217 |
| `conf_final_level`, `conf_final_best_place`, `conf_final_event`, `conf_final_year`, `conf_final_meet` | Best individual final at a college conference championship: A (places 1–8), B (9–16), C (17–24), or `none_observed`. | 2,853+ |
| `n_conf_A_finals`, `n_conf_B_finals`, `n_conf_C_finals` | Number of conference A, B and C finals. | 2,853 |
| **High-school events** | | |
| `top_event_1` … `top_event_3` | The swimmer's three best high-school events by FINA points (the 1000 free is left out because it isn't swum at college championships). | 1,454+ |
| `top_event_k_hs_pb`, `top_event_k_hs_fina`, `top_event_k_college_pb`, `top_event_k_n_college_swims`, `top_event_k_improvement_pct` | For each of those events: high-school best (seconds and FINA points), college best, college swims, and % improvement. | 1,454+ |
| `primary_event` | `top_event_1`. | 1,454 |
| `primary_hs_pb`, `primary_senior_pb`, `primary_hs_trend_pct_per_year`, `primary_hs_pb_grade`, `primary_college_pb`, `primary_n_college_swims`, `primary_improvement_pct`, `primary_improved_in_college` | The event-level columns in [Table 3](#appendix-table-3) for the primary event. | 1,454+ |
| `primary_stroke`, `primary_dist_group` | Stroke and distance group (sprint 50–100, middle 200, distance 400+) of the primary event. | 1,454 |
| `primary_stroke_FR` … `primary_dist_distance` | One-hot (0/1) versions of those two. | 1,454 |
| `top3_stroke_FR` … `top3_dist_distance` | 1 if any of the top three events has that stroke or distance group. | 1,454 |
| `n_strokes_top3` | Number of different strokes among the top three events. | 1,454 |
| `hs_best_fina_FR` … `hs_best_fina_distance` | Best high-school FINA points in each stroke and distance group. Missing = no high-school swim in that group. | 3,622–11,180 |
| `n_hs_events` | Number of events with a high-school best. | 1,007 |
| `college_best_event`, `college_best_event_pb`, `college_best_event_fina` | The swimmer's best college event by FINA points. | 2,858 |
| **From NISCA** (candidate matches; see [Data](./data)) | | |
| `nisca_records`, `nisca_events`, `nisca_best_place` | Individual All-America listings, distinct events, and best place. Missing = no matched listing. | 11,305 |
| `nisca_relay_records`, `nisca_relay_events`, `nisca_relay_best_place` | The same for relays. | 11,775 |

**Table 2.** Swimmer dataset columns.

<span id="appendix-table-3"></span>

### A3. Swimmer-event dataset (`data/processed/event_data_combined.csv.gz`)

One row per swimmer per event the swimmer swam. 57,566 rows × 155 columns. Used by Q3, Q4 and Q5. It has every swimmer column from [Table 2](#appendix-table-2), plus these event columns:

| Column | Meaning | Missing |
|---|---|---:|
| `event`, `distance`, `stroke`, `dist_group` | The event, e.g. `200 FL`, 200, `FL`, `middle`. | 0 |
| `n_hs_swims`, `n_college_swims_event` | Legal individual swims in this event in high school and in college. | 0 |
| `hs_pb_seconds`, `hs_pb_date`, `hs_pb_meet` | High-school best time, its date, and meet (meet type in our repository). | 2,086 |
| `hs_pb_fina`, `hs_pb_fina_source` | FINA points of the high-school best, and whether SwimCloud gave them or we computed them. | 2,086 |
| `hs_pb_grade` | Grade (9–12) the high-school best was set in. | 3,430 |
| `hs_pb_grade9` … `hs_pb_grade12` | Best time in each grade's school year (August 1 to July 31). | 8,388–11,021 |
| `senior_pb_seconds` | Same as `hs_pb_grade12`. | 10,593 |
| `hs_trend_pct_per_year` | Slope of best time against grade, as % of the earliest time per year. Positive = getting faster. Needs at least two grades. | 5,180 |
| `college_pb_seconds`, `college_pb_date`, `college_pb_meet`, `college_pb_fina` | College best time, date, meet (meet type in our repository) and FINA points. | 12,592 |
| `improvement_pct` | 100 × (high-school best − college best) ÷ high-school best. Positive = faster in college. **The Q4 target.** | 14,668 |
| `improved_in_college` | College best is faster than high-school best. | 14,668 |
| `hs_event_rank` | Rank of this event among the swimmer's events by high-school FINA points (1 = primary event). | 5,846 |
| `swimcloud_id_event`, `swimcloud_id_swimmer` | SwimCloud IDs (empty in our repository). | 0 |

**Table 3.** Event columns of the swimmer-event dataset. Relay legs, disqualified swims and flagged swims are excluded from every best time.

### A4. Modeling tables

Each question builds its modeling table from the datasets above and defines its own features on its page: [Q1](./q1-d1-participation), [Q2](./q2-ncaa-qualification), [Q3, Table 2](./q3-collegiate-times#q3-table-2), [Q4, Table 2](./q4-collegiate-improvement#q4-table-2) and [Q5](./q5-club-region). Q1 and Q2 share one swimmer-level table, built in `master_data.ipynb` by summarizing each swimmer's events:

<span id="appendix-table-4"></span>

| Column | Built from | Meaning |
|---|---|---|
| `max_hs_fina` | max of `hs_pb_fina` | FINA points of the swimmer's best high-school swim. |
| `best_pctile_class` | min of `hs_pb_pctile_class` | Best rank within event, gender and graduating class, as a percentile (0 = fastest). |
| `best_usa_rank` | min of `usa_best_rank_hs` | Best USA Swimming rank across ages (1–500). |
| `mean_trend_pct_per_year` | mean of `hs_trend_pct_per_year` | Average high-school improvement rate across events. |
| `mean_gain_11_12_pct` | mean of `gain_11_12_pct` | Average % improvement from 11th to 12th grade. |
| `n_hs_events`, `nisca_records`, `nisca_best_place` | swimmer columns | Versatility and All-America record. |
| `competed_d1`, `made_ncaa_champs` | `competed_ncaa_d1`, `ncaa_d1_champs_individual` | Targets for Q1 and Q2. |

**Table 4.** Swimmer-level modeling table for Q1 and Q2 (swimmers who graduated in 2022 or earlier).

## Dropped approaches

Each question page lists the approaches it tried and why it kept or dropped them. This table collects them in one place.

<span id="appendix-table-5"></span>

| Question | Tried and dropped | Why | Details |
|---|---|---|---|
| Before the questions | Predicting next-season improvement from the USA Swimming lists (linear regression and KNN) | Beat the baseline by only about 16%, and a third of swimmers drop off the lists each season, so the target is biased | [EDA](./eda#a-first-model-and-why-we-moved-on) |
| Q1 | Full profile (trend, versatility, All-America record) instead of speed level only; KNN; linear SVM; random 80/20 split | Full profile didn't improve cross-validated macro F1; logistic regression on level only scored highest; the random split was kept only as a robustness check | [Q1, Approaches tried](./q1-d1-participation#approaches-tried) |
| Q2 | Logistic regression and linear SVM (level only and full profile); class balancing for logistic regression; a lower probability cutoff | KNN (K = 5) won cross-validation; balancing lowered F1; the cutoff was only examined on the test set, so it wasn't used | [Q2, Approaches tried](./q2-ncaa-qualification#approaches-tried) |
| Q3 | Linear regression and KNN; defining the primary event as the one that was best in the most high-school years; retraining without each feature group | The random forest scored best; the two event definitions agreed for 75% of swimmers; no smaller feature set beat the full model by more than fold-to-fold noise | [Q3, Approaches tried](./q3-collegiate-times#approaches-tried) |
| Q4 | Dropping rows with missing values; "was missing" indicator columns; raw seconds instead of FINA points; gradient boosting; a yes/no "improved" target; adding college division | See the Q4 page for each | [Q4, Approaches tried](./q4-collegiate-improvement#approaches-tried) |
| Q5 | KNN; adding region, individual clubs, or rare clubs grouped together; logistic regression without the trend feature | KNN scored lower than weighted logistic regression for every feature set; adding region or club didn't consistently improve on performance alone | [Q5, Approaches tried](./q5-club-region#approaches-tried) |

**Table 5.** Approaches we tried and dropped, by question.
