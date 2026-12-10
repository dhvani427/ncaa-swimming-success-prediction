---
title: Q2 · D1 Championship Qualification
---

```js
import * as Plot from "npm:@observablehq/plot";
import {confusionMatrix} from "./components/charts.js";
```

# Q2 · D1 Championship Qualification

> Among swimmers who competed in Division I, can we predict who will qualify for the D1 NCAA Championships in an individual event at least once, based on their high-school performance?
>
> _Classification · target `made_d1_champs` · metric: F1 for "qualified"_

## Question

Q1 asked who reaches Division I. Q2 asks the next question: **given that a swimmer is in D1, will they reach the NCAA Championships**, the meet where only the fastest college swimmers in the country compete? If high-school results can pick out future NCAA qualifiers, they're useful for recruiting and for setting expectations. If not, college development matters more than where a swimmer starts.

**What changed since the Project Execution Plan.** The proposal asked about "the NCAA Championships" for any swimmer. We narrowed it to **D1 swimmers** and the **D1 Championships** for two reasons. First, it makes Q2 a genuinely different question from Q1 rather than a harder version of it. Second, D2 and D3 championships have much slower qualifying standards, so mixing them would blur what "qualifying" means. We still test the broader version (any division, all swimmers) as a robustness check (Table 11).

## Design

**Data and population.** The 7,379 swimmers from the Q1 population (Table 1a on the [Q1 page](./q1-d1-participation)) who competed in D1. Each row is one swimmer.

**Target.** `made_d1_champs` = 1 if SwimCloud shows the swimmer competed in an individual event at the NCAA Division I Championships at least once (`ncaa_d1_champs_individual`), otherwise 0. Relay-only appearances don't count.

**Features, preprocessing, models, grids, and cross-validation folds** are all the same as Q1 (Tables 1c and 2a on the Q1 page): gender plus three speed measures (*level only*), or those plus improvement trend, versatility, and All-America record (*full profile*).

| | Graduating classes | D1 swimmers | Share who qualified |
|---|---|---|---|
| Training | 2014–2020 | 5,255 | 0.151 |
| Test | 2021–2022 | 2,124 | 0.121 |

**Table 6.** Q2 D1 swimmers by split.

**Split.** The same year-based split as Q1: train on the 2014–2020 classes and test once on 2021–2022. The qualification rate is lower in the test classes (0.121 vs. 0.151). Recent graduates may not have finished their college careers, and the 2020 NCAA Championships were cancelled because of COVID.

**Baseline:** always predict "did not qualify". **Metric: F1 for the "qualified" class.** Only 15% of training swimmers qualified (12% in test), so the baseline gets 0.879 test accuracy while finding nobody. F1 for qualifiers balances two questions: of the swimmers we flag, how many qualified (precision), and of the qualifiers, how many did we find (recall). The baseline's F1 is 0, so any real signal shows up.

### What the data showed before modeling

| Group | D1 swimmers | Share who qualified |
|---|---|---|
| Female | 3,872 | 0.157 |
| Male | 3,507 | 0.127 |
| Any NISCA All-America listing | 2,951 | 0.231 |
| No NISCA listing | 4,428 | 0.084 |
| Class-percentile fifth 1 (fastest) | 1,477 | **0.481** |
| Fifth 2 | 1,475 | 0.153 |
| Fifth 3 | 1,478 | 0.043 |
| Fifth 4 | 1,473 | 0.020 |
| Fifth 5 (slowest) | 1,476 | 0.016 |

**Table 6a.** Qualification rate by group, all 7,379 D1 swimmers.

Qualification is **heavily concentrated at the very top** (Table 6a). Nearly half of the fastest fifth qualified, against 2% of the slowest fifth. So most of the signal lies in separating out the top fifth, and *within* the top fifth it's close to a coin flip. That's why we expected F1 to stay well below 1.

## Approaches tried

As in Q1, we compared **three model types** and **two feature sets**, then checked the chosen model with **a different target and a different split** (Table 11).

