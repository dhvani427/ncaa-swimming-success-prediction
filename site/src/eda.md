---
title: Exploratory Data Analysis
---

```js
import * as Plot from "npm:@observablehq/plot";
// Same accessibility choices as the question pages: per-theme colors with at least 4.5:1 contrast,
// 13px chart text, and an aria-label and description on every chart.
const WOMEN = dark ? "#fb923c" : "#c2410c";
const MEN = dark ? "#7aa7ff" : "#1d4ed8";
const BASE = dark ? "#9aa0a6" : "#6b7280";
const sexColor = {domain: ["Women", "Men"], range: [WOMEN, MEN], legend: true};
const textStyle = {fontSize: "13px"};
const sex = (g) => (g === "Female" || g === "girls" ? "Women" : "Men");
const eda = FileAttachment("data/eda.json").json();
```

# Exploratory Data Analysis

Every number on this page comes from `notebooks/eda.py`, which writes the aggregates to `site/src/data/eda.json`. The season-to-season analysis repeats our preliminary USA Swimming data notebook, rerun on the full 2016–2022 file. The preliminary notebook used an early copy with 32,500 rows from 2016–2018, so some numbers here differ from that draft.

## What shaped our understanding

### The USA Swimming top-times lists

<span id="eda-table-1"></span>

| | |
|---|---|
| One row is | one swimmer's best short-course-yards time in one event, in one season, at one age (14–18) |
| Rows × columns | ${eda.usa_overview.rows.toLocaleString()} × ${eda.usa_overview.columns} |
| Seasons | ${eda.usa_overview.seasons[0]}–${eda.usa_overview.seasons.at(-1)} (each runs September 1 to August 31) |
| Design | 7 seasons × 2 genders × 14 events × 5 ages × the top 100 = 98,000, exactly 7,000 rows per season and gender |
| Missing values / duplicate rows | ${eda.usa_overview.missing_cells} / ${eda.usa_overview.duplicate_rows} |
| Distinct swimmer names | ${eda.usa_overview.distinct_names.toLocaleString()} (there is no swimmer ID) |

**Table 1.** Structure of the USA Swimming file. It is complete by design: every list has exactly 100 rows.

The file has no missing values, but three things in it needed care before we could use it as *high-school* data:

<span id="eda-table-2"></span>

| Flag | Rows | What it means | What we did |
|---|---:|---|---|
| Club is "Unattached" | ${eda.usa_flags.unattached_rows.toLocaleString()} (${(eda.usa_flags.unattached_share * 100).toFixed(0)}%) | No club listed, often because the swim was at a high-school or college meet | Kept. A quarter of swimmers have no club, so we tested club as a feature in [Q5](./q5-club-region) rather than assuming it helps. |
| Swum at a college (NCAA or conference) meet | ${eda.usa_flags.college_meet_rows.toLocaleString()} | ${eda.usa_flags.college_meet_rows_age18.toLocaleString()} of these are 18-year-olds who were already college freshmen | Times swum after high school can't be features. The linked data marks every swim as high-school or college using a graduation cutoff (August 1 of the graduation year). |
| Relay lead-off | ${eda.usa_flags.relay_leadoff_rows.toLocaleString()} | The first leg of a relay, which counts as an individual time | Kept, because it's a legal individual swim. |

**Table 2.** Data-quality flags in the USA Swimming file.

```js
const hist = eda.hist_100fr.map((d) => ({...d, sex: sex(d.gender)}));
```

<span id="eda-figure-1"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 280, style: textStyle, marginBottom: 44,
    ariaLabel: "Figure 1. Histograms of 100 free best times by gender",
    ariaDescription: "Women's times run from about 47 to 53 seconds and men's from about 41 to 49 seconds. Both distributions end abruptly on the slow side, where each age list's 100th place cuts them off.",
    x: {label: "Best 100 free time (seconds) →", labelAnchor: "center", labelOffset: 38},
    y: {label: "↑ Swimmers", grid: true},
    color: sexColor,
    marks: [
      Plot.rectY(hist, {x1: "bin", x2: (d) => d.bin + 0.25, y: "count", fill: "sex", fillOpacity: 0.85, tip: true}),
      Plot.ruleY([0])
    ]
  }))}
