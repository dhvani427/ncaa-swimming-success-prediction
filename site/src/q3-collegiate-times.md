---
title: Q3 · Collegiate Best Times
---

```js
import * as Plot from "npm:@observablehq/plot";
import {scoreBars} from "./components/charts.js";
// Accessibility (Chartability): colors are chosen per theme so every mark has at least 4.5:1
// contrast against the card in both light and dark mode (`dark` follows the reader's setting);
// all chart text is 13px; every chart has an aria-label and description, and its data as a table.
const WOMEN = dark ? "#fb923c" : "#c2410c";
const MEN = dark ? "#7aa7ff" : "#1d4ed8";
const BASE = dark ? "#9aa0a6" : "#6b7280";
const sexColor = {domain: ["Women", "Men"], range: [WOMEN, MEN], legend: true};
const textStyle = {fontSize: "13px"};
// Extra colors for this page (also at least 4.5:1 in both themes).
const TEAL = dark ? "#5eead4" : "#0f766e";
const PURPLE = dark ? "#c084fc" : "#7e22ce";
const GREEN = dark ? "#4ade80" : "#15803d";
const groupColor = {
  domain: ["Performance level", "Improvement", "Event and gender", "Specialization", "NISCA All-America"],
  range: [MEN, WOMEN, GREEN, PURPLE, BASE],
  legend: true
};
// scoreBars (shared helper) has fixed colors below 4.5:1 on the light theme and no aria text,
// so recolor and label its output here instead of changing the shared file.
function accessibleBars(svg, {label, description}) {
  svg.querySelectorAll('rect[fill="#2f7fc1"]').forEach((r) => r.setAttribute("fill", MEN));
  svg.querySelectorAll('rect[fill="#9aa0a6"]').forEach((r) => r.setAttribute("fill", BASE));
  svg.setAttribute("aria-label", label);
  svg.setAttribute("aria-description", description);
  svg.style.fontSize = "13px";
  return svg;
}
```

# Q3 · Collegiate Best Times

> Can we predict a swimmer's best NCAA time in their primary event from their high-school best times, improvement rate, and event specialization?
>
> _Regression · target: college best in the primary event, in FINA points · metric: RMSE (also MAE, R², error as % of time)_

## Question

When coaches recruit, the first thing they look at is a swimmer's high-school best time. We wanted to know how much that time actually tells you about how fast someone will swim in college, and whether it helps to also know how quickly they were improving and how specialized they were. If high-school data gets you most of the way there, it's a pretty good recruiting tool. If it doesn't, we'd at least like to know which swimmers are hard to predict.

This is close to Q4, but not the same question. Q4 predicts the *percent change* from high school to college in every event a swimmer swam. Here we predict the college performance level itself, once per swimmer, in their **primary event** (the event they were best at in high school).

**What changed since the Project Execution Plan, and why**