| Model | Features | Best setting | CV F1 | SD across folds |
|---|---|---|---|---|
| Baseline (always no) | none | – | 0.000 | 0.000 |
| **KNN** | **level only** | **K = 5** | **0.561** | **0.026** |
| Logistic regression | level only | class_weight = None | 0.542 | 0.040 |
| Linear SVM | level only | C = 0.01, balanced | 0.527 | 0.013 |
| KNN | full profile | K = 9 | 0.537 | 0.036 |
| Logistic regression | full profile | class_weight = None | 0.551 | 0.039 |
| Linear SVM | full profile | C = 1, balanced | 0.549 | 0.011 |

**Table 7.** Five-fold cross-validated F1 for the "qualified" class on the training classes, best setting per model.

**Chosen by cross-validation: KNN, level only, K = 5** (CV F1 0.561). It's within one fold SD of logistic regression on the full profile (0.551) and the full-profile SVM (0.549), so the top three are **effectively tied**.

What the grid showed, and how it differs from Q1:
- **Balancing hurt logistic regression here.** Unbalanced won its grid (0.542 vs. 0.522 balanced), the opposite of Q1. Balancing flags many more swimmers, which raises recall but costs more precision than F1 can absorb.
- **The SVM still needs balancing.** Unbalanced, it scored 0.28–0.48 because it predicted "no" too often. Balanced, it scored 0.527–0.549.
- **KNN prefers small K** (best at 5, falling to 0.509 at K = 101), again the opposite of Q1. Qualifiers are rare and clustered at the extreme top, so they're best found by looking at a few very close neighbors.

| Approach | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Logistic regression, full profile | 0.905 | 0.673 | 0.416 | 0.514 |
| Logistic regression, level only | 0.906 | 0.714 | 0.370 | 0.487 |
| KNN, full profile | 0.897 | 0.619 | 0.385 | 0.475 |
| Linear SVM, full profile | 0.761 | 0.322 | 0.879 | 0.471 |
| **KNN, level only (chosen by CV)** | 0.888 | 0.550 | 0.409 | **0.469** |
| Linear SVM, level only | 0.744 | 0.306 | 0.875 | 0.453 |
| Baseline (always no) | 0.879 | 0.000 | 0.000 | 0.000 |

**Table 8.** Test-set performance (2021–2022 classes) of every approach, for the "qualified" class. Each was fitted once on the training classes.

## Implementation

Preprocessing, grids, folds, and the handling of missing values are the same as Q1 (see the Q1 Implementation section). Differences:
- `GridSearchCV` chose settings by **F1 for the qualified class** instead of macro F1.
- **Class imbalance** is stronger here (15% positive vs. 21% negative in Q1). `class_weight="balanced"` was again a grid option, so cross-validation decided: it helped the SVM but not logistic regression (Table 7).
- **Leakage.** All features are from high school, and the model was chosen by cross-validation only. When logistic regression turned out best on the test set, **we didn't switch to it**. Picking a model by its test score would make that score an optimistic estimate.

## Results

```js
const q2Test = [
  {approach: "Logistic regression, full profile", precision: 0.673, recall: 0.416, F1: 0.514},
  {approach: "Logistic regression, level only", precision: 0.714, recall: 0.370, F1: 0.487},
  {approach: "KNN, full profile", precision: 0.619, recall: 0.385, F1: 0.475},
  {approach: "Linear SVM, full profile", precision: 0.322, recall: 0.879, F1: 0.471},
  {approach: "KNN, level only (CV choice)", precision: 0.550, recall: 0.409, F1: 0.469},
  {approach: "Linear SVM, level only", precision: 0.306, recall: 0.875, F1: 0.453},
  {approach: "Baseline (always no)", precision: 0, recall: 0, F1: 0}
];
const q2Long = q2Test.flatMap((d) =>
  ["precision", "recall", "F1"].map((metric) => ({approach: d.approach, metric, score: d[metric]}))
);
```

