---
title: Q4 · Collegiate Improvement
---

```js
import * as Plot from "npm:@observablehq/plot";
// Accessibility (Chartability): colors are chosen per theme so every mark has at least 4.5:1
// contrast against the card in both light and dark mode (`dark` follows the reader's setting);
// all chart text is 13px; every chart has an aria-label and description, and its data as a table.
const WOMEN = dark ? "#fb923c" : "#c2410c";
const MEN = dark ? "#7aa7ff" : "#1d4ed8";
const BASE = dark ? "#9aa0a6" : "#6b7280";
const sexColor = {domain: ["Women", "Men"], range: [WOMEN, MEN], legend: true};
const textStyle = {fontSize: "13px"};
```

# Q4 · Collegiate Improvement

> Among swimmers who later compete for an NCAA Division I, II, or III program, can we predict how much they improve from their high-school personal best to their college personal best in the same event, using only information available before college?
>
> _Regression · target `improvement_pct` · metrics: RMSE, MAE, R² · second approach: improved yes/no (balanced accuracy)_

## Question

Coaches recruit on high-school times. Questions 1–3 ask whether those times predict *reaching* college swimming and how fast a swimmer ends up. This question asks what happens in between: **which recruits keep getting faster?** If high-school records say little about later improvement, a recruit's best time is a weaker guide to their future than it looks.

**What changed since the Project Execution Plan.**