- **The target is in FINA points, not seconds.** A time in seconds mostly just tells you which event it was (a 20-second 50 free vs. a 15-minute 1650). FINA points put every event and both genders on the same scale (see Design), so one model can learn from everyone. We convert predictions back to seconds when we report them.
- **We use all NCAA divisions (D1–D3), not only D1.** This keeps more swimmers, and Q4 does the same.
- **The primary event is the high-school event with the most FINA points.** The plan said "national rank or standardized time". FINA points are a standardized score, and we also tried another definition ([Table 4](#q3-table-4)).
- **We added a second, tougher baseline** (high-school best plus the average change). Beating "predict the average" is easy. Beating "everyone changes by the usual amount" tells us whether the other features add anything.
- **We searched more hyperparameters.** For the random forest we added minimum leaf size and features per split, and for KNN we added K = 25 and 50, so a small grid wouldn't limit the chosen settings.
- **We kept the random 80/20 split from the plan.** Q4 splits by graduating class instead; Design explains what that means for us.

## Design

### Swimming terms used on this page

- **SCY** (short course yards): high-school and college races in the US are swum in a 25-yard pool. Every time on this page is SCY.
- **Taper**: before a big championship meet, swimmers cut back their training so they're rested, and that's usually where they swim their best times. Regular-season (dual) meet times tend to be slower.
- **FINA points** (now officially World Aquatics points): a score for a single swim, `1000 × (base time / time)³`. Swimming exactly the base time gets you 1000 points, and faster swims get more. The same number of points means roughly the same quality of swim in any event, for women or men, which is why we use them as the target. We use the points SwimCloud reports. When we worked backwards from time and points (`base = time × (points / 1000)^(1/3)`), it looked like SwimCloud scores each swim against **the record at the time of the swim**, not today's record. For example, a 20.37 in the 50 free scored 1063 points, which works out to a base of 20.79, the record before that swim. So the scale moves a little from season to season (see limitations).

### Data and population

We started from the team's feature table. It has every swimmer-event row whose SwimCloud profile we confirmed by matching swim times (`match_status == "time_verified"`) and that isn't a suspected merged profile, plus the features the team built (see [Data](./data)). [Table 1](#q3-table-1) shows how each filter shrinks it.

<span id="q3-table-1"></span>

| Step | Swimmer-event rows | Swimmers |
|---|---:|---:|
| Graduated high school in 2022 or earlier, swam for an NCAA D1, D2 or D3 program, has a high-school best in FINA points | 34,385 | 8,569 |
| …keep only the primary event (one row per swimmer) | 8,569 | 8,569 |
| …has a college best in the primary event (256 removed) | 8,313 | 8,313 |
| …change between high school and college within ±15% (6 removed) | **8,307** | **8,307** |

**Table 1.** From the team's feature table to the Q3 population: 4,207 women and 4,100 men, one row each.

- **Primary event.** The swimmer's high-school event with the most FINA points. We pick it using only high-school data, before looking at any college times.
- **±15% filter.** If a college best is more than 15% faster or slower than the high-school best (that's 15 seconds in a 100-second race), it's much more likely to be a data error than a real change. Q4 uses the same cut-off. Here it only removes 6 swimmers.
- **Target.** The college best in the primary event, in FINA points: mean 742.9, standard deviation 78.2, range 432–1063. Eight swimmers are above 1000. All of them are NCAA record holders or Olympic medalists, and we checked their times against published results, so they stayed in.

Keep in mind that **these aren't typical swimmers**. Everyone here was nationally ranked as a youth swimmer *and* went on to swim their primary event in college. Anyone who quit or switched events has no college best, so they aren't in the data.

### Features

Every feature describes the swimmer before college. We didn't use anything from college (team, division, college times) as a feature.

<span id="q3-table-2"></span>

| Feature | Meaning | Group | Blank values (filled with) |
|---|---|---|---:|
| `hs_pb_fina` | High-school best in the primary event, FINA points | Performance level | 0 |
| `hs_pb_pctile_class` | Rank within event, gender and graduating class (0 = fastest) | Performance level | 0 |
| `usa_best_rank_hs` | Best USA Swimming national rank, ages 14–18 combined | Performance level | 0 |
| `usa_best_rank_in_age` | Best rank within one age group (101 = never top 100) | Performance level | 0 |
| `hs_pb_grade` | Grade the high-school best was set in | Improvement | 47 (12) |
| `hs_trend_pct_per_year` | Average % improvement per year in high school | Improvement | 149 (0) |
| `gain_10_11_pct`, `gain_11_12_pct` | % improvement from 10th to 11th and from 11th to 12th grade | Improvement | 887 and 643 (0) |
| `senior_off_pb_pct` | % gap between the 12th-grade best and the overall high-school best (0 = best set as a senior) | Improvement | 335 (0) |
| `specialization_gap` | FINA-point gap between the best and second-best event | Specialization | 21 (0) |
| `n_hs_events`, `n_hs_swims` | Events swum in high school; high-school swims in this event | Specialization | 0 |
| `nisca_records`, `nisca_best_place` | NISCA High School All-America appearances (0 = none) and best place (101 = none) | NISCA All-America | 0 |
| `event`, `gender` | Primary event (14 events) and gender, one-hot encoded | Event and gender | 0 |

**Table 2.** The 16 features (22 columns once you add the six missing-value flags). Blanks happen when a swimmer has no time in the event for some high-school year. We filled each blank with a fixed value and added a 0/1 `_missing` column that says which values were filled in (see Implementation). The groups come up again in the focus-area section.

### Baselines, split and metrics

**Baselines.** The first one predicts the training mean for everybody (`DummyRegressor`). The second takes each swimmer's high-school FINA points and adds the average high-school-to-college change from the training data. The second one is the one that really matters, since it already knows how fast the swimmer was.

**Split.** We split swimmers randomly 80/20 (`random_state = 42`), giving **6,645 training** and **1,662 test** swimmers. There's one row per swimmer, so nobody can end up in both sets. The two sets look alike (mean target 742.6 vs. 744.2; 51/49 vs. 50/50 women/men). We only touched the test set once, after every model choice was made. A random split tells us how well the model works for swimmers like these, but **it doesn't test future classes**, because training and test swimmers come from the same years. Q4 splits by graduating class, which is closer to how a model like this would really be used, and it found that harder. So our test scores might be a bit optimistic for a brand-new class.

**Metrics**

- **RMSE** (root mean squared error, in FINA points) is what we used to **pick models**. Because the errors are squared, big misses count extra, and a big miss on a recruit is the mistake that actually costs something.
- **MAE** (mean absolute error) in FINA points, in **seconds**, and as a **% of the swimmer's college time** is the typical miss, and it's easy to read. Errors in seconds are dominated by the long events (1% of a 1650 is about 9 seconds), so **% of time is the fairest way to compare events**. To convert, we turn each test swimmer's predicted points into a time using their own base time (from their actual college time and points). We only do this for reporting.
- **R²** is the share of the variation in college performance the model explains. 0 means it's no better than the mean baseline.

## Approaches tried

We came at the question from a few directions: five models scored on the same test swimmers (the main comparison), two data decisions we checked before modeling, and versions of the chosen model with feature groups removed.

### Models on the same test data

<span id="q3-table-3"></span>

| Approach | RMSE (FINA) | MAE (FINA) | R² | MAE (seconds) | MAE (% of time) |
|---|---:|---:|---:|---:|---:|
| **Random forest** (chosen) | **52.243** | **39.839** | **0.530** | **3.355** | **1.809** |
| Linear regression | 53.159 | 40.537 | 0.513 | 3.381 | 1.840 |
| KNN (K = 15) | 56.184 | 43.358 | 0.456 | 3.596 | 1.964 |
| Baseline: high-school best + average change | 59.896 | 45.702 | 0.382 | 3.818 | 2.078 |
| Baseline: training mean | 76.198 | 58.697 | 0.000 | 5.072 | 2.644 |

**Table 3.** All approaches on the same test data (1,662 swimmers). For every column except R², lower is better.

```js
const q3Test = [
  {approach: "Random forest", rmse: 52.243, mae: 39.839, r2: 0.530, sec: 3.355, pct: 1.809},
  {approach: "Linear regression", rmse: 53.159, mae: 40.537, r2: 0.513, sec: 3.381, pct: 1.840},
  {approach: "KNN (K = 15)", rmse: 56.184, mae: 43.358, r2: 0.456, sec: 3.596, pct: 1.964},
  {approach: "Baseline: HS best + avg change", rmse: 59.896, mae: 45.702, r2: 0.382, sec: 3.818, pct: 2.078, baseline: true},
  {approach: "Baseline: training mean", rmse: 76.198, mae: 58.697, r2: 0.000, sec: 5.072, pct: 2.644, baseline: true}
];
const q3Metrics = new Map([
  ["R² (higher is better)", {key: "r2", domain: [0, 0.6], label: "Test R² →"}],
  ["MAE, % of time (lower is better)", {key: "pct", domain: [0, 3], label: "Test MAE, % of college time →"}],
  ["RMSE, FINA points (lower is better)", {key: "rmse", domain: [0, 80], label: "Test RMSE, FINA points →"}],
  ["MAE, FINA points (lower is better)", {key: "mae", domain: [0, 60], label: "Test MAE, FINA points →"}]
]);
const q3Metric = view(Inputs.radio(q3Metrics.keys(), {label: "Metric", value: "R² (higher is better)"}));
```

```js
const m = q3Metrics.get(q3Metric);
const q3Rows = q3Test.map((d) => ({approach: d.approach, value: d[m.key], baseline: d.baseline}));
```

<span id="q3-figure-1"></span>

<div class="card">
  ${resize((width) => accessibleBars(scoreBars(q3Rows, {width, label: m.label, domain: m.domain}), {
    label: `Figure 1. Bar chart of ${q3Metric} on the test set for five approaches`,
    description: q3Rows.map((d) => `${d.approach} ${d.value.toFixed(3)}`).join(", ") + ". Baselines in grey."
  }))}
</div>

**Figure 1.** Test score for each approach. Use the buttons above to switch metrics. Bars go from largest to smallest, and the baselines are grey. The numbers are in [Table 3](#q3-table-3). **All three models beat both baselines on every metric.** R² goes from 0.38 for the high-school baseline to 0.53 for the random forest, and the average miss drops from 2.08% to 1.81% of the swimmer's time. The random forest only edges out linear regression (1.81% vs. 1.84%), which suggests the relationship is mostly linear.

### Two ways to define the primary event

Our definition picks the high-school event with the most FINA points. We compared it with another option: **the event that was the swimmer's best in the most high-school years**. To do that, we converted each grade's best time to FINA points using a base time recovered from the data (`base = time × (points/1000)^(1/3)`, the median for each event and gender).

<span id="q3-table-4"></span>

| Comparison of the two definitions (8,559 swimmers with yearly data) | Value |
|---|---:|
| Swimmers where both definitions pick the same event | 75% |
| Swimmers where they differ | 2,142 |
| Median FINA-point gap between the two events, where they differ | 13.5 |
| Share of those gaps under 20 points | 66% |
| Most common pairs (highest FINA → most years strongest) | 1000 FR → 500 FR (151), 500 FR → 200 FR (99), 1650 FR → 500 FR (98), 1000 FR → 1650 FR (92), 100 FR → 200 FR (85), 100 FR → 50 FR (75) |

**Table 4.** The two primary-event definitions, compared on the full population before any modeling (FR = freestyle).

Most of the disagreements are near-ties between neighboring distances of the same stroke. **We stuck with highest FINA points**, because the "most years" method leans toward events people swim more often (the 500 over the 1000, for example), so it partly measures a swimmer's meet schedule rather than their ability.

### Keeping the 1000 freestyle

The 1000 free stands out from every other event. It's the only one where the typical swimmer got **slower** in college ([Figure 2](#q3-figure-2)).

```js
const q3Improve = [
  ["100 BR", 1.8, 30], ["200 BK", 1.3, 29], ["100 FL", 1.2, 27], ["50 FR", 1.2, 28], ["200 IM", 1.2, 22],
  ["400 IM", 1.1, 17], ["100 FR", 1.1, 23], ["100 BK", 1.1, 27], ["200 BR", 1.0, 30], ["500 FR", 0.6, 20],
  ["200 FL", 0.6, 26], ["200 FR", 0.5, 17], ["1650 FR", 0.2, 7], ["1000 FR", -1.8, 11]
].map(([event, median, swims]) => ({event, median, swims}));
```

<span id="q3-figure-2"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 380, marginLeft: 70, marginRight: 50, marginBottom: 48, style: textStyle,
    ariaLabel: "Figure 2. Bar chart of median percent improvement from high school to college by primary event",
    ariaDescription: "All events are positive except the 1000 free at minus 1.8 percent. The 100 breaststroke is highest at 1.8 percent; the 1650 free is lowest of the positive events at 0.2 percent.",
    x: {label: "Median improvement, % (positive = faster in college) →", grid: true, labelAnchor: "center", labelOffset: 40},
    y: {label: null, domain: q3Improve.map((d) => d.event)},
    marks: [
      Plot.barX(q3Improve, {y: "event", x: "median", fill: (d) => (d.median < 0 ? WOMEN : MEN)}),
      Plot.text(q3Improve, {y: "event", x: "median", text: (d) => d.median.toFixed(1), dx: (d) => (d.median < 0 ? -5 : 5), textAnchor: (d) => (d.median < 0 ? "end" : "start"), fill: "currentColor"}),
      Plot.ruleX([0])
    ]
  }))}
</div>

**Figure 2.** Median % improvement from high-school best to college best, by primary event (all 8,307 swimmers). The 1000 free (−1.8%) is the only event below zero.

<details>
<summary>Data for Figure 2</summary>

| Primary event | Median improvement % | Median college swims in the event |
|---|---:|---:|
| 100 BR | 1.8 | 30 |
| 200 BK | 1.3 | 29 |
| 100 FL | 1.2 | 27 |
| 50 FR | 1.2 | 28 |
| 200 IM | 1.2 | 22 |
| 400 IM | 1.1 | 17 |
| 100 FR | 1.1 | 23 |
| 100 BK | 1.1 | 27 |
| 200 BR | 1.0 | 30 |
| 500 FR | 0.6 | 20 |
| 200 FL | 0.6 | 26 |
| 200 FR | 0.5 | 17 |
| 1650 FR | 0.2 | 7 |
| 1000 FR | −1.8 | 11 |

</details>

We think this is because **the 1000 isn't swum at NCAA championship meets**, so college bests in it come from mid-season dual meets where swimmers aren't rested (no taper). The 1650 is also swum rarely (median 7 college swims, compared with 17–30 for most events), but it *is* raced rested at championships, and it still shows a small improvement. We thought about dropping the 1000 free swimmers but **kept them**. They're real swimmers, and the `event` feature lets the model learn that 1000 free college bests run low.

### Feature-group variants

For my focus area, I also retrained the chosen random forest **without each feature group** (and without single features) to see which information the model can't do without. I compared these versions with **5-fold cross-validation on the training set, not on the test set**, so they get their own table ([Table 13](#q3-table-13), [Figure 7](#q3-figure-7)). None of them beat the full model by more than the normal fold-to-fold noise, so we kept every feature.

## Implementation

**Code:** `notebooks/master_data.ipynb`, section "Question 3".

**Pipelines.** Each model is a scikit-learn `Pipeline`. A `ColumnTransformer` one-hot encodes `event` and `gender` and, for linear regression and KNN only, standardizes the numeric features; then comes the model. The pipeline is refitted inside every cross-validation fold, so the encoder and scaler only ever see that fold's training part.

**Hyperparameter search.** We used `GridSearchCV` with **5-fold `KFold` (shuffled)** on the 6,645 training swimmers and kept the setting with the lowest average CV RMSE. That setting was then refitted on the full training set and scored on the test set exactly once.

<span id="q3-table-5"></span>

| Model | Settings tried | Best | CV RMSE |
|---|---|---|---:|
| Random forest | trees 100, 200 × max depth 5, 10, none × min leaf 1, 5, 20 × features per split √p, 0.5, 1.0 (54 combinations) | 200 trees, depth 10, min leaf 1, half the features per split | **52.87** |
| Linear regression | none | – | 54.42 |
| KNN | K = 3, 5, 7, 11, 15, 25, 50 | K = 15 | 57.24 |
| Baseline: high-school best + average change | none (the average change comes from the training fold) | – | 60.65 |
| Baseline: training mean | none | – | 78.73 |

**Table 5.** Cross-validation on the training set (5 folds), RMSE in FINA points. The test RMSEs in [Table 3](#q3-table-3) are close to these (random forest: 52.24 vs. 52.87), so the models didn't overfit the training data.

**About min leaf = 1.** A leaf with just one swimmer in it sounds like overfitting, but the depth limit of 10 and the averaging over 200 trees keep it in check. The test RMSE (52.24) is no worse than the CV RMSE (52.87).

**How we avoided leakage**

- **One row per swimmer**, so no swimmer is in both the training and test sets. (Q4 needs grouped folds because it has several rows per swimmer. We don't.)
- **Scaling and encoding are fitted inside each fold**, through the pipeline.
- **Missing values are filled with fixed numbers, not statistics** like the mean or median, so nothing calculated from the test set (or the held-out fold) gets into the model.
- **The primary event comes from high-school data**, picked before we looked at college times.
- **Nothing from college** (team, division, college swims) is used as a feature.

**Missing values.** A blank shows up when a swimmer had no time in the event for some high-school year ([Table 2](#q3-table-2)). Dropping those swimmers would have cost up to 887 rows for one feature, so instead we filled each blank with a fixed value (0 for % changes and gaps, meaning "no change"; 12 for the grade of the best time) and added a 0/1 flag column. That way the model can tell a real 0 from a filled-in one.

### Decisions and settings

Every setting below is a choice, even the ones where we just kept scikit-learn's default. An AI assistant suggested several of them, and I (Yanitsa) checked each one against the data and the course material before using it.

<span id="q3-table-6"></span>

| Decision / setting | What we chose | Alternatives | Why |
|---|---|---|---|
| Outlier filter | Drop swimmers whose change is beyond ±15% | No filter; ±10%; ±25% | A change that large is much more likely a data error than a real result; matches Q4. Removes only 6 swimmers, so results barely depend on it. |
| Missing values | Fill 0 (% changes, gaps) or 12 (grade), plus a 0/1 flag per feature | Drop rows; fill with mean/median | Dropping would remove up to 887 swimmers, mostly those with gaps in their high-school record. Fixed values can't leak test information; the flag lets the model treat filled values differently. 0 = "no change"; 12 keeps the grade inside its real range. |
| Target | College best in FINA points | Time in seconds; % change (Q4) | Comparable across events and genders, so one model learns from all 8,307 swimmers. Converted to seconds for reporting. |
| Primary event | Highest high-school FINA points | Event strongest in the most years ([Table 4](#q3-table-4)); national rank | Agrees with the alternative for 75%; the alternative favors events swum more often. |
| Split | Random 80/20, `random_state = 42` | Split by graduating class (Q4) | Kept from the plan. 20% leaves 1,662 test swimmers, enough for per-event errors. The fixed seed makes the split repeatable. It doesn't test future classes (limitations). |
| Cross-validation | 5-fold `KFold`, shuffled | 10 folds; unshuffled; `GroupKFold` | 5 folds is the course default and keeps the 54-setting forest search affordable. Shuffling stops folds from following any row order in the file. Grouping isn't needed with one row per swimmer. |
| Selection metric | Lowest mean CV RMSE | MAE; R² | Penalizes large misses most; MAE and R² are reported for interpretation. |
| Scaling | Standardize numeric features for linear regression and KNN only | Scale for all; none | KNN measures distances, so a feature with large numbers (ranks up to 101) would dominate. Scaling doesn't change unregularized linear predictions, but makes them comparable across features. Trees split on one feature at a time and are not affected. |
| One-hot encoding | Drop the first event (100 BK, the reference) and one gender column (one column: Men = 1) | Keep all columns | With all columns, the dummies add up to a constant, so linear regression has no unique solution. Used the same encoding for every model for consistency; trees and KNN are not hurt by it. |
| Random forest grid | 54 combinations ([Table 5](#q3-table-5)); chosen 200 trees, depth 10, min leaf 1, 0.5 of features | Smaller grid (plan); larger | Depth, leaf size and features per split control how complex each tree is; trees control how much averaging there is. 200 trees and leaf 1 are at the edge of the grid; more trees only cost time, and leaf 1 did not overfit (test ≈ CV). |
| Random forest defaults kept | Bootstrap sampling; squared-error splits | No bootstrap; absolute-error splits | Bootstrap samples make the trees differ, which is what makes averaging help. Squared-error splits match RMSE, our selection metric, and are much faster. |
| KNN grid | K = 3–50; chosen K = 15 | Smaller K range (plan) | Small K follows noise; large K averages swimmers who aren't similar. 15 is inside the grid. |
| KNN defaults kept | Equal weights, Euclidean distance (not tuned) | Distance weighting (Q4 tuned it); Manhattan distance | Kept the defaults to limit the search; KNN was already the weakest model, so we didn't tune it further. Tuning the weights is a possible next step. |
| Linear regression | `LinearRegression`, no regularization | Ridge / Lasso | 22 columns against 6,645 swimmers leaves little room to overfit, and CV and test RMSE agree (54.42 vs 53.16). |

**Table 6.** Q3 decisions and settings.

## Results

**On average, the random forest predicts a swimmer's college best to within 1.81% of their actual time (R² = 0.53). The high-school-best baseline gets 2.08% (R² = 0.38), and the mean baseline gets 2.64%** ([Table 3](#q3-table-3), [Figure 1](#q3-figure-1)). Linear regression is right behind (1.84%, R² 0.51), and KNN comes third (1.96%, R² 0.46). About half the variation in college performance is still unexplained.

### Errors by event and gender

```js
const q3EventOrder = ["50 FR", "100 FR", "200 FR", "500 FR", "1000 FR", "1650 FR", "100 BK", "200 BK", "100 BR", "200 BR", "100 FL", "200 FL", "200 IM", "400 IM"];
const q3ByEvent = [
  ["Men", "50 FR", 18, 51.49, 2.41], ["Men", "200 BR", 33, 51.74, 2.36], ["Men", "100 BK", 29, 54.03, 2.33],
  ["Men", "200 FR", 109, 49.14, 2.28], ["Men", "1000 FR", 52, 48.38, 2.20], ["Men", "100 FL", 39, 47.03, 2.16],
  ["Women", "200 BK", 47, 46.22, 2.10], ["Men", "100 BR", 105, 45.24, 2.03], ["Men", "100 FR", 53, 42.62, 1.96],
  ["Women", "1000 FR", 17, 37.62, 1.85], ["Women", "1650 FR", 29, 39.42, 1.81], ["Men", "500 FR", 136, 41.05, 1.80],
  ["Women", "200 BR", 66, 39.78, 1.78], ["Men", "400 IM", 48, 39.35, 1.75], ["Women", "100 BR", 66, 37.22, 1.75],
  ["Men", "1650 FR", 53, 38.80, 1.74], ["Women", "400 IM", 38, 36.86, 1.73], ["Women", "100 BK", 61, 36.95, 1.70],
  ["Men", "200 FL", 70, 36.76, 1.68], ["Women", "500 FR", 98, 35.73, 1.66], ["Women", "200 IM", 66, 35.93, 1.65],
  ["Men", "200 IM", 43, 35.97, 1.62], ["Men", "200 BK", 51, 35.91, 1.60], ["Women", "200 FL", 71, 35.33, 1.58],
  ["Women", "50 FR", 89, 33.85, 1.54], ["Women", "200 FR", 76, 33.88, 1.52], ["Women", "100 FR", 50, 33.06, 1.49],
  ["Women", "100 FL", 49, 30.68, 1.41]
].map(([sex, event, n, mae, pct]) => ({sex, event, n, mae, pct, small: n < 20}));
const q3Sex = view(Inputs.radio(["Both", "Women", "Men"], {label: "Gender", value: "Both"}));
```

```js
const q3Shown = q3ByEvent
  .filter((d) => q3Sex === "Both" || d.sex === q3Sex)
  .sort((a, b) => q3EventOrder.indexOf(a.event) - q3EventOrder.indexOf(b.event) || a.sex.localeCompare(b.sex));
```

<span id="q3-figure-3"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 340, marginBottom: 60, style: textStyle, grid: true,
    ariaLabel: `Figure 3. Dot chart of random forest test error as percent of time by event, ${q3Sex === "Both" ? "women and men" : q3Sex.toLowerCase()}`,
    ariaDescription: q3Shown.map((d) => `${d.sex} ${d.event} ${d.pct.toFixed(2)} percent`).join(", ") + ". Hollow dots have fewer than 20 test swimmers.",
    x: {label: null, domain: q3EventOrder, tickRotate: -35},
    y: {label: "↑ MAE, % of college time", domain: [1.2, 2.6]},
    color: sexColor,
    symbol: {domain: ["Women", "Men"], range: ["circle", "square"]},
    marks: [
      Plot.dot(q3Shown, {x: "event", y: "pct", stroke: "sex", symbol: "sex", r: 6, strokeWidth: 2, fill: (d) => (d.small ? "none" : d.sex), tip: true,
        title: (d) => `${d.sex}, ${d.event}\n${d.pct.toFixed(2)}% (${d.mae.toFixed(1)} FINA points)\n${d.n} test swimmers`})
    ]
  }))}
</div>

**Figure 3.** Random forest test error (MAE as % of college time) by primary event and gender. Use the buttons above to pick a gender. Hollow markers are groups with fewer than 20 test swimmers (men's 50 free, women's 1000 free), so their errors are less reliable. Overall the error is 1.66% for women and 1.96% for men. **Women are predicted more accurately than men in almost every event**, and men's short events (50 free, 100 back, 200 breast) are the hardest. Every group falls between about 1.4% and 2.4%. One possible explanation, which we didn't test, is that men's times change more, and less predictably, between high school and college (Q4 found that men improve more on average).

<span id="q3-table-7"></span>

<details open>
<summary>Data for Figure 3 (updates with the gender choice)</summary>

${html`<table>
  <thead><tr><th>Gender</th><th>Event</th><th style="text-align:right">Test swimmers</th><th style="text-align:right">MAE (FINA)</th><th style="text-align:right">MAE (% of time)</th></tr></thead>
  <tbody>${q3Shown.map((d) => html`<tr><td>${d.sex}</td><td>${d.event}</td><td style="text-align:right">${d.n}</td><td style="text-align:right">${d.mae.toFixed(2)}</td><td style="text-align:right">${d.pct.toFixed(2)}</td></tr>`)}</tbody>
</table>`}

**Table 7.** Random forest test error by gender and event (FR = free, BK = back, BR = breast, FL = fly, IM = individual medley).

</details>

### Predicted against actual

The predictions have a correlation of 0.73 with the actual college scores. But predictions only range from 587 to 949 FINA points, while actual scores go from 463 to 1029, so **the predictions are squeezed toward the middle**. [Figure 4](#q3-figure-4) shows what that looks like: swimmers who ended up slow were predicted too fast, and swimmers who ended up fast were predicted too slow.

```js
const q3Bands = [
  {band: "Below 600", n: 54, bias: 116.6}, {band: "600–650", n: 114, bias: 63.2}, {band: "650–700", n: 281, bias: 25.7},
  {band: "700–750", n: 442, bias: 2.1}, {band: "750–800", n: 417, bias: -18.9}, {band: "800–850", n: 224, bias: -35.5},
  {band: "850–900", n: 97, bias: -48.7}, {band: "Above 900", n: 33, bias: -80.7}
];
```

<span id="q3-figure-4"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 320, marginLeft: 60, marginBottom: 48, style: textStyle,
    ariaLabel: "Figure 4. Bar chart of average prediction error by actual college score band",
    ariaDescription: "Average predicted minus actual: below 600, plus 116.6; 600 to 650, plus 63.2; 650 to 700, plus 25.7; 700 to 750, plus 2.1; 750 to 800, minus 18.9; 800 to 850, minus 35.5; 850 to 900, minus 48.7; above 900, minus 80.7.",
    x: {label: "Actual college score, FINA points", domain: q3Bands.map((d) => d.band), labelAnchor: "center", labelOffset: 40},
    y: {label: "↑ Average error, predicted − actual (FINA points)", grid: true},
    marks: [
      Plot.barY(q3Bands, {x: "band", y: "bias", fill: (d) => (d.bias > 0 ? TEAL : PURPLE)}),
      Plot.text(q3Bands, {x: "band", y: "bias", text: (d) => `${d.bias > 0 ? "+" : ""}${d.bias.toFixed(1)}`, dy: (d) => (d.bias > 0 ? -8 : 8), fill: "currentColor"}),
      Plot.ruleY([0])
    ]
  }))}
</div>

**Figure 4.** Random forest test errors grouped by each swimmer's **actual** college score. Positive (teal) means predicted too fast; negative (purple) means predicted too slow.

<span id="q3-table-8"></span>

<details>
<summary>Data for Figure 4</summary>

| Actual college score (FINA) | Test swimmers | Average error (predicted − actual) |
|---|---:|---:|
| Below 600 | 54 | +116.6 |
| 600–650 | 114 | +63.2 |
| 650–700 | 281 | +25.7 |
| 700–750 | 442 | +2.1 |
| 750–800 | 417 | −18.9 |
| 800–850 | 224 | −35.5 |
| 850–900 | 97 | −48.7 |
| Above 900 | 33 | −80.7 |

**Table 8.** Average error in each actual-score band.

</details>

**That doesn't mean the model is biased, though.** If you group swimmers by their **predicted** score instead (five equal groups), the average error is within ±6 points in every group, and the slope of actual on predicted is 1.04 (1 would be perfect). So a swimmer predicted at 800 really does score about 800 on average. Any model with R² below 1 shows this squeezing when you group by the actual value: swimmers who ended up at the extremes got there partly because of things the model can't see, so it pulls them back toward the middle.

- **39%** of predictions land within 25 FINA points of the actual score.
- **86 swimmers (5%)** are off by more than 100 points, mostly swimmers who got a lot slower in college. High-school data has no way of seeing that coming. Injury or burnout might explain some of it, but we can't check that.
- The fastest swimmer in the test set (1029 points) was predicted at 949. Trees and nearest neighbors predict averages of training swimmers, so they can't go beyond the range they've already seen, and elite swimmers end up under-predicted.

_TODO: scatter of the 1,662 individual predicted vs actual points (export from the notebook, Step 13 or later)._

<!--
```js
// TODO: replace with exported test predictions: [{predicted, actual, sex}]
const q3Scatter = [];
```
<div class="card">
  ${resize((width) => Plot.plot({
    width: Math.min(width, 560), height: 420, style: textStyle, grid: true,
    ariaLabel: "Figure X. Scatter plot of predicted against actual college FINA points, test set",
    ariaDescription: "TODO",
    x: {label: "Predicted college FINA points →"}, y: {label: "↑ Actual college FINA points"},
    color: sexColor,
    marks: [Plot.line([[450, 450], [1050, 1050]], {stroke: "gray", strokeDasharray: "4,4"}),
            Plot.dot(q3Scatter, {x: "predicted", y: "actual", stroke: "sex", r: 2, opacity: 0.5})]
  }))}
</div>
-->

### Linear regression coefficients

_TODO: Step 14 results (linear regression coefficients) not exported yet._

<!--
```js
// TODO: fill from Step 14: [{feature, coef}] (standardized numeric features, so coefficients are comparable)
const q3Coefs = [];
```
<div class="card">
  ${resize((width) => Plot.plot({
    width, marginLeft: 180, style: textStyle,
    ariaLabel: "Figure X. Bar chart of linear regression coefficients", ariaDescription: "TODO",
    x: {label: "Coefficient (FINA points per standard deviation) →", grid: true}, y: {label: null},
    marks: [Plot.barX(q3Coefs, {y: "feature", x: "coef", sort: {y: "-x"}, fill: MEN}), Plot.ruleX([0])]
  }))}
</div>
-->

### Focus area: what the random forest relies on

_Yanitsa Ivanova · focus area: Ensemble methods / random forests._

> I will focus on using random forest regression to predict a swimmer's best college time in their primary event. I am interested in how best time, national ranking, improvement rate, event specialization and NISCA All-America status work together, since their relationships with college performance may not be straightforward. Beyond the lecture material, I will shuffle each feature, and each group of related features, in the holdout data to see how much the prediction error rises. I will then retrain the model without individual features or groups of related features to determine which information adds unique value rather than repeating what another feature already captures, and which features the model relies on most.

**Why a random forest?** A random forest is an **ensemble** of decision trees. Each tree is trained on a bootstrap sample of the swimmers (drawn with replacement), each split only gets to choose from a random subset of features (half of them, here), and the final prediction is the average over all trees. A single tree overfits easily, but averaging lots of different trees cancels out much of that. Trees can also pick up non-linear patterns and interactions (say, improvement mattering only at some speed levels) without us having to spell them out.

A forest doesn't give you coefficients to read, so I used four methods we didn't cover in class to figure out what it relies on. The feature groups are listed in [Table 2](#q3-table-2).

<span id="q3-table-9"></span>

| Method | What it does | How | What it tells us |
|---|---|---|---|
| **Permutation importance, single feature** | Breaks one feature and measures the damage | Shuffle one column of the **test** set (destroying its link to the target), re-predict with the trained model, record how much RMSE rises; repeat 10 times and average | How much the *trained* model depends on that column. If two features carry the same information, the model falls back on the other, so each looks unimportant: overlap is **under**-counted. |
| **Permutation importance, group** | Same, for a group of related features | Shuffle all columns of a group **with the same row order**, so they stay consistent with each other but no longer match the swimmer | How much the model depends on the group's information as a whole, which fixes the overlap problem within a group. |
| **Built-in (impurity) importance** | Scikit-learn's `feature_importances_` | For each feature, add up how much its splits reduced squared error across all trees, then normalize to sum to 1 | Computed on the **training** data, for free. Known bias: features with many distinct values offer more possible splits, so they get chosen (and credited) more often, even if they don't help predict new data. |
| **Retraining without features (ablation)** | Removes information and lets the model adapt | Drop a feature (with its missing flag) or a whole group, re-run 5-fold CV on the training set with the same settings, compare CV RMSE | Whether the information is **irreplaceable**: if the rest of the features can stand in for it, RMSE barely moves. |
| **Partial dependence** | Shows the *shape* of the effect | Set a feature (here two) to a fixed value for every swimmer, average the predictions, repeat over a grid of values | How the prediction changes with a feature, averaged over the other features' real values. |

**Table 9.** The interpretation methods used in this section.

#### Permutation importance

```js
const q3Single = [
  ["usa_best_rank_hs", 11.66, 0.61, "Performance level"], ["hs_pb_fina", 10.40, 0.37, "Performance level"],
  ["hs_pb_pctile_class", 5.41, 0.46, "Performance level"], ["senior_off_pb_pct", 1.43, 0.23, "Improvement"],
  ["event", 1.01, 0.10, "Event and gender"], ["hs_trend_pct_per_year", 0.33, 0.07, "Improvement"],
  ["gain_11_12_pct", 0.12, 0.07, "Improvement"], ["usa_best_rank_in_age", 0.12, 0.04, "Performance level"],
  ["hs_pb_grade", 0.09, 0.06, "Improvement"], ["n_hs_events", 0.08, 0.07, "Specialization"],
  ["senior_off_pb_pct_missing", 0.07, 0.02, "Improvement"], ["specialization_gap", 0.06, 0.03, "Specialization"],
  ["gain_10_11_pct", 0.06, 0.06, "Improvement"], ["gender", 0.06, 0.02, "Event and gender"],
  ["gain_11_12_pct_missing", 0.01, 0.01, "Improvement"], ["hs_trend_pct_per_year_missing", 0.01, 0.00, "Improvement"],
  ["specialization_gap_missing", 0.01, 0.00, "Specialization"], ["nisca_best_place", 0.01, 0.05, "NISCA All-America"],
  ["hs_pb_grade_missing", 0.00, 0.00, "Improvement"], ["n_hs_swims", -0.01, 0.05, "Specialization"],
  ["gain_10_11_pct_missing", -0.01, 0.01, "Improvement"], ["nisca_records", -0.02, 0.04, "NISCA All-America"]
].map(([feature, inc, sd, group]) => ({feature, inc, sd, group}));
const q3Top = q3Single.slice(0, 10);
const q3Groups = [
  {group: "Performance level", inc: 37.30, sd: 1.15, sum: 27.6},
  {group: "Improvement", inc: 3.20, sd: 0.17, sum: 2.2},
  {group: "Event and gender", inc: 0.99, sd: 0.15, sum: 1.1},
  {group: "Specialization", inc: 0.17, sd: 0.12, sum: 0.1},
  {group: "NISCA All-America", inc: -0.05, sd: 0.06, sum: 0}
];
```

<span id="q3-figure-5"></span>

<div class="grid grid-cols-2">
  <div class="card">
    <h2>One feature shuffled (top 10)</h2>
    ${resize((width) => Plot.plot({
      width, height: 360, marginLeft: 175, marginRight: 50, marginBottom: 48, style: textStyle,
      ariaLabel: "Figure 5a. Bar chart of test RMSE increase when one feature is shuffled, top 10 features",
      ariaDescription: q3Top.map((d) => `${d.feature} ${d.inc.toFixed(2)}`).join(", ") + ". Error bars show plus or minus one standard deviation over 10 repeats.",
      x: {label: "Increase in test RMSE (FINA points) →", grid: true, domain: [0, 40], labelAnchor: "center", labelOffset: 40},
      y: {label: null, domain: q3Top.map((d) => d.feature)},
      color: {...groupColor, legend: false},
      marks: [
        Plot.barX(q3Top, {y: "feature", x: "inc", fill: "group"}),
        Plot.ruleY(q3Top, {y: "feature", x1: (d) => d.inc - d.sd, x2: (d) => d.inc + d.sd, stroke: "currentColor"}),
        Plot.text(q3Top, {y: "feature", x: (d) => d.inc + d.sd, text: (d) => d.inc.toFixed(2), dx: 5, textAnchor: "start", fill: "currentColor"}),
        Plot.ruleX([0])
      ]
    }))}
  </div>
  <div class="card">
    <h2>Whole group shuffled</h2>
    ${resize((width) => Plot.plot({
      width, height: 360, marginLeft: 140, marginRight: 50, marginBottom: 48, style: textStyle,
      ariaLabel: "Figure 5b. Bar chart of test RMSE increase when a whole feature group is shuffled, with the sum of single-feature increases marked",
      ariaDescription: "Group shuffle versus sum of single features: performance level 37.30 versus 27.6; improvement 3.20 versus about 2.2; event and gender 0.99 versus 1.1; specialization 0.17 versus 0.1; NISCA All-America minus 0.05 versus about 0.",
      x: {label: "Increase in test RMSE (FINA points) →", grid: true, domain: [-1, 40], labelAnchor: "center", labelOffset: 40},
      y: {label: null, domain: q3Groups.map((d) => d.group)},
      color: groupColor,
      marks: [
        Plot.barX(q3Groups, {y: "group", x: "inc", fill: "group"}),
        Plot.tickX(q3Groups, {y: "group", x: "sum", stroke: "currentColor", strokeWidth: 3, strokeDasharray: "3,2"}),
        Plot.text(q3Groups, {y: "group", x: (d) => Math.max(d.inc, d.sum), text: (d) => d.inc.toFixed(2), dx: 5, textAnchor: "start", fill: "currentColor"}),
        Plot.ruleX([0])
      ]
    }))}
  </div>
</div>

**Figure 5.** Permutation importance on the test set (10 repeats; test RMSE without shuffling is 52.24). **Left (5a):** one feature shuffled at a time, top 10 of 22, colored by group (the legend is on the right); whiskers show ±1 standard deviation. **Right (5b):** the whole group shuffled together; the dashed tick is the **sum of the single-feature increases** for that group. Both panels use the same x-axis.

**The model leans heavily on performance level.** Shuffling that whole group pushes test RMSE from 52.2 to about 89.5, which is **worse than just predicting the mean (76.2)**. It's also more than the single-feature effects added together (37.3 vs. 27.6), which tells us the speed features overlap: shuffle just one, and the model falls back on the others. Improvement comes in a clear second (+3.2 as a group), and event and gender add about 1. Specialization adds very little. NISCA All-America status added no measurable predictive information to our model, given the other features, possibly because national rank already picks out the All-Americans.

<span id="q3-table-10"></span><span id="q3-table-11"></span>

<details>
<summary>Data for Figure 5</summary>

| Feature | RMSE increase | Std | Group |
|---|---:|---:|---|
| `usa_best_rank_hs` | 11.66 | 0.61 | Performance level |
| `hs_pb_fina` | 10.40 | 0.37 | Performance level |
| `hs_pb_pctile_class` | 5.41 | 0.46 | Performance level |
| `senior_off_pb_pct` | 1.43 | 0.23 | Improvement |
| `event` | 1.01 | 0.10 | Event and gender |
| `hs_trend_pct_per_year` | 0.33 | 0.07 | Improvement |
| `gain_11_12_pct` | 0.12 | 0.07 | Improvement |
| `usa_best_rank_in_age` | 0.12 | 0.04 | Performance level |
| `hs_pb_grade` | 0.09 | 0.06 | Improvement |
| `n_hs_events` | 0.08 | 0.07 | Specialization |
| `senior_off_pb_pct_missing` | 0.07 | 0.02 | Improvement |
| `specialization_gap` | 0.06 | 0.03 | Specialization |
| `gain_10_11_pct` | 0.06 | 0.06 | Improvement |
| `gender` | 0.06 | 0.02 | Event and gender |
| `gain_11_12_pct_missing` | 0.01 | 0.01 | Improvement |
| `hs_trend_pct_per_year_missing` | 0.01 | 0.00 | Improvement |
| `specialization_gap_missing` | 0.01 | 0.00 | Specialization |
| `nisca_best_place` | 0.01 | 0.05 | NISCA All-America |
| `hs_pb_grade_missing` | 0.00 | 0.00 | Improvement |
| `n_hs_swims` | −0.01 | 0.05 | Specialization |
| `gain_10_11_pct_missing` | −0.01 | 0.01 | Improvement |
| `nisca_records` | −0.02 | 0.04 | NISCA All-America |

**Table 10.** Permutation importance with one feature shuffled at a time (all 22 columns, test set).

| Group | RMSE increase | Std | Sum of single-feature increases |
|---|---:|---:|---:|
| Performance level | 37.30 | 1.15 | 27.6 |
| Improvement | 3.20 | 0.17 | about 2.2 |
| Event and gender | 0.99 | 0.15 | 1.1 |
| Specialization | 0.17 | 0.12 | 0.1 |
| NISCA All-America | −0.05 | 0.06 | about 0 |

**Table 11.** Permutation importance with whole groups shuffled together (test set).

</details>

#### Built-in importance against permutation importance

```js
const q3Ranks = [
  ["hs_pb_fina", 0.287, 1, 2], ["hs_pb_pctile_class", 0.277, 2, 3], ["usa_best_rank_hs", 0.170, 3, 1],
  ["event", 0.038, 4, 5], ["hs_trend_pct_per_year", 0.033, 5, 6], ["senior_off_pb_pct", 0.033, 6, 4],
  ["gain_10_11_pct", 0.024, 7, 13], ["gain_11_12_pct", 0.023, 8, 7], ["n_hs_swims", 0.020, 9, 20],
  ["specialization_gap", 0.018, 10, 12], ["usa_best_rank_in_age", 0.018, 11, 8], ["nisca_best_place", 0.017, 12, 18],
  ["n_hs_events", 0.011, 13, 10], ["hs_pb_grade", 0.010, 14, 9], ["nisca_records", 0.007, 15, 22],
  ["senior_off_pb_pct_missing", 0.003, 16, 11], ["gender", 0.003, 17, 14], ["gain_11_12_pct_missing", 0.002, 18, 15],
  ["gain_10_11_pct_missing", 0.002, 19, 21], ["specialization_gap_missing", 0.001, 20, 17],
  ["hs_trend_pct_per_year_missing", 0.001, 21, 16], ["hs_pb_grade_missing", 0.000, 22, 19]
].map(([feature, imp, builtin, perm]) => ({feature, imp, builtin, perm}));
const q3RankLong = q3Ranks.flatMap((d) => [
  {feature: d.feature, method: "Built-in (training)", rank: d.builtin},
  {feature: d.feature, method: "Permutation (test)", rank: d.perm}
]);
```

<span id="q3-figure-6"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 560, marginLeft: 210, marginBottom: 48, style: textStyle,
    ariaLabel: "Figure 6. Dumbbell chart comparing each feature's rank under built-in importance and permutation importance",
    ariaDescription: "Both methods rank the three speed features in the top three. Largest disagreements: n_hs_swims built-in rank 9, permutation rank 20; gain_10_11_pct 7 versus 13; nisca_best_place 12 versus 18; nisca_records 15 versus 22. Full ranks in the table below.",
    x: {label: "Rank (1 = most important) →", domain: [0.5, 22.5], ticks: [1, 5, 10, 15, 20, 22], grid: true, labelAnchor: "center", labelOffset: 40},
    y: {label: null, domain: q3Ranks.map((d) => d.feature)},
    color: {domain: ["Built-in (training)", "Permutation (test)"], range: [PURPLE, TEAL], legend: true},
    symbol: {domain: ["Built-in (training)", "Permutation (test)"], range: ["circle", "square"]},
    marks: [
      Plot.ruleY(q3Ranks, {y: "feature", x1: "builtin", x2: "perm", stroke: "currentColor", strokeOpacity: 0.5}),
      Plot.dot(q3RankLong, {y: "feature", x: "rank", fill: "method", symbol: "method", r: 5, tip: true})
    ]
  }))}
