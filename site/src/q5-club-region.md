---
title: Q5 · Club & Region
---

```js
import * as Plot from "npm:@observablehq/plot";
import {confusionMatrix} from "./components/charts.js";
```

# Q5 · Club & Region

> Do a swimmer's high-school club and region help predict D1 participation beyond their individual swimming performance?
>
> _Classification · target `competed_ncaa_d1` · metric: balanced accuracy_

## Question

Swimmers train in different clubs and regions, which may be associated with different training and competition opportunities. We investigated whether a swimmer's recorded region and club helped predict D1 participation after accounting for high-school performance.

**What changed since the Project Execution Plan.** The main question stayed the same, but we changed how we represented clubs. The plan proposed club-level characteristics, such as the number of top-100 swimmers associated with a club in a season. In the final analysis, we used the swimmer's latest observed club as a categorical feature and compared individual club categories with a version that grouped rare clubs. This allowed us to compare the recorded club information available for each swimmer and test how grouping rare clubs affected prediction. We also used a high-school points score and average improvement trend as performance features.

## Design

**Data and population.** We used the swimmer-level dataset, where each row represents one swimmer. We also summarized event-level records to create high-school performance features. We included swimmers who graduated high school in 2022 or earlier, had a time-verified profile match, were not flagged for a suspected merged profile or identity, and had a recorded high-school age-group rank.

| Sample | Swimmers |
|---|---|
| Eligible swimmers before checking rank and affiliations | 10,099 |
| With rank, region, and club | 6,641 |
| With rank but missing region or club | 1,979 |
| **Final sample** | **8,620** |
| Excluded because rank was missing | 1,479 |

**Table 1.** Q5 sample after graduation-year and match-quality filters. Swimmers with missing affiliations were retained; those without a recorded rank were excluded.

**Target.** `competed_ncaa_d1` indicates whether a swimmer was recorded as having competed in NCAA Division I. We coded D1 participation as 1 and non-D1 participation as 0.

**Features.** We compared a performance-only model with models that added region and club.

| Feature | What it represents | Model |
|---|---|---|
| `usa_best_rank_in_age` | Best observed USA Swimming rank within an age group | All predictive models |
| `max_hs_fina` | Highest recorded high-school points score across the swimmer's events | All predictive models |
| `mean_hs_trend` | Average recorded high-school improvement trend across events | All predictive models except the performance-without-trend model |
| `gender` | Swimmer's recorded gender | All predictive models |
| `primary_event` | Swimmer's recorded primary event | All predictive models |
| `latest_lsc` | Latest observed high-school LSC, representing region | Region and club models |
| `latest_club` | Latest observed high-school club | Club models |

**Table 2.** Features used to compare individual performance with region and club information.

**Train/test split.** We split swimmers by high-school graduation year. The training set contained 5,637 swimmers who graduated in 2020 or earlier, and the test set contained 2,983 swimmers who graduated in 2021–2022. No swimmer appeared in both sets.

This split evaluates the models on later graduating classes than those used for training. The share recorded as D1 was 78.2% in training and 70.3% in testing.

**Baseline and metric.** The baseline always predicted D1, the most common training outcome. We used balanced accuracy as the main metric because the D1 and non-D1 groups were different sizes. Balanced accuracy averages recall across the two groups, so it reflects how well the model identifies both. We also reported overall accuracy and recall for each group.

We compared a performance-only model, a performance-plus-region model, and models that added club using either individual club categories or grouped rare clubs. The performance-only model provides the comparison needed to assess whether affiliation information adds predictive value.

## Approaches tried

We compared two model types, K-nearest neighbors (KNN) and logistic regression, and four feature sets: performance only, performance plus region, and performance plus region and club, with clubs either kept as individual categories or grouped when rare. We also tested logistic regression without the high-school trend feature.

Before the final sample, we first tried KNN on an initial sample and tested several values of K. Its best mean cross-validation balanced accuracy was 0.549, so we moved on to logistic regression with class weighting.

| Model | Features | Setting | CV balanced accuracy |
|---|---|---|---|
| Baseline | None | Most frequent class | 0.500 |
| KNN | Performance only | K = 5 | 0.637 |
| KNN | Performance + region | K = 5 | 0.624 |
| KNN | Performance + region + individual clubs | K = 5 | 0.620 |
| KNN | Performance + region + grouped clubs | K = 5 | 0.622 |
| Logistic regression | Performance without trend | Balanced | 0.734 |
| **Logistic regression** | **Performance only** | **Balanced** | **0.738** |
| Logistic regression | Performance + region | Balanced | 0.729 |
| Logistic regression | Performance + region + individual clubs | Balanced | 0.723 |
| Logistic regression | Performance + region + individual clubs | Balanced, C = 0.1 | 0.736 |
| Logistic regression | Performance + region + grouped clubs | Balanced | 0.721 |