- The proposal asked a yes/no question (did a swimmer beat their high-school best in D1?). The preliminary work changed it to the *size* of the change, a regression, because a percentage keeps more information than yes/no. We now do both: regression is the main target, yes/no is a second approach ([Table 4](#q4-table-4)).
- The preliminary sample was 500 swimmers from the 2022 class with no verified college times. We replaced it with every swimmer in USA Swimming's 2016–2022 top-times lists whose SwimCloud profile we could verify: 8,560 swimmers.
- We widened the population from D1 to D1–D3, to keep more swimmers and to compare divisions.
- Recruiting rank was dropped because the new data doesn't have it. FINA points measure high-school speed instead.
- The planned random 20% holdout became a split by graduating class (Design).

## Design

### Data and population

Each row is **one swimmer in one event** (short course yards) with both a high-school and a college personal best in that event. We built it from `event_bests.csv` (one swimmer × event) joined to `swimmers_college.csv` (one swimmer) on `identity_id`. [Table 1](#q4-table-1) shows how each filter narrows the 57,566 event rows to the 30,912 pairs we model.

<span id="q4-table-1"></span>

| Step | Swimmer-event pairs | Swimmers |
|---|---:|---:|
| All event rows | 57,566 | 14,122 |
| …SwimCloud profile confirmed by matching swim times (`time_verified`) | 56,441 | 13,792 |
| …not a suspected merged profile | 56,047 | 13,686 |
| …graduated high school in 2022 or earlier | 40,396 | 10,180 |
| …swam for an NCAA Division I, II or III program | 36,345 | 8,998 |
| …has a high-school and a college best in the same event | 31,013 | 8,567 |
| …improvement within ±15% | **30,912** | **8,560** |

**Table 1.** Filters from all event rows to the Q4 population (7,339 D1, 415 D2 and 806 D3 swimmers).

**Target.**
`improvement_pct = 100 × (HS PB − college PB) / HS PB`, in seconds. Positive means faster in college; +2 means the college best is 2% faster than the high-school best. A high-school best is the fastest legal individual swim before August 1 of the graduation year (club swims included); a college best is the fastest later swim at a meet SwimCloud tags as a college meet. We checked that the column matches this formula exactly. We removed the 101 pairs beyond ±15% as likely data errors: a 15% drop in a 100-second race would be 15 seconds. [Table 7](#q4-table-7) shows how this choice changes the results.

**These are not typical swimmers.** Everyone here was nationally ranked for their age and then swam the *same event* in college. Swimmers who quit or switched events have no college best and aren't in the data.

### Features

All features come from before the high-school graduation cutoff.

<span id="q4-table-2"></span>

| Feature | Meaning | Missing (train) |
|---|---|---:|
| `hs_pb_fina` | FINA points of the high-school best. FINA (now World Aquatics) points score a time against the world record: 1000 × (world record / time)³. Higher = faster, and equal points mean equal quality in any event. | 0% |
| `hs_trend_pct_per_year` | Average % change in yearly best across high school (positive = getting faster) | 4.4% |
| `senior_gap` | % gap between the senior-year best and the overall high-school best (0 = best set as a senior) | 8.0% |
| `n_hs_swims` | Number of high-school swims in this event | 0% |
| `hs_pb_grade` | Grade (9–12) the high-school best was set in | 0.6% |
| `hs_event_rank` | This event's rank among the swimmer's own events (1 = their best); our measure of specialization | 6.1% |
| `n_hs_events` | Number of events with a high-school best, counted from *all* their events | 0% |
| `event`, `gender` | Event and sex | 0% |

**Table 2.** Features. We used FINA points instead of the raw time in seconds, because seconds mostly say which event it is (a 20-second 50 free against a 16-minute 1650). College team and division were never features in the main model.

### Baseline, split and metrics

**Baseline.** Predict the training mean improvement (+1.2%) for everyone (`DummyRegressor`).

**Split.** Train on **2014–2020 graduates** (21,438 pairs, 6,014 swimmers); test on **2021–2022 graduates** (9,474 pairs, 2,546 swimmers). Splitting by class matches how the model would be used, trained on past classes and applied to a new one. No swimmer is in both sets. Inside the training set we used **5-fold cross-validation grouped by swimmer** (`GroupKFold`): a swimmer's several events always stay in the same fold, so the model can't recognize a swimmer from one event and score unfairly well on their others.

**Metrics.** **MAE** is the average miss in percentage points, the easiest to read. **RMSE** also punishes big misses more, and we used it to choose models. **R²** is the share of the spread in improvement the model explains (0 = no better than the baseline). For the yes/no version we chose models by **balanced accuracy**, because 65% of test pairs improved and plain accuracy rewards always saying "improved"; we also report precision, recall and F1.

## Approaches tried

We answered the question four ways: three model types, different feature sets, a different target, and extra information (college division). Every approach below was fitted on the 2014–2020 classes and scored on the same 2021–2022 test set.

<span id="q4-table-3"></span>

| Approach | Model | Test RMSE | Test MAE | Test R² |
|---|---|---:|---:|---:|
| Baseline | Training mean | 3.183 | 2.376 | 0.000 |
| 1. Improvement %, all features | Linear regression | 2.997 | 2.250 | 0.110 |
| | KNN (50 neighbors, distance-weighted) | 2.874 | 2.177 | 0.181 |
| | **Random forest** (chosen) | **2.862** | **2.162** | **0.188** |
| 2. Speed only (FINA points, event, sex) | Linear / random forest | – | – | 0.054 / 0.056 |
| 2. Trajectory only (trend, senior gap, grade, event, sex) | Linear / random forest | – | – | 0.069 / 0.063 |
| 4. High school + college division | Linear | 2.969 | 2.229 | 0.126 |
| | Random forest | 2.840 | 2.143 | 0.201 |

**Table 3.** Every regression approach on the same test set. The baseline's R² is −0.004, shown as 0.

```js
const q4Test = [
  {approach: "Random forest + division (after commitment)", value: 0.201},
  {approach: "Random forest", value: 0.188},
  {approach: "KNN", value: 0.181},
  {approach: "Linear + division (after commitment)", value: 0.126},
  {approach: "Linear regression", value: 0.110},
  {approach: "Linear, trajectory only", value: 0.069},
  {approach: "Random forest, speed only", value: 0.056},
  {approach: "Baseline (training mean)", value: 0, baseline: true}
];
```

<span id="q4-figure-1"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, marginLeft: 290, marginRight: 50, style: textStyle,
    ariaLabel: "Figure 1. Bar chart of test R squared by approach",
    ariaDescription: "Random forest plus division 0.201, random forest 0.188, KNN 0.181, linear plus division 0.126, linear regression 0.110, linear trajectory only 0.069, random forest speed only 0.056, baseline 0.",
    x: {domain: [0, 0.25], label: "R² on the 2021–22 classes →", grid: true, labelAnchor: "center", labelOffset: 40}, marginBottom: 48,
    y: {label: null, domain: q4Test.map((d) => d.approach)},
    marks: [
      Plot.barX(q4Test, {y: "approach", x: "value", fill: (d) => (d.baseline ? BASE : MEN)}),
      Plot.text(q4Test, {y: "approach", x: "value", text: (d) => d.value.toFixed(3), dx: 5, textAnchor: "start", fill: "currentColor"}),
      Plot.ruleX([0])
    ]
  }))}