</div>

**Figure 1.** Best 100 free times, ages 14–18, all seasons. Both distributions **stop sharply on the slow side**, because each age list ends at its 100th-place time. There's a long tail of very fast swimmers on the left.

Figure 1 is the most important fact about our data: **it's cut off at the top 100.** We never see the slower swimmers in an age group. Every swimmer in our project was already nationally ranked, so our results describe elite high-school swimmers, not high-school swimmers in general. Every question page says so.

### The linked swimmers and their college outcomes

We linked swimmers to SwimCloud by name, then confirmed each link by matching swim times. ${eda.linked_match_status.time_verified.toLocaleString()} of the ${Object.values(eda.linked_match_status).reduce((a, b) => a + b, 0).toLocaleString()} swimmers were confirmed this way. The [Data](./data) page covers the linkage in detail. Table 3 shows what happened in college to the confirmed swimmers who had graduated by 2022.

<span id="eda-table-3"></span>

| Outcome | Swimmers | Share |
|---|---:|---:|
| Confirmed SwimCloud link, not a suspected merged profile, graduated 2022 or earlier | ${eda.linked_outcomes.swimmers.toLocaleString()} | 100% |
| Swam in college at all | ${Math.round(eda.linked_outcomes.competed_college_share * eda.linked_outcomes.swimmers).toLocaleString()} | ${(eda.linked_outcomes.competed_college_share * 100).toFixed(0)}% |
| Swam NCAA Division I | ${eda.linked_outcomes.d1_swimmers.toLocaleString()} | ${(eda.linked_outcomes.d1_share * 100).toFixed(0)}% |
| …and swam an individual event at the D1 NCAA Championships | ${Math.round(eda.linked_outcomes.d1_champs_share_of_d1 * eda.linked_outcomes.d1_swimmers).toLocaleString()} | ${(eda.linked_outcomes.d1_champs_share_of_d1 * 100).toFixed(0)}% of D1 swimmers |

**Table 3.** College outcomes of the linked swimmers. Among those who swam in college, ${eda.linked_outcomes.college_division_counts.D1.toLocaleString()} swam D1 (by their main team), ${eda.linked_outcomes.college_division_counts.D3} D3, and ${eda.linked_outcomes.college_division_counts.D2} D2.

Table 3 shaped how we scored every classification question:
- **Three in four swam D1.** A model that always guesses "D1" is right 77% of the time. That's why [Q1](./q1-d1-participation) is scored by macro F1, which also rewards finding the swimmers who *don't* reach D1, instead of accuracy.
- **Only 15% of D1 swimmers reached the NCAA Championships.** That's why [Q2](./q2-ncaa-qualification) is scored by F1 for qualifiers, since always guessing "no" would be 85% accurate and useless.

```js
const byClass = eda.linked_by_class.filter((d) => d.n >= 100);
```

<span id="eda-figure-2"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 260, style: textStyle, marginBottom: 44,
    ariaLabel: "Figure 2. Share of linked swimmers who swam D1, by graduating class",
    ariaDescription: "The D1 share falls steadily from 0.91 for the class of 2015 to 0.70 for the class of 2022.",
    x: {label: "High-school graduating class →", tickFormat: "d", ticks: byClass.map((d) => d.grad_year), labelAnchor: "center", labelOffset: 38},
    y: {label: "↑ Share who swam D1", domain: [0.5, 1], grid: true, tickFormat: ".0%"},
    marks: [
      Plot.line(byClass, {x: "grad_year", y: "d1_share", stroke: MEN, strokeWidth: 2}),
      Plot.dot(byClass, {x: "grad_year", y: "d1_share", fill: MEN, r: 4, tip: true,
        title: (d) => `Class of ${d.grad_year}\n${d.n.toLocaleString()} swimmers\n${(d.d1_share * 100).toFixed(1)}% swam D1`}),
      Plot.text(byClass, {x: "grad_year", y: "d1_share", text: (d) => (d.d1_share * 100).toFixed(0) + "%", dy: -12, fill: "currentColor"})
    ]
  }))}