<div class="card">
  ${resize((width) => Plot.plot({
    width,
    marginLeft: 230,
    x: {domain: [0, 1], label: "Score for the qualified class on 2021–22 D1 swimmers →", grid: true},
    y: {label: null, domain: q2Test.map((d) => d.approach)},
    color: {legend: true, domain: ["precision", "recall", "F1"], range: ["#2f7fc1", "#e8a33d", "#3a9d5d"]},
    symbol: {domain: ["precision", "recall", "F1"], range: ["circle", "triangle", "diamond"]},
    marks: [
      Plot.ruleY(q2Test, {y: "approach", x1: (d) => Math.min(d.precision, d.recall), x2: (d) => Math.max(d.precision, d.recall), stroke: "#bbb"}),
      Plot.dot(q2Long, {y: "approach", x: "score", fill: "metric", stroke: "metric", symbol: "metric", r: 5, tip: true})
    ]
  }))}
</div>

**Figure 3.** Precision, recall, and F1 for NCAA qualification by approach. Logistic regression and KNN trade recall for precision; the balanced SVM does the opposite. F1 is 0.45–0.51 for every model, against 0 for the baseline.

**How to report Table 8 honestly.** The model chosen by cross-validation (KNN, K = 5) scored **F1 0.469** on the test classes. Logistic regression on the full profile scored best (0.514), but as explained under Implementation, we don't switch models based on the test set. What the test *does* confirm is that the three cross-validation front-runners perform similarly (0.47–0.51).

**KNN overfit somewhat.** Its F1 fell the most from cross-validation to test (0.561 → 0.469), and its training F1 was 0.67. Logistic regression on the full profile was more stable: 0.556 on training, 0.551 in CV, and 0.514 on test.

**The models make two different kinds of mistakes** (Figures 3 and 4):
- **Logistic regression is cautious.** It flags few swimmers (159) and two-thirds of them qualify.
- **The balanced SVM casts a wide net.** It finds 88% of qualifiers, but only a third of the swimmers it flags qualify.

Which is better depends on the use. A recruiter building a long list of prospects might want the SVM's recall, while a "likely NCAA qualifier" label needs logistic regression's precision.

```js
const q2Confusion = new Map([
  ["KNN, level only (K = 5, CV choice)", {tn: 1781, fp: 86, fn: 152, tp: 105}],
  ["Logistic regression, full profile", {tn: 1815, fp: 52, fn: 150, tp: 107}],
  ["Linear SVM, full profile", {tn: 1391, fp: 476, fn: 31, tp: 226}]
]);
const q2Model = view(Inputs.radio(q2Confusion.keys(), {label: "Model", value: "KNN, level only (K = 5, CV choice)"}));
```

```js
const cm = q2Confusion.get(q2Model);
const flagged = cm.tp + cm.fp;
```

<div class="card">
  ${resize((width) => confusionMatrix(cm, {neg: "no", pos: "qualified", width}))}
  <p style="margin-bottom: 0;">Flags <b>${flagged.toLocaleString()}</b> swimmers as future qualifiers; <b>${cm.tp}</b> of them qualified (precision ${(cm.tp / flagged).toFixed(3)}). Finds <b>${cm.tp}</b> of the <b>${cm.tp + cm.fn}</b> actual qualifiers (recall ${(cm.tp / (cm.tp + cm.fn)).toFixed(3)}).</p>
</div>

**Figure 4.** Confusion matrix on the 2021–2022 D1 swimmers. The default view is the model chosen by cross-validation (KNN, K = 5). Switch models to compare the cautious logistic regression with the wide-net SVM. Cells are shaded by the share of each actual class.

| Group (1 = lowest predicted) | Swimmers | Mean predicted probability | Actual qualification rate |
|---|---|---|---|
| 1 | 425 | 0.003 | 0.005 |
| 2 | 425 | 0.018 | 0.021 |
| 3 | 424 | 0.057 | 0.021 |
| 4 | 425 | 0.159 | 0.111 |
| 5 | 425 | 0.476 | 0.447 |

**Table 9.** Test swimmers split into five equal groups by predicted probability of qualifying (logistic regression, full profile, `predict_proba`): mean predicted probability vs. actual qualification rate.