**Table 3.** Mean five-fold cross-validation balanced accuracy on the earlier graduating classes. The CV folds are stratified random folds within the training years, not forward-in-time folds. Logistic regression used the default C = 1 unless a row states otherwise. The same training folds were used to select K and C and to report their CV scores, so the selected scores may be slightly optimistic.

The performance-only logistic regression model had the highest mean cross-validation balanced accuracy at 0.738. Adding region or club did not improve the mean score. The grouped-club model scored 0.721, compared with 0.723 for individual clubs; this difference was small.

KNN had lower balanced accuracy than weighted logistic regression for each corresponding feature set. The models also used different class handling: logistic regression used class weights, while KNN did not.

| Approach | Accuracy | Balanced accuracy | Not-D1 recall | D1 recall |
|---|---|---|---|---|
| Baseline | 0.703 | 0.500 | 0.000 | 1.000 |
| KNN: performance only | 0.754 | 0.658 | 0.423 | 0.894 |
| KNN: performance + region | 0.751 | 0.651 | 0.404 | 0.898 |
| KNN: performance + region + individual clubs | 0.750 | 0.643 | 0.380 | 0.906 |
| KNN: performance + region + grouped clubs | 0.747 | 0.635 | 0.357 | 0.912 |
| Logistic regression: performance without trend | 0.693 | 0.733 | 0.831 | 0.635 |
| Logistic regression: performance only | 0.704 | 0.742 | 0.837 | 0.648 |
| Logistic regression: performance + region | 0.702 | 0.738 | 0.826 | 0.649 |
| Logistic regression: performance + region + individual clubs | 0.712 | 0.736 | 0.796 | 0.677 |
| Logistic regression: performance + region + individual clubs, C = 0.1 | 0.709 | 0.747 | 0.839 | 0.655 |
| Logistic regression: performance + region + grouped clubs | 0.709 | 0.738 | 0.812 | 0.665 |

**Table 4.** Performance on the same 2,983 test swimmers from the 2021–2022 graduating classes. Balanced accuracy averages the recall for D1 and non-D1 swimmers.

The performance-only KNN model had the highest overall accuracy at 0.754, but it identified only 42.3% of non-D1 swimmers. Its balanced accuracy was 0.658, compared with 0.742 for performance-only logistic regression. This illustrates why we considered recall for both outcome groups rather than accuracy alone.

In earlier experiments, we also examined different samples and checked the effect of extreme high-school trends. These preliminary checks used different data from Tables 3 and 4.

### Regularization comparison

The individual-club model includes many one-hot encoded club categories. We tested whether stronger regularization changed its performance by comparing four values of C. Smaller values of C apply stronger regularization.

| C | Mean CV balanced accuracy | SD across folds |
|---|---|---|
| 0.01 | 0.734 | 0.016 |
| **0.1** | **0.736** | **0.020** |
| 1.0 | 0.723 | 0.018 |
| 10.0 | 0.697 | 0.022 |

**Table 5.** Five-fold cross-validation results for the performance + region + individual-club logistic regression model. C = 0.1 had the highest mean score among the values tested. The same training folds were used to select C and to report these CV scores, so the selected score may be slightly optimistic.

The model using C = 0.1 achieved a test balanced accuracy of 0.747, compared with 0.736 for the default club model (C = 1) and 0.742 for the performance-only model. Its CV score was slightly below the performance-only model's 0.738, so the results do not show a consistent improvement from adding club.

To separate the feature comparison from the choice of regularization strength, we also evaluated the performance-only, region, and individual-club models using the same C = 0.1. Their mean cross-validation balanced accuracies were 0.736, 0.735, and 0.736, respectively. On the test set, they scored 0.745, 0.744, and 0.747. The scores were close, with no consistent improvement from adding region or club.

| Feature set | Mean CV | Test |
|---|---|---|
| Performance only | 0.736 | 0.745 |
| Performance + region | 0.735 | 0.744 |
| Performance + region + clubs | 0.736 | 0.747 |

**Table 6.** Comparison of feature sets using C=0.1. This value was selected using cross-validation for the individual-club model and was not tuned separately for the other two feature sets.

## Implementation

**Preprocessing.** We filled missing numerical values with the training median and standardized them. We filled missing categorical values with "Unknown" and used one-hot encoding for gender, primary event, region, and club. These steps were included in the model pipelines, so they were learned from the training portion of each cross-validation fold.

**Rare clubs.** In the grouped-club models, the encoder combined clubs with fewer than five training examples into an infrequent category. During cross-validation, it learned which clubs were rare separately within each training fold.