</div>

**Figure 2.** Share of linked swimmers who swam D1, by graduating class. The class of 2014 (${eda.linked_by_class[0].n} swimmers) is left out because it's too small to show a reliable share.

**This surprised us.** The D1 share falls with every class, from 91% for the class of 2015 to 70% for 2022 (Figure 2). We think this comes from how the data was collected, not from a real change in recruiting:
- Our lists start in the 2016 season, so the class of 2015 appears only as 18-year-olds, when only the very fastest are still in the top 100. Older classes are therefore more selective.
- The most recent graduates may be missing college seasons that haven't been recorded yet.
- **NCAA rule changes may have squeezed roster spots for the latest classes.** After COVID, Division I swimmers were given an extra (fifth) year of eligibility, so many seniors stayed on rosters. The 2021 one-time transfer rule also let D1 teams fill spots with transfers instead of freshmen. Both would leave fewer D1 places for the classes of 2020–2022.
  - These rules can't explain the whole trend. The decline starts with the class of 2015, years before either rule, and it doesn't speed up after 2020 (74% for 2020, 71% for 2021, 70% for 2022). Our data can't separate the rules' effect from the collection effects above.
  - Transfers can also push the other way. A swimmer who starts in D2 or D3 and later transfers to D1 counts as D1 in our data, and older classes have had more time to do that.

This finding changed our plan. We split training and test data **by graduating class** (train on 2014–2020, test on 2021–2022), so the models are tested on exactly this kind of shift. We report the shift on each question page rather than hiding it.

### High-school times keep getting faster

```js
const nisca = eda.nisca_trend.map((d) => ({...d, sex: sex(d.gender)}));
```

<span id="eda-figure-3"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 260, style: textStyle, marginBottom: 44,
    ariaLabel: "Figure 3. How much faster NISCA All-America median times were than in 2011",
    ariaDescription: "Median All-America times got faster almost every year, reaching about 2.0 percent faster than 2011 for boys and 1.4 percent for girls by 2022, with a dip in 2020 and 2021.",
    x: {label: "NISCA list year →", tickFormat: "d", labelAnchor: "center", labelOffset: 38},
    y: {label: "↑ % faster than 2011", grid: true},
    color: sexColor,
    marks: [
      Plot.ruleY([0]),
      Plot.line(nisca, {x: "year", y: "pct", stroke: "sex", strokeWidth: 2}),
      Plot.dot(nisca, {x: "year", y: "pct", fill: "sex", r: 3.5, tip: true})
    ]
  }))}
</div>

**Figure 3.** How much faster the median NISCA All-America time was than in 2011, averaged over the ${eda.nisca_overview.events_individual.length} individual events (${eda.nisca_overview.individual_rows.toLocaleString()} of the ${eda.nisca_overview.rows.toLocaleString()} All-America rows; relays left out).

The time it takes to be a top high-school swimmer drops almost every year (Figure 3). By 2022, the median All-America time was about 2% faster for boys and 1.4% faster for girls than in 2011. The dip in 2020–21 lines up with COVID pool closures and cancelled meets. A 2% shift is larger than the typical yearly improvement of many swimmers (see below), so **a raw time means different things in different years.** That's why our models judge speed *within each graduating class* (`best_pctile_class`) and in FINA points instead of raw seconds.

## What shaped our questions

### How much do top high-school swimmers improve each season?

Our first idea was to model improvement *during* high school. We matched each swimmer to their own entry in the next season's list for the same event, by name, since there's no swimmer ID. ${eda.pairs.matched.toLocaleString()} name matches came out. We kept the ${eda.pairs.kept.toLocaleString()} where age went up by 0–2 years and the swimmer started at age 14–17. The ${eda.pairs.age_gap_counts["-4"] + eda.pairs.age_gap_counts["-2"] + eda.pairs.age_gap_counts["-1"] + eda.pairs.age_gap_counts["3"] + eda.pairs.age_gap_counts["4"]} matches with impossible age changes are different people with the same name.

