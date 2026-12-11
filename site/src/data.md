---
title: Data
---

# Data

## Data provenance and collection

We combined swimming records from USA Swimming, the National Interscholastic Swim Coaches Association (NISCA), and SwimCloud. USA Swimming provided age-group times and rankings, NISCA provided high-school All-America results, and SwimCloud provided swimmer profiles, meet results, and college-team information.

We cleaned and linked these sources to create two final datasets: one with one row per swimmer and another with one row per swimmer and event.

| Source | Information collected | Collection method |
|---|---|---|
| [USA Swimming Top Times](https://data.usaswimming.org/leaderboards/top-times) | Times, age-group rankings, events, clubs, and Local Swimming Committees (LSCs) | A browser script downloaded each top-100 list (season × gender × event × age) and saved the rows as CSV. |
| [NISCA All-America lists](https://niscaonline.org/index.php/award-programs/all-america-swimming) | Individual and relay results, placements, swimmers, and schools | A Python script retrieved annual event tables and combined them into a CSV. |
| [SwimCloud](https://www.swimcloud.com/) | Swimmer profiles, selected swim results, graduation years, and college teams and divisions | Python scripts searched for matching profiles and collected available results and team information. |

### USA Swimming

The USA Swimming source file contains top-times records for the 2016–2022 seasons, covering swimmers ages 14–18. The linked version used in our analysis contains 98,000 rows.

These records represent swimmers appearing in the collected age-group lists; they are not a census of all high-school swimmers. Some age-eligible times may have been recorded during college, so we used the `is_hs_time` indicator when creating high-school performance and affiliation summaries.

We collected the lists from the [USA Swimming Top Times leaderboard](https://data.usaswimming.org/leaderboards/top-times), which shows the 100 fastest short-course-yards times for one event, season, gender, and age. The full lists are visible only to signed-in users, so we ran a JavaScript script in the browser console while signed in to a USA Swimming account.

| Setting | Values |
|---|---|
| Seasons | 2016–2022 (each runs September 1 to August 31) |
| Genders | Female, Male |
| Events | 50, 100, 200, 500, 1000, 1650 free; 100, 200 back, breast, and fly; 200, 400 IM (14 events) |
| Ages | 14, 15, 16, 17, 18, one list per age |
| Lists | 7 × 2 × 14 × 5 = 980 lists of 100 swims = 98,000 rows |

For each list, the script opened the leaderboard page, waited for the table to finish loading, and saved every row: rank, name, age, LSC, club, time, time standard, meet, and Team USA eligibility. A trailing "r" on a time marks a relay lead-off, which we stored as a separate `relay_leadoff` flag.

A Python script then combined the 14 season-and-gender files into one CSV and added two columns: `time_seconds`, the time as a number, and `rank_hs`, the time's rank among all ages 14–18 in the same season, gender, and event (1–500). Every one of the 980 lists has exactly 100 rows.

The scripts are in `notebooks/scraping/usaswimming-scripts/` in the repository.

### NISCA

We collected boys’ and girls’ All-America swimming results for 2011–2022 from [NISCA’s All-America swimming lists](https://niscaonline.org/index.php/award-programs/all-america-swimming). We used Python to retrieve the published event tables by year and gender, then cleaned and combined them into one CSV.

The resulting file contains 25,423 results: 19,033 individual results and 6,390 relay results. It includes placements, times, swimmers, schools, and, where available, city and state.

These records include swimmers appearing in the published All-America lists, not every high-school swimmer. Because NISCA records did not contain the project’s swimmer ID, linking them to swimmer profiles required a separate matching process.

### SwimCloud

We used Python scripts to search [SwimCloud](https://www.swimcloud.com/) for profiles corresponding to swimmers in the USA Swimming dataset. The scripts searched by name and gender, assessed candidate profiles, and collected available profile information, college-team information, and short-course-yards results for selected events.

The scripts saved a checkpoint for each searched swimmer identity and processed those checkpoints into swimmer-level and event-level files. The collection does not necessarily capture every swim or college team. Missing profiles, unavailable team pages, and unknown team divisions can also produce incomplete records.

## Data structure

<style>
  #observablehq-main table td:first-child code {
    overflow-wrap: anywhere;
  }

  #observablehq-main table td:first-child {
    min-width: 13em;
    max-width: 20em;
  }
</style>

The final analysis files were built from four intermediate files:

| File | One row represents | Main fields used | Size | Quality issues |
|---|---|---|---|---|
| `niscaa.csv` | One individual or relay result | Year, gender, event, place, time, swimmers, and school | 25,423 × 10 | Some individual fields were shifted; some grades and location fields were missing. Relay rows contain multiple swimmers. |
| `usaswimming_hs_top_times_2016_2022_with_college.csv` | One ranked swim record | Season, event, rank, time, club, LSC, swimmer ID, and high-school-time flag | 98,000 × 47 | Some swim dates were missing; some age-eligible times were recorded during college. |
| `swimmers_college.csv` | One swimmer identity | Match status, graduation year, college team and division, participation, and championship outcomes | 15,130 × 115 | Some profiles were unmatched or uncertain; some college teams or divisions could not be identified. |
| `event_bests.csv` | One swimmer in one event | Grade-level high-school bests, high-school trend, college best, and improvement | 57,566 × 27 | Some grade-level or college times were missing; some values required review. |

The final files were:

| File | One row represents | Size | Main use |
|---|---|---|---|
| `swimmer_data_combined.csv` | One swimmer | 15,130 × 129 | Swimmer-level outcomes, including D1 participation |
| `event_data_combined.csv` | One swimmer in one event | 57,566 × 155 | Event-level college times and improvement |

The swimmer-level file retains swimmers with missing summaries. The event-level file includes only swimmers who had an event-bests record.

A data dictionary defining the variables used in the project is provided in the [Appendix](./appendix#data-dictionaries). The files used for the analysis are available at **[links to the exact submitted files]**.

## Data integration and preparation

We constructed swimmer identities from USA Swimming records, linked accepted identities to SwimCloud profiles, and added NISCA and USA Swimming summaries to the swimmer-level dataset. We then joined swimmer profiles to event-level bests.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "13px", "primaryColor": "#eef4fa", "primaryBorderColor": "#2f7fc1", "primaryTextColor": "#1b2a3a", "lineColor": "#5b7a99"}, "flowchart": {"nodeSpacing": 18, "rankSpacing": 26, "padding": 4, "wrappingWidth": 150, "curve": "basis"}}}%%
flowchart TD
  usa["<b>USA Swimming</b><br/>15,130 swimmer identities"]
  sc["<b>SwimCloud</b><br/>14,123 accepted matches"]
  nisca["<b>NISCA</b><br/>candidate matches,<br/>join by identity_id"]
  swimmer["<b>Swimmer dataset</b><br/>15,130 rows"]
  bests["<b>Event bests</b>"]
  event["<b>Event dataset</b><br/>57,566 rows"]

  usa --> swimmer
  sc --> swimmer
  nisca --> swimmer
  swimmer -->|"join by identity_id"| event
  bests --> event

  classDef final fill:#2f7fc1,stroke:#1f5f94,color:#ffffff;
  class swimmer,event final;
```

**Figure 1.** How USA Swimming, SwimCloud, and NISCA records were prepared and combined into the swimmer-level and event-level datasets. NISCA links are candidate matches.

### Matching USA Swimming swimmers to SwimCloud

We grouped USA Swimming records into swimmer identities using normalized names, gender, and estimated birth cohorts. The scripts searched SwimCloud for candidates with compatible names and gender, then ranked candidates using name, estimated graduation year, and state information.

To verify a candidate, the scripts compared selected USA Swimming times with SwimCloud results. A candidate passed when a short-course-yards swim matched the event and season and its time differed by at most 0.011 seconds. If no candidate passed the time check, the scripts could accept a single profile that met the required name, graduation-year, and state criteria.

| Match status | Meaning | Swimmers |
|---|---|---:|
| `time_verified` | A candidate passed the time comparison | 13,792 |
| `attribute_match` | One candidate met the attribute rules, but no time was verified | 331 |
| `ambiguous_or_unverified` | Candidates were found, but none met the acceptance rules | 417 |
| `not_found` | No compatible candidate was found | 590 |
| **Total** | | **15,130** |

The scripts collected college information for accepted `time_verified` and `attribute_match` profiles. The 1,007 swimmers without an accepted match were retained with missing college outcomes. Individual questions applied their own match-quality filters.

All 98,000 USA Swimming swim rows were retained in the linked file and assigned an `identity_id`. The table below shows the associated swimmer’s SwimCloud match status:

| SwimCloud match status | USA swim rows | Of which high-school rows |
|---|---:|---:|
| `time_verified` | 91,644 | 79,868 |
| `attribute_match` | 899 | 732 |
| `ambiguous_or_unverified` | 2,083 | 1,531 |
| `not_found` | 3,374 | 2,532 |
| **Total** | **98,000** | **84,663** |

The 5,457 swim rows associated with swimmers without an accepted SwimCloud match remained in the linked file, but their college outcome fields were missing. Analyses requiring a college outcome could not use those rows.

An accepted match does not guarantee a correct identity. The scripts separately flagged profiles that might combine records from different swimmers. After linking, 86 duplicate identities were merged and the processed files were updated.

Excluding uncertain or unmatched profiles reduces the sample and may exclude swimmers whose profiles were harder to find or verify. Incorrect matches can also assign another swimmer’s results or college outcome.

### Identifying college participation

For accepted SwimCloud profiles, the scripts identified recorded college swims using SwimCloud organization codes. They counted eligible college swims dated on or after August 1 of the swimmer’s high-school graduation year.

To identify a team’s division, the scripts used its SwimCloud team-page information when available and otherwise attempted to infer the division from championship or conference results. A swimmer was marked `competed_ncaa_d1 = True` if any recorded college team was identified as Division I, including swimmers with multiple recorded teams.

A `False` value means the scripts did not identify a D1 team. It can include swimmers with non-D1 teams, swimmers with no college swims found, and swimmers whose team division could not be determined. Therefore, `False` does not always establish that a swimmer never competed in D1. Swimmers without an accepted SwimCloud match had a missing outcome.

### Cleaning NISCA results

We separated the 19,033 individual results from the 6,390 relay results because individual rows identify one swimmer, while relay rows contain a team result and multiple swimmers.

For individual results, we extracted each swimmer’s name and grade. In 6,192 individual records from 2019–2022, collected fields were shifted relative to the earlier format. We reconstructed the name, grade, and school; city and state were marked missing where they were unavailable.

For relays, we split the comma-separated swimmer names and expanded each team result into participant entries while retaining a relay identifier. This produced 25,560 participant entries. Six had missing or incomplete grade information and were marked for review. Relay team times were not treated as individual personal bests.

We standardized gender and event labels and created a name key by lowercasing names, removing accents and punctuation, and standardizing whitespace.

### Matching NISCA results to swimmer identities

NISCA results did not contain the project’s `identity_id`. We matched NISCA swimmers to profile identities using standardized name, gender, and estimated graduation year:

```tex
\text{Estimated graduation year} = \text{NISCA list year} + (12 - \text{grade})
```

For example, a swimmer listed in grade 11 in 2019 would have an estimated graduation year of 2020. If multiple swimmer profiles shared the same matching details, that key was excluded from automatic matching.

| NISCA record type | Total entries | Entries with a candidate | Entries without a candidate |
|---|---:|---:|---:|
| Individual results | 19,033 | 10,895 | 8,138 |
| Relay participant entries | 25,560 | 9,161 | 16,399 |

These links are candidate matches, not confirmed identities. A unique match on name, gender, and estimated graduation year can still link two different people. We compared additional details for selected candidates but did not individually verify every link.

We attached the candidate’s `identity_id` and aggregated individual and relay results separately. For each swimmer, the summaries recorded the number of results, number of distinct events, and best placement.

The individual summary covered 3,825 swimmers, and the relay summary covered 3,355. Across both, 4,995 swimmers had at least one candidate, while 10,135 had neither. We joined both summaries to the swimmer table on `identity_id`, retaining all 15,130 swimmer rows.

Unmatched NISCA entries could not contribute to the summaries. A missing summary does not prove that a swimmer never appeared on an All-America list; the record may have failed to match.

### Creating USA Swimming high-school summaries

The linked USA Swimming file contained 98,000 swim records. Of these, 84,663 were marked as high-school or club times and 13,337 as not high-school times. We used the high-school rows to create swimmer-level summaries.

We grouped the high-school records by `identity_id` to calculate each swimmer’s number of recorded rows, number of events, best observed age-group rank, and numbers of clubs and LSCs. The summary covered 13,364 swimmers. We joined it to the swimmer table on `identity_id`, retaining all 15,130 swimmers. The remaining 1,766 had no high-school summary and were retained with missing summary values.

To identify the latest observed high-school club and LSC, we used dated high-school records. Of the high-school rows, 74,031 had a swim date and 10,632 did not. We created a latest-affiliation summary only for swimmers whose high-school rows were all dated, since an undated record could have been more recent. If multiple clubs appeared on the latest date, the latest club was left unresolved.

The affiliation summary covered 9,790 swimmers. All had a latest LSC, and 9,780 had a uniquely determined latest club. We joined the summary on `identity_id`, retaining all swimmer rows.

Swimmers without a summary could not contribute to analyses requiring that information. They may differ from swimmers with complete records.

### Creating the swimmer-event table

We joined `event_bests.csv` to the swimmer-level table on `identity_id`. This was a many-to-one join: a swimmer could have multiple event rows, while each event row linked to one swimmer profile.

All 14,122 unique swimmers in the event-bests file were found in the swimmer table. The other 1,008 swimmers in the swimmer table had no event-bests row and therefore do not appear in the event-level file. The join retained 57,566 swimmer-event rows, with no duplicate `identity_id`–`event` pairs.

Questions requiring event-level times or trends exclude swimmers without event-bests rows. If missing event histories are related to performance or college participation, those results may differ from findings for the broader swimmer sample.

## Data quality and limitations

| Issue | Implication |
|---|---|
| SwimCloud matches | Some profiles were matched using attributes without time verification, while others were unmatched or potentially merged. |
| College outcome coverage | No identified D1 team is not definitive proof of no D1 participation; swim results or division information may be incomplete. |
| NISCA candidate matches | Matching can miss a swimmer or link two different swimmers with similar details. |
| Missing affiliations | A missing latest club or LSC does not mean a swimmer was “Unattached.” |
| Incomplete event histories | Some swimmers lack event rows or recorded high-school or college bests. |
| Unusual times and trends | Some values appear inconsistent with other recorded times and may require review or sensitivity checks. |
| Different source coverage | The sources capture different swimmers and meets; the combined datasets are not a census of all high-school swimmers. |