</div>

**Figure 6.** Each feature's rank by built-in importance (purple circles, from the training data) and permutation importance (teal squares, from the test data), sorted by built-in rank. The longer the line between them, the more the two methods disagree.

<span id="q3-table-12"></span>

<details>
<summary>Data for Figure 6</summary>

| Feature | Built-in importance | Built-in rank | Permutation rank |
|---|---:|---:|---:|
| `hs_pb_fina` | 0.287 | 1 | 2 |
| `hs_pb_pctile_class` | 0.277 | 2 | 3 |
| `usa_best_rank_hs` | 0.170 | 3 | 1 |
| `event` | 0.038 | 4 | 5 |
| `hs_trend_pct_per_year` | 0.033 | 5 | 6 |
| `senior_off_pb_pct` | 0.033 | 6 | 4 |
| `gain_10_11_pct` | 0.024 | 7 | 13 |
| `gain_11_12_pct` | 0.023 | 8 | 7 |
| `n_hs_swims` | 0.020 | 9 | 20 |
| `specialization_gap` | 0.018 | 10 | 12 |
| `usa_best_rank_in_age` | 0.018 | 11 | 8 |
| `nisca_best_place` | 0.017 | 12 | 18 |
| `n_hs_events` | 0.011 | 13 | 10 |
| `hs_pb_grade` | 0.010 | 14 | 9 |
| `nisca_records` | 0.007 | 15 | 22 |
| `senior_off_pb_pct_missing` | 0.003 | 16 | 11 |
| `gender` | 0.003 | 17 | 14 |
| `gain_11_12_pct_missing` | 0.002 | 18 | 15 |
| `gain_10_11_pct_missing` | 0.002 | 19 | 21 |
| `specialization_gap_missing` | 0.001 | 20 | 17 |
| `hs_trend_pct_per_year_missing` | 0.001 | 21 | 16 |
| `hs_pb_grade_missing` | 0.000 | 22 | 19 |