**The model's ranking is very informative, even though yes/no F1 is only about 0.5** (Table 9). Its probabilities line up with reality: the top fifth averaged 0.48 predicted and 0.45 actual, and the bottom three-fifths almost never qualified. A swimmer in the top predicted fifth was about **90 times more likely** to qualify than one in the bottom fifth (44.7% vs. 0.5%).

```js
const thresholds = [
  {t: 0.1, precision: 0.286, recall: 0.911, F1: 0.435, flagged: 819},
  {t: 0.2, precision: 0.393, recall: 0.786, F1: 0.524, flagged: 514},
  {t: 0.3, precision: 0.490, recall: 0.673, F1: 0.567, flagged: 353},
  {t: 0.4, precision: 0.577, recall: 0.541, F1: 0.558, flagged: 241},
  {t: 0.5, precision: 0.673, recall: 0.416, F1: 0.514, flagged: 159},
  {t: 0.6, precision: 0.819, recall: 0.335, F1: 0.475, flagged: 105}
];
const thresholdLong = thresholds.flatMap((d) =>
  ["precision", "recall", "F1"].map((metric) => ({t: d.t, metric, score: d[metric]}))
);
const cutoff = view(Inputs.range([0.1, 0.6], {step: 0.1, value: 0.5, label: "Cutoff"}));
```

```js
const row = thresholds.find((d) => Math.abs(d.t - cutoff) < 1e-9);
```

<div class="card">
  ${resize((width) => Plot.plot({
    width,
    height: 280,
    x: {label: "Probability cutoff for predicting “qualified” →", domain: [0.05, 0.65], ticks: thresholds.map((d) => d.t)},
    y: {label: "↑ Score", domain: [0, 1], grid: true},
    color: {legend: true, domain: ["precision", "recall", "F1"], range: ["#2f7fc1", "#e8a33d", "#3a9d5d"]},
    marks: [
      Plot.ruleX([cutoff], {stroke: "#999", strokeDasharray: "4,3"}),
      Plot.line(thresholdLong, {x: "t", y: "score", stroke: "metric", strokeWidth: 2}),
      Plot.dot(thresholdLong, {x: "t", y: "score", fill: "metric", r: 3.5, tip: true})
    ]
  }))}
  <p style="margin-bottom: 0;">At a cutoff of <b>${cutoff.toFixed(1)}</b>, logistic regression flags <b>${row.flagged}</b> of 2,124 D1 swimmers: precision ${row.precision.toFixed(3)}, recall ${row.recall.toFixed(3)}, F1 ${row.F1.toFixed(3)}.</p>
</div>

**Figure 5.** How the probability cutoff trades precision for recall (logistic regression, full profile, test set). Move the slider to see how many swimmers would be flagged. This is for discussion only: it was computed on the test set, so we did **not** use it to choose anything.

All the models above predict "qualified" when the probability is at least 0.5. Figure 5 shows that this default isn't ideal for a rare class: a cutoff around 0.3–0.4 balances precision and recall better. We don't claim the higher F1 at 0.3 (0.567), because it was read off the test set. Choosing the cutoff properly, by cross-validation on the training classes, is future work.

| Feature | Coefficient (log-odds per 1 SD) | Odds multiplier |
|---|---|---|
| `best_pctile_class` | −1.186 | 0.305 |
| `gender_Male` | −0.812 | 0.444 |
| `max_hs_fina` | 0.659 | 1.934 |
| `mean_trend_pct_per_year` | 0.408 | 1.504 |
| `best_usa_rank` | −0.274 | 0.760 |
| `n_hs_events` | 0.267 | 1.306 |
| `nisca_records` | 0.072 | 1.075 |
| `nisca_best_place` | −0.017 | 0.983 |

**Table 10.** Logistic regression coefficients for qualification, full profile (standardized features, so each odds multiplier is per one standard deviation). The level-only model gives `best_pctile_class` −1.376 (×0.25), `max_hs_fina` 0.657 (×1.93), `gender_Male` −0.498 (×0.61), `best_usa_rank` −0.389 (×0.68).