Improvement is `100 × (this season's time − next season's time) / this season's time`, so positive means faster. It's roughly bell-shaped, with a mean of **${eda.pairs.mean}%** (median ${eda.pairs.median}%, SD ${eda.pairs.sd}), from ${eda.pairs.min}% to ${eda.pairs.max}%. **${(eda.pairs.share_slower * 100).toFixed(0)}% of pairs got slower.**

```js
const metric = view(Inputs.radio(new Map([["Average improvement (%)", "mean"], ["Share who got faster", "share_faster"]]), {label: "Show", value: "mean"}));
```

```js
const byAge = eda.improvement_by_age.map((d) => ({...d, sex: sex(d.gender)}));
```

<span id="eda-figure-4"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 280, style: textStyle, marginBottom: 44,
    ariaLabel: "Figure 4. Season-to-season improvement by starting age and gender",
    ariaDescription: "Men improve 2.59 percent from age 14 to 15 but only 0.93 percent from 17 to 18; women go from 1.33 to 0.45 percent. The share who get faster falls from 94 to 76 percent for men and from 83 to 64 percent for women.",
    x: {label: "Age this season →", ticks: [14, 15, 16, 17], tickFormat: "d", labelAnchor: "center", labelOffset: 38},
    y: metric === "mean"
      ? {label: "↑ Average improvement to next season (%)", domain: [0, 3], grid: true}
      : {label: "↑ Share who got faster next season", domain: [0.5, 1], grid: true, tickFormat: ".0%"},
    color: sexColor,
    marks: [
      Plot.line(byAge, {x: "age", y: metric, stroke: "sex", strokeWidth: 2}),
      Plot.dot(byAge, {x: "age", y: metric, fill: "sex", r: 4, tip: true,
        title: (d) => `${d.sex}, age ${d.age} → ${d.age + 1}\n${d.n.toLocaleString()} pairs\nmean ${d.mean.toFixed(2)}%, median ${d.median.toFixed(2)}%\n${(d.share_faster * 100).toFixed(0)}% got faster`})
    ]
  }))}
</div>