**Table 12.** Built-in (impurity) importance and both rankings.

</details>

Both methods agree that the three speed features matter most (73% of the built-in importance). Where they disagree is interesting, though. Built-in importance puts class percentile almost level with FINA points, but on the test set the model barely needs it, because it repeats what FINA points already say. Built-in importance also favors features with **lots of distinct values**: `n_hs_swims` ranks 9th built-in but 20th by permutation, and `gain_10_11_pct` 7th vs. 13th. That's the known bias described in [Table 9](#q3-table-9), so I trust **permutation importance more** here.

#### Retraining without features and groups

```js
const q3Ablation = [
  ["Performance level", "Group", 65.14, 12.27], ["usa_best_rank_hs", "Feature", 54.93, 2.06],
  ["hs_pb_fina", "Feature", 54.32, 1.46], ["Improvement", "Group", 53.83, 0.96],
  ["Event and gender", "Group", 53.79, 0.92], ["hs_pb_pctile_class", "Feature", 53.21, 0.35],
  ["senior_off_pb_pct", "Feature", 52.95, 0.08], ["Specialization", "Group", 52.93, 0.06],
  ["usa_best_rank_in_age", "Feature", 52.92, 0.06], ["specialization_gap", "Feature", 52.92, 0.05],
  ["n_hs_swims", "Feature", 52.91, 0.05], ["hs_trend_pct_per_year", "Feature", 52.88, 0.01],
  ["n_hs_events", "Feature", 52.87, 0.01], ["gain_10_11_pct", "Feature", 52.87, 0.00],
  ["nisca_best_place", "Feature", 52.86, -0.01], ["nisca_records", "Feature", 52.86, -0.01],
  ["hs_pb_grade", "Feature", 52.85, -0.01], ["NISCA All-America", "Group", 52.85, -0.01],
  ["gain_11_12_pct", "Feature", 52.79, -0.07]
].map(([removed, type, cv, inc]) => ({removed, type, cv, inc}));
```