Comparing Table 10 with Q1's Table 4 shows what's different about reaching the NCAA Championships:
- **Class percentile matters about 2.5 times more** (−1.19 vs. −0.47). Making the NCAA Championships is about being near the very top of your class, not just being good.
- **Improvement trend matters more** (×1.50 vs. ×1.21 per SD). Swimmers still improving quickly in high school are more likely to qualify.
- **All-America record barely matters** (×1.08 vs. ×1.52 in Q1). Among D1 swimmers it adds little beyond speed.
- **The gender gap is smaller** (×0.44 vs. ×0.28). Within D1, men and women qualify at closer rates.

The same caution as Q1 applies: the speed features are strongly correlated, so read them as a group, and none of these coefficients shows cause and effect.

| Check | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Main result (KNN, K = 5) | 0.888 | 0.550 | 0.409 | 0.469 |
| Target = any NCAA championship (D1/D2/D3), all swimmers | 0.845 | 0.477 | 0.254 | 0.331 |
| Random 80/20 split | 0.881 | 0.608 | 0.479 | 0.536 |

**Table 11.** The CV-chosen Q2 model under a different target and split.

| Group | D1 swimmers | Qualified rate | F1 | Macro F1 |
|---|---|---|---|---|
| Class of 2021 | 1,092 | .119 | 0.495 | 0.719 |
| Class of 2022 | 1,032 | .123 | 0.442 | 0.687 |
| Women | 1,139 | .135 | 0.496 | 0.717 |
| Men | 985 | .105 | 0.436 | 0.686 |

**Table 11a.** The CV-chosen model's test performance by class and gender.

What Tables 11 and 11a show:
- **A random split scores higher** (0.536 vs. 0.469). The older training classes had higher qualification rates, so the year-based split is the harder and more honest test.
- **Predicting any NCAA championship is harder** (0.331). D2 and D3 qualifiers come from slower high-school swimmers, so speed separates them less well.
- **No subgroup breaks down.** F1 is a little lower for men and for the class of 2022, but the gaps are small.

## Interpretation and limitations

**What the results show.** Among D1 swimmers, high-school performance predicts NCAA Championship qualification moderately well and far better than the baseline (F1 0). The model chosen by cross-validation reached F1 0.47 on the 2021–2022 classes, and logistic regression on the full profile reached 0.51. Most usefully, the models *rank* swimmers well: the fifth with the highest predicted probability qualified at 45%, against 0.5% for the lowest fifth (Table 9).

**What they don't show.** Exact yes/no prediction stays hard because qualification depends on small differences among the very fastest high-school swimmers (Table 6a). An F1 near 0.5 doesn't mean high-school performance "barely matters"; it means that among the top fifth, what happens in college decides a lot. Our models can't tell which.

**Our starting assumptions:**

| Assumption from the proposal | Status |
|---|---|
| Faster high-school swimmers are more likely to qualify for the NCAA Championships | **Supported**, and the effect is concentrated at the very top (Tables 6a and 10). |
| Improvement trajectory adds predictive information | **Partly supported.** Trend has a larger coefficient than in Q1 (×1.50), and the full profile scored best on test for logistic regression. But the CV-chosen model used speed only, and the CV scores were tied. |
| All-America status adds predictive information | **Not supported beyond speed** among D1 swimmers (×1.08). |
**What could make these results wrong:**
- **Elite sample and labels.** The results only cover D1 swimmers who were top-100 in high school. A qualifier whose college profile failed to link, or a recent graduate with seasons still to come, would be labeled "did not qualify".
- **COVID.** The cancelled 2020 Championships removed a chance to qualify for some swimmers in the training classes.
- **Default cutoff.** Every model uses the 0.5 cutoff, which Figure 5 suggests is too strict for a rare class.
- **KNN overfitting.** The CV-chosen KNN dropped the most from CV to test, so its cross-validated score was optimistic.

**What we'd try next:**
- Choose the cutoff by cross-validation.
- Compare models by a ranking measure, since ranking is where these models are strongest.
- Add college-freshman times to see how much a single college season changes the prediction.