</div>

**Figure 1.** Test R² by approach; the numbers are in [Table 3](#q4-table-3). The baseline scores 0, so it has no bar. Every model beats it, the random forest most. Neither feature group alone does well. Knowing the college division adds only about 0.01.

<span id="q4-table-4"></span>

| Target = improved yes/no | Balanced accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Baseline (always "improved") | 0.500 | 0.650 | 1.000 | 0.788 |
| Logistic regression | 0.596 | 0.726 | 0.642 | 0.681 |
| KNN (50 neighbors) | 0.589 | 0.700 | 0.877 | 0.779 |
| **Random forest** | **0.605** | 0.734 | 0.635 | 0.681 |

**Table 4.** Approach 3: a different target. The baseline has the highest F1 only because it says "improved" for everyone, so it never misses an improver; balanced accuracy, which averages the hit rate for both outcomes, gives it 0.50. The random forest is best, but only 0.1 above the baseline.

- **Approach 2 (feature sets).** Neither speed nor trajectory alone predicts much; combined, the random forest reaches 0.188. That suggests the features work together, but we didn't test that directly.
- **Approach 4 (division).** Division is known once a swimmer commits, usually in senior year, so this is an "after commitment" scenario, not high-school information. It adds about 0.01–0.02 R², probably because division partly repeats speed: faster swimmers tend to go D1.

**Approaches we dropped** (code in `explorations/`):

- **Dropping rows with missing features** removed about 10% of rows, mostly swimmers with one season in an event. We fill missing values instead (Implementation).
- **"Was missing" indicator columns** helped linear regression slightly (test R² 0.122 against 0.110) but barely changed KNN or the forest; we dropped them to keep the method simple to explain.
- **Raw high-school time in seconds** as a feature: replaced by FINA points ([Table 2](#q4-table-2)).
- **Gradient boosting, ROC-AUC and permutation importance:** not covered in class. Boosting gave a similar test R² (about 0.19) in an early exploration.
- **"Early peaker / late bloomer" labels** from fixed cut-offs (1% and 2%): the cut-offs were arbitrary, so we use the continuous trend and senior-gap features instead.

## Implementation

- **Preprocessing** lives inside a scikit-learn pipeline, so it's learned from the training folds only: `event` and `gender` are one-hot encoded; numeric features have missing values filled with the training median, then are standardized. Scaling matters for KNN, which uses distances; it doesn't change the random forest.
- **Missing values.** Up to 8% of a feature is missing ([Table 2](#q4-table-2)), mostly for swimmers with one season in an event. We impute instead of dropping, unlike Q1, because here dropping would remove about 10% of rows and a specific kind of swimmer.
- **Hyperparameter search.** Every model went through the same `GridSearchCV` (5-fold, grouped by swimmer, best by RMSE). [Table 5](#q4-table-5) lists what we searched and what won:

<span id="q4-table-5"></span>

| Model | Settings tried | Best | CV RMSE | CV R² |
|---|---|---|---:|---:|
| Linear regression | Imputation by median or mean | median | 3.004 | 0.147 |
| KNN | 10, 25, 50, 100, 200, 400 neighbors × uniform or distance weighting | 50, distance | 2.883 | 0.214 |
| Random forest (150 trees) | Minimum leaf size 2, 3, 5, 10, 30 × 30% or 60% of features per split | leaf 5, 30% | 2.837 | 0.239 |
| Yes/no: logistic | C = 0.01, 0.1, 1, 10; `class_weight="balanced"` | C = 0.01 | | |
| Yes/no: KNN | 25, 50, 100, 200 neighbors | 50 | | |
| Yes/no: random forest | Minimum leaf 10, 30, 100; `class_weight="balanced"` | 30 | | |

**Table 5.** Search grids and chosen settings. No best setting sits at the edge of its grid. KNN gets worse with too few neighbors (it follows noise) and with too many (it averages swimmers who aren't similar). Every random-forest setting scored within 0.03 RMSE of the best, less than the variation between folds (about 0.04), so its exact settings matter little. We kept 150 trees without tuning, for speed.

- **Leakage.** Features were listed by hand, and no college column is a feature. `n_hs_events` counts all of a swimmer's high-school events, not only those they later swam in college (which would use college information). The split by class and the grouped folds keep each swimmer on one side. [Table 7](#q4-table-7) includes a shuffled-target check.
- **Class imbalance (yes/no).** 65% improved; logistic regression and the random forest use `class_weight="balanced"`, and every model was chosen by balanced accuracy.

## Results

**The chosen random forest explains about 19% of the variation in improvement on the 2021–2022 classes (test R² 0.188), against 0 for the baseline. Its average miss is 2.16 percentage points, against 2.38 for the baseline** (Table 3, Figure 1). Its cross-validated R² was higher (0.239); see Interpretation.

```js
const byEvent = [
  ["100 BK", 0.85, 2.44], ["100 BR", 1.06, 2.55], ["100 FL", 0.91, 2.29], ["100 FR", 0.78, 1.93],
  ["1000 FR", -1.11, -0.89], ["1650 FR", 0.88, 1.06], ["200 BK", 0.91, 2.09], ["200 BR", 1.38, 2.84],
  ["200 FL", 0.95, 1.94], ["200 FR", 0.65, 1.02], ["200 IM", 1.10, 2.06], ["400 IM", 0.92, 1.71],
  ["50 FR", 1.41, 2.52], ["500 FR", 0.81, 1.25]
].flatMap(([event, w, m]) => [{event, sex: "Women", median: w}, {event, sex: "Men", median: m}]);
```

<span id="q4-figure-2"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 320, marginBottom: 55, style: textStyle,
    ariaLabel: "Figure 2. Grouped bar chart of median improvement percent by event, women and men",
    ariaDescription: "Men's median is higher than women's in all 14 events. The 1000 free is the only event below zero for both. Full values are in the table below the chart.",
    fx: {label: null, tickRotate: -35},
    x: {axis: null, domain: ["Women", "Men"]},
    y: {label: "↑ Median improvement % (training set)", grid: true},
    color: sexColor,
    marks: [Plot.barY(byEvent, {fx: "event", x: "sex", y: "median", fill: "sex", tip: true}), Plot.ruleY([0])]
  }))}
</div>

**Figure 2.** Median improvement by event and sex, training classes. In each pair, **the left bar is women and the right bar is men**. Men's median improvement is higher than women's in every event, often about twice as large (100 back: men +2.4%, women +0.9%). The 1000 free is the only event where the typical swimmer got slower. These are differences in this sample, not explained causes.

<details>
<summary>Data for Figure 2</summary>

| Event | Women | Men |
|---|---:|---:|
| 50 free | 1.41 | 2.52 |
| 100 free | 0.78 | 1.93 |
| 200 free | 0.65 | 1.02 |
| 500 free | 0.81 | 1.25 |
| 1000 free | −1.11 | −0.89 |
| 1650 free | 0.88 | 1.06 |
| 100 back | 0.85 | 2.44 |
| 200 back | 0.91 | 2.09 |
| 100 breast | 1.06 | 2.55 |
| 200 breast | 1.38 | 2.84 |
| 100 fly | 0.91 | 2.29 |
| 200 fly | 0.95 | 1.94 |
| 200 IM | 1.10 | 2.06 |
| 400 IM | 0.92 | 1.71 |

Median improvement %, training classes (2014–2020 graduates).

</details>

```js
const byDivision = [
  {group: "D1 women (n=2,708)", sex: "Women", share: 0.607},
  {group: "D1 men (n=2,393)", sex: "Men", share: 0.733},
  {group: "D2 women (n=85)", sex: "Women", share: 0.612},
  {group: "D2 men (n=171)", sex: "Men", share: 0.673},
  {group: "D3 women (n=157)", sex: "Women", share: 0.522},
  {group: "D3 men (n=346)", sex: "Men", share: 0.604}
];
```

<span id="q4-figure-3"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 260, marginLeft: 160, marginRight: 50, style: textStyle,
    ariaLabel: "Figure 3. Bar chart of the share of swimmers who beat their high-school best, by division and sex",
    ariaDescription: "D1 women 61 percent, D1 men 73 percent, D2 women 61 percent, D2 men 67 percent, D3 women 52 percent, D3 men 60 percent.",
    x: {domain: [0, 100], label: "Share who beat their high-school best (%) →", percent: true, grid: true, labelAnchor: "center", labelOffset: 40}, marginBottom: 48,
    y: {label: null, domain: byDivision.map((d) => d.group)},
    color: sexColor,
    marks: [
      Plot.barX(byDivision, {y: "group", x: "share", fill: "sex"}),
      Plot.text(byDivision, {y: "group", x: "share", text: (d) => `${Math.round(d.share * 100)}%`, dx: 4, textAnchor: "start", fill: "currentColor"}),
    ]
  }))}