<span id="q3-figure-7"></span>

<div class="card">
  ${resize((width) => Plot.plot({
    width, height: 520, marginLeft: 180, marginRight: 50, marginBottom: 48, style: textStyle,
    ariaLabel: "Figure 7. Bar chart of the increase in cross-validated RMSE when the random forest is retrained without each feature or group",
    ariaDescription: "Performance level group plus 12.27; usa_best_rank_hs plus 2.06; hs_pb_fina plus 1.46; improvement group plus 0.96; event and gender group plus 0.92; hs_pb_pctile_class plus 0.35; all others between minus 0.07 and plus 0.08, inside the noise band of plus or minus 0.1.",
    x: {label: "Increase in CV RMSE vs full model (52.87) →", grid: true, labelAnchor: "center", labelOffset: 40},
    y: {label: null, domain: q3Ablation.map((d) => d.removed)},
    color: {domain: ["Group", "Feature"], range: [TEAL, PURPLE], legend: true},
    marks: [
      Plot.rectX([{x1: -0.1, x2: 0.1}], {x1: "x1", x2: "x2", fill: BASE, fillOpacity: 0.2}),
      Plot.barX(q3Ablation, {y: "removed", x: "inc", fill: "type"}),
      Plot.text(q3Ablation, {y: "removed", x: "inc", text: (d) => d.inc.toFixed(2), dx: (d) => (d.inc < 0 ? -5 : 5), textAnchor: (d) => (d.inc < 0 ? "end" : "start"), fill: "currentColor"}),
      Plot.ruleX([0])
    ]
  }))}