**Class imbalance.** D1 swimmers were more common than non-D1 swimmers. We used `class_weight="balanced"` for logistic regression to give greater weight to the smaller group. KNN did not use class weights.

**Hyperparameter search.** For each KNN feature set, we compared K = 3, 5, 11, 25, and 50 using five-fold stratified cross-validation on the training set. We selected the value with the highest mean balanced accuracy. Most logistic regression models used the default C = 1. We also tested other values for the individual-club model, comparing C = 0.01, 0.1, 1, and 10 using the same training folds. We selected C = 0.1, the highest-scoring value in this comparison, and evaluated it on the later graduating classes. Logistic regression used scikit-learn's default L2 penalty. Smaller C values apply stronger regularization and discourage large coefficients.

**Missing values.** We retained swimmers who had a recorded rank but were missing region or club, using "Unknown" for missing affiliations. Swimmers without a recorded rank were excluded. "Unknown" is different from "Unattached," which is a recorded affiliation status.

**Evaluation and leakage.** We checked that no swimmer appeared in both the training and test sets. Preprocessing was learned within each cross-validation training fold, and college team and college performance were not used as model inputs. Cross-validation used stratified random folds within the earlier graduating classes; the final comparison used the later classes as the test group. The models and feature choices were explored before the year-based evaluation, so the test results are treated as exploratory.

## Results

The performance-only logistic regression model achieved a test balanced accuracy of 0.742, compared with 0.500 for the majority-class baseline. It also had the highest mean cross-validation balanced accuracy among the approaches shown in Table 3, at 0.738. The baseline predicted D1 for every swimmer, so it identified all D1 swimmers but none of the non-D1 swimmers.

```js
// Balanced accuracy for each approach: mean five-fold CV on the training set (Table 3)
// and the 2,983 test swimmers from the 2021–2022 graduating classes (Table 4). Rows keep this order in the chart.
const q5Scores = [
  {model: "Performance only", label: "Performance only", cv: 0.738, test: 0.742},
  {model: "Performance + region", label: "Perf. + region", cv: 0.729, test: 0.738},
  {model: "Performance + region + individual clubs", label: "Perf. + region + clubs", cv: 0.723, test: 0.736},
  {model: "Performance + region + individual clubs, C = 0.1", label: "Perf. + region + clubs, C = 0.1", cv: 0.736, test: 0.747},
  {model: "Performance + region + grouped clubs", label: "Perf. + region + grouped clubs", cv: 0.721, test: 0.738},
  {model: "Baseline (always D1)", label: "Baseline (always D1)", cv: 0.5, test: 0.5, baseline: true}
];
const q5Eval = view(Inputs.radio(["Training CV", "Test"], {label: "Evaluation", value: "Test"}));
```

```js
const q5EvalName = q5Eval === "Test" ? "Test set" : "Five-fold training cross-validation";
const q5Axis = q5Eval === "Test" ? "Test balanced accuracy →" : "Training cross-validation balanced accuracy →";
const q5Bars = q5Scores.map((d) => ({...d, value: q5Eval === "Test" ? d.test : d.cv}));
```

<div class="card">
  ${resize((width) => Plot.plot({
    width: Math.min(width, 640),
    marginLeft: 195,
    marginRight: 50,
    x: {domain: [0, 1], label: q5Axis, grid: true},
    y: {label: null, domain: q5Scores.map((d) => d.label)},
    marks: [
      Plot.barX(q5Bars, {
        y: "label",
        x: "value",
        fill: (d) => (d.baseline ? "#9aa0a6" : "#2f7fc1"),
        title: (d) => `${d.model}\n${q5EvalName}\nBalanced accuracy: ${d.value.toFixed(3)}`,
        tip: true
      }),
      Plot.text(q5Bars, {
        y: "label",
        x: "value",
        text: (d) => d.value.toFixed(3),
        dx: 4,
        textAnchor: "start",
        fill: "currentColor"
      }),
      Plot.ruleX([0])
    ]
  }))}
</div>

**Figure 1.** Balanced accuracy for the baseline and weighted logistic regression models. Switch between five-fold training cross-validation and the test set.

Adding region resulted in a test balanced accuracy of 0.738. Adding individual clubs resulted in 0.736, while grouped clubs resulted in 0.738. With the default regularization (C = 1), neither region nor club improved balanced accuracy over performance alone, although the differences were small.

Stronger regularization was associated with higher scores for the individual-club model in this comparison: its balanced accuracy increased from 0.723 to 0.736 in training CV and from 0.736 to 0.747 on the test set. We selected C = 0.1 using training cross-validation. The test score was slightly above the performance-only model's 0.742, while its CV score was slightly below, so the added club information did not produce a consistent improvement.