</div>

**Figure 3.** Share of swimmers who beat their high-school best, by division and sex (training classes). Each swimmer counts once, in their best high-school event; n = swimmers. More than half beat it in every group, men more often than women. D3 women are lowest (52%). D2 women are only 85 swimmers, so their bar is the least certain. Division differences also reflect who chooses each division, so they aren't effects of the division itself.

<details>
<summary>Data for Figure 3</summary>

| Division | Sex | Swimmers | Beat high-school best |
|---|---|---:|---:|
| D1 | Women | 2,708 | 60.7% |
| D1 | Men | 2,393 | 73.3% |
| D2 | Women | 85 | 61.2% |
| D2 | Men | 171 | 67.3% |
| D3 | Women | 157 | 52.2% |
| D3 | Men | 346 | 60.4% |

One event per swimmer (their best high-school event), training classes.

</details>

```js
const calib = [
  {predicted: -1.40, actual: -1.17}, {predicted: -0.34, actual: -0.12}, {predicted: 0.16, actual: 0.57},
  {predicted: 0.50, actual: 0.56}, {predicted: 0.79, actual: 0.73}, {predicted: 1.09, actual: 1.04},
  {predicted: 1.40, actual: 1.12}, {predicted: 1.73, actual: 1.37}, {predicted: 2.25, actual: 1.81},
  {predicted: 4.25, actual: 3.80}
];
```