</div>

**Figure 7.** The tuned random forest retrained without each feature (and its missing flag) or each group, showing the increase in 5-fold CV RMSE on the **training set** (full model: 52.87). The grey band (±0.1) is about the size of the normal fold-to-fold noise, so changes inside it don't mean much.

<span id="q3-table-13"></span>

<details>
<summary>Data for Figure 7</summary>

| Removed | Type | CV RMSE | Increase |
|---|---|---:|---:|
| Performance level | Group | 65.14 | 12.27 |
| `usa_best_rank_hs` | Feature | 54.93 | 2.06 |
| `hs_pb_fina` | Feature | 54.32 | 1.46 |
| Improvement | Group | 53.83 | 0.96 |
| Event and gender | Group | 53.79 | 0.92 |
| `hs_pb_pctile_class` | Feature | 53.21 | 0.35 |
| `senior_off_pb_pct` | Feature | 52.95 | 0.08 |
| Specialization | Group | 52.93 | 0.06 |
| `usa_best_rank_in_age` | Feature | 52.92 | 0.06 |
| `specialization_gap` | Feature | 52.92 | 0.05 |
| `n_hs_swims` | Feature | 52.91 | 0.05 |
| `hs_trend_pct_per_year` | Feature | 52.88 | 0.01 |
| `n_hs_events` | Feature | 52.87 | 0.01 |
| `gain_10_11_pct` | Feature | 52.87 | 0.00 |
| `nisca_best_place` | Feature | 52.86 | −0.01 |
| `nisca_records` | Feature | 52.86 | −0.01 |
| `hs_pb_grade` | Feature | 52.85 | −0.01 |
| NISCA All-America | Group | 52.85 | −0.01 |
| `gain_11_12_pct` | Feature | 52.79 | −0.07 |