**Figure 4.** Season-to-season improvement by starting age, for swimmers who stayed in the top 100 for the same event. Switch between the average improvement and the share who got faster. The numbers are in [Table 4](#eda-table-4).

<span id="eda-table-4"></span>

| Age → next season | Women: mean | Women: got faster | Men: mean | Men: got faster |
|---|---:|---:|---:|---:|
| 14 → 15 | 1.33% | 83% | 2.59% | 94% |
| 15 → 16 | 0.93% | 77% | 2.14% | 93% |
| 16 → 17 | 0.53% | 67% | 1.31% | 85% |
| 17 → 18 | 0.45% | 64% | 0.93% | 76% |

**Table 4.** Average improvement and share who got faster, by starting age and gender (37,989 pairs).

What Figure 4 and Table 4 show:
- **Improvement shrinks with age.** Men improve 2.6% from 14 to 15 but only 0.9% from 17 to 18; women go from 1.3% to 0.4%. Most of the drop happens between 15 and 16.
- **Men improve about twice as much as women** at every age (${eda.pairs.mean_by_gender.Male}% vs. ${eda.pairs.mean_by_gender.Female}% on average). In the 100 free that's ${eda.pairs.mean_drop_100fr_seconds.Male} vs. ${eda.pairs.mean_drop_100fr_seconds.Female} seconds per season.
- **Event matters less.** Distance freestyle improves least (women's 1000 free: ${eda.improvement_by_event.find((d) => d.event === "1000 FR" && d.gender === "Female").mean.toFixed(2)}%), and the 100-yard stroke events improve most (men's 100 back: ${eda.improvement_by_event.find((d) => d.event === "100 BK" && d.gender === "Male").mean.toFixed(2)}%).

<span id="eda-table-5"></span>

| Variable | Correlation with improvement |
|---|---:|
| `rank_in_age` (place in the age list, 1–100) | 0.350 |
| `z_time` | 0.333 |
| `relay_leadoff` | 0.000 |
| `unattached` | −0.034 |
| `time_seconds` | −0.081 |
| `age` | −0.299 |

**Table 5.** Correlation of each variable with season-to-season improvement. `z_time` is the swimmer's time as a z-score within their season, gender, event, and age list (negative = faster than the average top-100 swimmer of that age).

The strongest relationships are **age** (older swimmers improve less) and **standing within the age list** (`z_time`, `rank_in_age`): swimmers near the bottom of a list improve more. Part of that is regression to the mean. Part is selection, because a swimmer near the cutoff has to improve just to stay in next season's top 100. Club, raw time, and relay lead-off barely matter.

### Who disappears from the lists

<span id="eda-table-6"></span>

| Starting age | 14 | 15 | 16 | 17 |
|---|---:|---:|---:|---:|
| Women still in next season's top 100 | 65% | 67% | 66% | 60% |
| Men still in next season's top 100 | 60% | 63% | 65% | 59% |

**Table 6.** Share of a season's top-100 swimmers (ages 14–17) who appear in the next season's list for the same event, seasons 2016–2021.

**This changed how we read everything above.** Only **${(eda.retention_overall * 100).toFixed(0)}%** of top-100 swimmers are back in the next season's list for the same event (Table 6). The rest fell out of the top 100, switched events, or stopped swimming, so we never see their next time. Figure 4 therefore describes the swimmers who *stayed* near the top, and it very likely **overstates** how much top swimmers improve in general.

### A first model, and why we moved on

In the preliminary notebook, on the early 2016–2018 copy (8,530 pairs), we predicted next-season improvement from gender, event, age, and `z_time` with 5-fold cross-validation:
- **Baseline** (always predict the mean): RMSE 1.56 percentage points.
- **Linear regression:** 1.31.
- **KNN:** 1.30 at its best (k = 300).

We didn't rerun this on the full data, because we dropped the question. The models beat the baseline by about 16%, but the typical error (1.3 points) was about as large as the average improvement itself (1.5%). Combined with the survivorship problem in Table 6, that convinced us that **predicting next season from the top-100 lists was the wrong target.** We moved to outcomes that are recorded for everyone we can link: whether a swimmer reached D1, the NCAA Championships, and how fast they swam in college.

### How EDA shaped each question

<span id="eda-table-7"></span>

| Finding | Where | What we did |
|---|---|---|
| Every swimmer is a top-100 swimmer | Figure 1 | Every question describes elite swimmers only and says so. |
| 77% of linked swimmers swam D1; 15% of D1 swimmers reached the NCAA Championships | Table 3 | Q1 is scored by macro F1 and Q2 by F1 for qualifiers, and both offer class balancing as a cross-validation option. |
| The D1 share falls with each graduating class | Figure 2 | Train/test split by graduating class, with the shift reported on each question page. |
| All-America times get faster every year | Figure 3 | Speed is measured within each graduating class (`best_pctile_class`) and in FINA points, not raw seconds. |
| Improvement depends on age and gender, and differs by swimmer | Figure 4, Table 5 | The high-school improvement trend (`mean_trend_pct_per_year`) became a feature in Q1, Q2 and Q4, alongside gender. |
| A quarter of swimmers list no club | Table 2 | Q5 tests whether club and region help, rather than assuming they do. |
| A third of swimmers drop out of the lists each season | Table 6 | Improvement is measured from each swimmer's full SwimCloud history (Q4), not from the top-100 lists. |
| College-meet times appear in the high-school file | Table 2 | Every swim is labeled high school or college using a graduation cutoff, and only high-school swims are features. |

**Table 7.** EDA findings and the decisions they led to.

Each question page has its own EDA on its own population: D1 rate by group ([Q1, Table 1e](./q1-d1-participation)) and qualification rate by speed fifth ([Q2, Table 6a](./q2-ncaa-qualification)).