<span id="q4-figure-4"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width: Math.min(width, 520), height: 380, style: textStyle, grid: true,
    ariaLabel: "Figure 4. Scatter plot of predicted against actual improvement for 10 groups of test swimmers",
    ariaDescription: "The 10 points lie close to the diagonal line where predicted equals actual. The top groups fall slightly below it: predicted 2.25 vs actual 1.81, and predicted 4.25 vs actual 3.80.",
    x: {label: "Predicted improvement % (group average) →", labelAnchor: "center", labelOffset: 40}, marginBottom: 48,
    y: {label: "↑ Actual improvement % (group average)"},
    marks: [
      Plot.line([[-1.5, -1.5], [4.4, 4.4]], {stroke: "gray", strokeDasharray: "4,4"}),
      Plot.dot(calib, {x: "predicted", y: "actual", r: 6, fill: MEN, tip: true})
    ]
  }))}
</div>

**Figure 4.** Predicted against actual improvement on the test set. We sorted the 9,474 test pairs by predicted improvement and split them into 10 equal groups; each dot is one group's average prediction and average actual result. Dots on the dashed line mean the predictions are right on average. They follow the line closely, so swimmers predicted to improve more really did improve more *as a group*; the top groups fall a little below it, so the model overpredicts the biggest improvements. For one swimmer, the typical miss is still 2.2 points.

<details>
<summary>Data for Figure 4</summary>

| Group (lowest to highest prediction) | Predicted % | Actual % |
|---:|---:|---:|
| 1 | −1.40 | −1.17 |
| 2 | −0.34 | −0.12 |
| 3 | 0.16 | 0.57 |
| 4 | 0.50 | 0.56 |
| 5 | 0.79 | 0.73 |
| 6 | 1.09 | 1.04 |
| 7 | 1.40 | 1.12 |
| 8 | 1.73 | 1.37 |
| 9 | 2.25 | 1.81 |
| 10 | 4.25 | 3.80 |

Average predicted and actual improvement in each tenth of the 9,474 test pairs.

</details>

<span id="q4-table-6"></span>