**Table 13.** Retraining without features and groups (cross-validation on the training set, not the test set).

</details>

- **Performance level is the only group the model really can't do without** (+12.3). Its single features only add up to about 3.9, so there's a lot of overlap between them. National rank carries the most information the others don't have (+2.1).
- **Improvement only matters as a group** (+1.0). Take out any single improvement feature and nothing measurable changes, because the rest carry similar information.
- **Event and gender** add +0.9.
- **Specialization and NISCA All-America** didn't add any unique predictive information to our models, given the other features. That doesn't mean they have nothing to do with college performance; their information may already be covered by speed and rank.

**Shuffling and retraining answer different questions.** Taking out the performance group and retraining raises RMSE by 12.3, but shuffling it in the trained model raises it by 37.3. A retrained model learns to estimate speed from what's left (it still beats the mean baseline, 65.1 vs. 78.7). A model that's handed shuffled values just gets misled by wrong numbers. **Shuffling tells you what the trained model depends on; retraining tells you which information can't be replaced.**

#### Partial dependence: high-school level × improvement trend

I computed the two-way partial dependence of the prediction on `hs_pb_fina` and `hs_trend_pct_per_year` (random forest, 2,000 training swimmers, grid from the 5th to the 95th percentile of each feature). The values below are **approximate; I read them off the notebook's chart**.