### What the models got right and wrong

```js
// Test-set counts (2,983 test swimmers from the 2021–2022 graduating classes), weighted logistic regression.
// Rows are actual outcomes (not D1, D1); columns are predicted outcomes (not D1, D1).
const q5Confusion = new Map([
  ["Performance only", {tn: 742, fp: 145, fn: 738, tp: 1358}],
  ["Performance + region", {tn: 733, fp: 154, fn: 736, tp: 1360}],
  ["Performance + region + individual clubs", {tn: 706, fp: 181, fn: 677, tp: 1419}],
  ["Performance + region + individual clubs, C = 0.1", {tn: 744, fp: 143, fn: 724, tp: 1372}],
  ["Performance + region + grouped clubs", {tn: 720, fp: 167, fn: 702, tp: 1394}]
]);
const q5Model = view(Inputs.radio(q5Confusion.keys(), {label: "Model", value: "Performance only"}));
```

```js
const q5cm = q5Confusion.get(q5Model);
const q5ref = q5Confusion.get("Performance only");
const q5Change = (d, group) => `${Math.abs(d)} ${d >= 0 ? "more" : "fewer"} ${group}`;
function q5Explain(cm) {
  const notD1 = cm.tn + cm.fp;
  const d1 = cm.fn + cm.tp;
  return html`Correctly identifies <b>${cm.tn}</b> of the <b>${notD1.toLocaleString()}</b> actual not-D1 swimmers (recall ${(cm.tn / notD1).toFixed(3)}) and <b>${cm.tp.toLocaleString()}</b> of the <b>${d1.toLocaleString()}</b> actual D1 swimmers (recall ${(cm.tp / d1).toFixed(3)}). ${q5Model === "Performance only"
    ? "This is the reference model that the other models are compared against."
    : html`Compared with performance only, it identifies ${q5Change(cm.tn - q5ref.tn, "not-D1")} swimmers and ${q5Change(cm.tp - q5ref.tp, "D1")} swimmers.`}`;
}
```

<div class="card">
  ${q5cm ? resize((width) => confusionMatrix(q5cm, {neg: "not D1", pos: "D1", width})) : ""}
  <p style="margin-bottom: 0;">${q5cm ? q5Explain(q5cm) : "The confusion matrix for this model has not been added yet."}</p>
</div>

**Figure 2.** Test-set confusion matrices for the weighted logistic regression models. Select a model to compare its predictions. Percentages are calculated within each actual outcome group.

The performance-only model correctly identified 742 of 887 non-D1 swimmers and 1,358 of 2,096 D1 swimmers. With region and individual clubs added, the model identified 706 non-D1 swimmers and 1,419 D1 swimmers. Adding region and individual clubs therefore changed the balance of errors: the model identified more D1 swimmers but fewer non-D1 swimmers.

## Interpretation and limitations

High-school performance features predicted recorded D1 participation better than the majority-class baseline. Adding region did not improve balanced accuracy over performance alone in this comparison. The club model's results depended on regularization strength: the C = 0.1 model scored slightly higher than performance alone on the test set, but slightly lower in training cross-validation. The differences were small, so we cannot conclude that club consistently adds predictive information.

| Starting assumption | What we found |
|---|---|
| Individual performance helps predict D1 participation | Supported in this sample: the performance-only model scored above the majority-class baseline. |
| Region adds predictive information beyond performance | No clear improvement: balanced accuracy changed from 0.736 to 0.735 in CV and from 0.745 to 0.744 on the test set when region was added to performance. |
| Club adds predictive information beyond performance and region | Inconclusive: adding individual clubs to the performance + region model changed balanced accuracy from 0.735 to 0.736 in CV and from 0.744 to 0.747 on the test set. The differences were small. |
| Region or club causes differences in D1 participation | Untestable with this analysis: the models measure prediction, not cause and effect. |

**Table 7.** Starting assumptions and what the Q5 results show.

Regularization affected the individual-club model's performance, but comparing all three feature sets at C = 0.1 showed little difference between them. These results do not establish that club or region is unrelated to D1 participation; they show that adding the recorded affiliations did not produce a clear, consistent improvement in this analysis.

The training and test classes had different D1 proportions, and 315 of 2,442 test swimmers with a recorded club had a club not seen in training. Missing affiliations, incomplete college records, and possible profile-matching errors may also affect the results.

With more time, we would evaluate the models on graduating classes after 2022, once more college outcomes are available. We would also investigate whether the relationship between performance and D1 participation differs across regions or clubs, and explore club characteristics such as the number of ranked swimmers in a club, as originally proposed.