| Group | Test pairs | MAE | Bias (predicted − actual) |
|---|---:|---:|---:|
| Women | 4,805 | 2.07 | +0.12 |
| Men | 4,669 | 2.26 | +0.02 |
| Class of 2021 | 4,771 | 2.16 | −0.06 |
| Class of 2022 | 4,703 | 2.16 | **+0.21** |
| Easiest events: 500 free, 1650 free | 935, 523 | 1.94, 1.94 | +0.06, +0.46 |
| Hardest events: 1000 free, 200 breast | 608, 606 | 2.45, 2.43 | −0.08, +0.03 |

**Table 6.** Test errors of the chosen random forest by sex, class and event (all 14 events are in the notebook). Errors are similar across groups. The model overpredicts the **2022 class** by about 0.2 points, probably because those swimmers had the fewest college seasons when the data was collected and some hadn't reached their college best yet.

## Interpretation and limitations

**What the results show.** High-school information predicts college improvement **modestly**: every model beats the baseline, but the typical miss is about 2.2 percentage points. For a swimmer predicted to improve 1.5%, anything from slightly slower to about 4% faster is ordinary. The model is useful for describing groups ([Figure 4](#q4-figure-4)), not for judging one recruit.

**What they don't show.** Nothing here is causal. A feature that adds little to these models may still be related to improvement; our models simply didn't detect a strong relationship.

**Our starting assumptions:**

| Assumption | Now |
|---|---|
| High-school performance predicts college improvement | **Weakly supported**: test R² 0.19 |
| Swimmers still improving late in high school improve more in college | **Not clearly supported**: trajectory features alone reach R² 0.06–0.07 |
| Faster high-school swimmers improve less | **Observed** (median improvement by speed quarter, slowest to fastest: 2.58%, 1.20%, 0.85%, 0.85%) but **untestable as a cause**: part of it is regression to the mean, since an unusually good high-school best tends to be followed by a more typical result |
| One swimmer's events can be treated as separate rows | **Mostly supported**: grouped and ungrouped cross-validation give almost the same R² ([Table 7](#q4-table-7)) |
| Newer classes behave like older ones | **Partly contradicted**: cross-validated R² 0.239, test R² 0.188, and a random split gives 0.240 ([Table 7](#q4-table-7)) |

<span id="q4-table-7"></span>

| Check | Result |
|---|---|
| Cross-validated R², grouped by swimmer / not grouped | 0.239 / 0.243 |
| Cross-validated R² with the target shuffled (should be about 0 if nothing leaks) | −0.018 |
| Test R², split by class / random 80-20 split by swimmer | 0.188 / 0.240 |
| Test R² (RMSE) with cut-off ±10% / ±15% / ±25% / none | 0.142 (2.74) / 0.188 (2.86) / 0.224 (2.89) / 0.253 (2.91) |

**Table 7.** Checks on the chosen random forest.

**What could make these results wrong.**

- **The ±15% cut-off.** R² rises from 0.14 to 0.25 as more extreme rows are kept, but RMSE gets *worse* (2.74 to 2.91). Keeping likely errors raises R² without making the model better, so the R² we report depends on this choice ([Table 7](#q4-table-7)).
- **Newer classes are harder.** A random split looks easier (0.240) than predicting new classes (0.188), so a random split would have overstated how well this works.
- **Unfinished careers.** The 2022 class is overpredicted ([Table 6](#q4-table-6)).
- **COVID.** The 2020–21 season was cancelled or cut short for many teams, during the college careers of the 2017–2020 classes. Median improvement is about 2.2% for the 2014–2015 classes but about 1% for 2017–2020.
- **Survivors only.** Swimmers who quit or changed events aren't in the data.
- **Linking errors.** Swimmers were matched to SwimCloud by name and verified with an exact race time (Data); a few wrong or merged profiles may remain. College bests rely on SwimCloud's college-meet tags, not official NCAA records.
- **The test set was seen early.** We looked at 2021–2022 results during exploration, and every approach was scored on them, so test scores may be slightly optimistic.

**What we'd try next.** Predict each college year's best instead of one final best, to see how the error grows with time; test only on swimmers with four college seasons; and add training or coaching information if it were available.

_Code: `notebooks/q4_collegiate_improvement.ipynb`. Dropped approaches: `explorations/`._