<span id="q3-table-14"></span>

| Reading (approximate) | Value |
|---|---|
| (A) Predicted college FINA at 660 → 840 high-school FINA points | about 708 → about 782 |
| (A) Slow vs typical vs fast improvers | lines nearly overlap; slow improvers about 2–3 points lower |
| (B) Prediction at lower / middle / higher high-school level | about 713 / 746 / 779 (about 30 points apart) |
| (B) Change across improvement rates | almost flat; a rise of about 5–7 points between −0.5% and about +0.5% per year |

**Table 14.** Partial dependence readings (approximate, from the notebook chart).

_TODO: Step 19 partial dependence grid not exported yet. Export the grid values to draw Figure 8 (A: x = high-school FINA, one line per improvement level; B: x = improvement %/year, one line per high-school level)._

<span id="q3-figure-8"></span>

<!--
```js
// TODO: fill from the Step 19 grid export.
// A: [{hs_fina, level: "Slow" | "Typical" | "Fast", pred}]   B: [{trend, level: "Lower" | "Middle" | "Higher", pred}]
const q3PdA = [];
const q3PdB = [];
```
<div class="grid grid-cols-2">
  <div class="card">${resize((width) => Plot.plot({
    width, height: 300, style: textStyle, grid: true,
    ariaLabel: "Figure 8a. Line chart of predicted college FINA points against high-school FINA points, one line per improvement level", ariaDescription: "TODO",
    x: {label: "High-school FINA points →"}, y: {label: "↑ Predicted college FINA points"},
    color: {domain: ["Slow", "Typical", "Fast"], range: [PURPLE, TEAL, GREEN], legend: true},
    marks: [Plot.line(q3PdA, {x: "hs_fina", y: "pred", stroke: "level"})]
  }))}</div>
  <div class="card">${resize((width) => Plot.plot({
    width, height: 300, style: textStyle, grid: true,
    ariaLabel: "Figure 8b. Line chart of predicted college FINA points against high-school improvement trend, one line per high-school level", ariaDescription: "TODO",
    x: {label: "High-school improvement, % per year →"}, y: {label: "↑ Predicted college FINA points"},
    color: {domain: ["Lower", "Middle", "Higher"], range: [PURPLE, TEAL, GREEN], legend: true},
    marks: [Plot.line(q3PdB, {x: "trend", y: "pred", stroke: "level"})]
  }))}</div>
</div>
-->

Predictions go up with high-school level, but by less than one point per point (74 college points over 180 high-school points). Part of the reason is that the other speed features (national rank, class percentile) stay at their real values and carry some of the speed effect. Improvement rate makes almost no difference, apart from a small bump of about 5–7 points around zero, and the curves have the same shape at every high-school level, so there's no sign of an interaction. **Basically, the model takes a prediction driven by high-school level and adds a small "still improving" adjustment, which mostly works as a penalty for swimmers whose times got worse in high school.**

#### Focus-area summary

Performance level dominates (+37 when the group is shuffled, +12 when it's removed and the model retrained). The speed features mostly repeat each other, and national rank has the most information of its own. Improvement helps a little, only as a group, and mostly as a penalty for swimmers whose times got worse in high school. Specialization and NISCA All-America status didn't add unique predictive information given the other features. **What I learned about the methods:** shuffling one feature at a time understates features that overlap, so shuffling whole groups and retraining gave a more accurate picture. Built-in importance favored features with lots of distinct values that made no measurable difference to test predictions.

## Interpretation and limitations

**What the results show.** Yes, we can predict it, with moderate accuracy. Using only high-school information, the random forest predicts a swimmer's college best in their primary event **to within 1.8% of their actual time on average** (R² 0.53). That's a little better than linear regression (1.84%, 0.51) and KNN (1.96%, 0.46), and all three beat the high-school-best + average-change baseline (2.08%, 0.38). Women are easier to predict (1.66%) than men (1.96%), and men's short events are the hardest. Almost all of the useful information comes from how fast the swimmer already was.

**What they don't show.** About half the variation is still unexplained, and the biggest misses are swimmers who got a lot slower in college. Nothing here is causal either. A feature that added little to these models could still matter for college swimming; our models just didn't find predictive information in it beyond what the other features already had.

**Our starting assumptions (from the Project Execution Plan)**

<span id="q3-table-15"></span>

| Assumption | Now |
|---|---|
| High-school best times predict college best times | **Supported**: R² 0.53, and the performance group dominates every importance measure |
| Improvement rate helps | **Weakly supported**: a small effect (+1.0 CV RMSE when removed as a group, +3.2 when shuffled), mostly a penalty for swimmers whose times got worse |
| Event specialization helps | **Not supported by our models**: no measurable predictive information given the other features. This isn't evidence that specialization has no effect. |
| NISCA All-America status helps | **Not supported by our models**, possibly because national rank already identifies the same swimmers |

**Table 15.** Our starting assumptions and what the results say about them.

**What could make these results wrong**

- **The FINA scale moves.** SwimCloud's points seem to use the record at the time of each swim, so the same time can get slightly different points in different seasons.
- **The 1000 free.** College bests in it come from dual meets where swimmers aren't rested, so they understate ability ([Figure 2](#q3-figure-2)). We kept these swimmers and let the `event` feature handle it.
- **Elite swimmers get under-predicted.** The eight swimmers above 1000 points, and others near the top, sit beyond most of the training data, and trees and nearest neighbors can't predict past what they've seen ([Figure 4](#q3-figure-4)).
- **Data sources.** College bests come from SwimCloud and weren't checked against official NCAA records. We matched SwimCloud profiles by name and confirmed them with swim times, but a few wrong matches could still be in there.
- **Who's in the data.** Only nationally ranked youth swimmers who swam their primary event in college, so the results may not carry over to other swimmers.
- **Random split.** Training and test swimmers come from the same classes, so we can't say how well the model would do on a future class. Q4 found that splitting by class was harder than a random split.

**What we'd try next.** Train on all of each swimmer's events (more data per event) but still test only on primary events; split by graduating class like Q4; tune KNN's weighting; and once Step 14 is exported, compare the linear coefficients with the forest's importance rankings.

_Code: `notebooks/master_data.ipynb`, section "Question 3"._
