---
title: Q1 · NCAA Division I Participation
---

```js
import {scoreBars, confusionMatrix} from "./components/charts.js";
```

# Q1 · NCAA Division I Participation

> Can we predict whether a top high-school swimmer will go on to compete in NCAA Division I, based on their high-school best times, national ranking, improvement rate, and NISCA All-America record?
>
> _Classification · target `competed_d1` · metric: macro F1_

## Question

Division I is the most competitive level of college swimming. Families, club coaches, and recruiters all try to guess early which high-school swimmers will get there. If a swimmer's high-school record predicts D1 participation, that guess can be made from data instead of reputation. If it doesn't, the factors that decide it lie outside the pool: academics, money, school choice, and recruiting.

**What changed since the Project Execution Plan.** The proposal asked this question only about NISCA All-Americans. We widened it to every swimmer in our data, all of whom were ranked in USA Swimming's national top 100 for their age. The wider group is about three times larger (9,629 swimmers instead of 3,256 with an All-America listing). It also lets All-America status become a *feature* rather than a filter. We still answer the original version as a robustness check (Table 5).

## Design

### Data and population

Each row is one swimmer. We built the table from the event-level file `event_data_combined.csv` (57,566 swimmer × event rows) by taking each swimmer's best values across their events. Table 1a shows how we got from every linked swimmer to the 9,629 used here.

| Step | Swimmers |
|---|---|
| In the USA Swimming top-times lists and searched on SwimCloud | 15,130 |
| …SwimCloud profile confirmed by matching swim times (`time_verified`) | 13,792 |
| …not a suspected merged profile (118 removed) and with a high-school best time | 13,254 |
| …graduated high school in 2022 or earlier, so they've had time to swim in college | 9,748 |
| …with a high-school improvement trend (needs 2+ graded swims; 119 dropped) | **9,629** |

**Table 1a.** Filters from linked swimmers to the Q1 population. Of the 1,338 swimmers dropped at the second step, 331 matched SwimCloud only on name and attributes, 417 were ambiguous, and 590 weren't found.

**These are not typical high-school swimmers.** Every one of them was already in USA Swimming's national top 100 for their age, which is why 79% of the training group swam D1. Our results describe *elite* high-school swimmers only.

**Target.** `competed_d1` = 1 if SwimCloud lists the swimmer on an NCAA Division I roster for at least one season, otherwise 0.

### Features

All features come from high-school information only, so nothing about a swimmer's college career leaks into the inputs.

| Feature | Meaning | Feature set |
|---|---|---|
| `gender` | Female or Male | both |
| `max_hs_fina` | Best FINA points across the swimmer's high-school events. FINA points score a time against the world record for that event, so 700 in the 100 free and 700 in the 400 IM are equally strong. Higher = faster. | level only, full |
| `best_pctile_class` | Best percentile within their graduating class and event (0 = fastest) | level only, full |
| `best_usa_rank` | Best USA Swimming national age-group rank (1 = best, up to 500) | level only, full |
| `mean_trend_pct_per_year` | Average % improvement per year across high school | full only |
| `n_hs_events` | Number of events with a high-school best time (versatility) | full only |
| `nisca_records` | Number of NISCA All-America listings (0 if none) | full only |
| `nisca_best_place` | Best All-America place (101 if never listed) | full only |

**Table 1c.** Features. *Level only* = gender plus three "how fast" measures. *Full profile* adds improvement trend, versatility, and All-America record.

| Feature | Mean | SD | Min | Median | Max |
|---|---|---|---|---|---|
| `max_hs_fina` | 742.3 | 56.3 | 535 | 738 | 1024 |
| `best_pctile_class` | 0.368 | 0.246 | 0.003 | 0.341 | 1.000 |
| `best_usa_rank` | 208.5 | 136.6 | 1 | 196 | 500 |
| `mean_trend_pct_per_year` | 1.69 | 1.51 | −7.76 | 1.55 | 13.14 |
| `n_hs_events` | 3.62 | 1.50 | 1 | 3 | 13 |
| `nisca_records` | 1.07 | 2.01 | 0 | 0 | 17 |
| `nisca_best_place` | 80.7 | 32.3 | 1 | 101 | 101 |

**Table 1d.** Feature summary for the Q1 training set (n = 6,632).

The three speed features overlap heavily: `max_hs_fina` and `best_pctile_class` have a correlation of r = −0.82, and `max_hs_fina` and `best_usa_rank` have r = −0.60. The two NISCA features have r = −0.85. The improvement trend is nearly independent of everything else (|r| ≤ 0.28), so it is the one genuinely new piece of information in the full profile.

### What the data showed before modeling

| Group | Swimmers | Share who swam D1 |
|---|---|---|
| Female | 4,559 | 0.849 |
| Male | 5,070 | 0.692 |
| Any NISCA All-America listing | 3,256 | 0.906 |
| No NISCA listing | 6,373 | 0.695 |
| Class-percentile fifth 1 (fastest) | 1,927 | 0.972 |
| Fifth 2 | 1,925 | 0.892 |
| Fifth 3 | 1,926 | 0.795 |
| Fifth 4 | 1,925 | 0.676 |
| Fifth 5 (slowest) | 1,926 | 0.496 |

**Table 1e.** D1 rate by group, all 9,629 Q1 swimmers.

The D1 rate falls steadily from 97% for the fastest fifth to 50% for the slowest fifth, so speed clearly matters. It also rises with versatility, from 61% for swimmers with two events to 96% for those with seven or more. Women in this group swim D1 more often than men (85% vs. 69%). One possible reason is that there are more D1 women's teams and scholarships, but our data can't test that.

### Train/test split

| | Graduating classes | Swimmers | Share who swam D1 |
|---|---|---|---|
| Training | 2014–2020 | 6,632 | 0.792 |
| Test | 2021–2022 | 2,997 | 0.709 |

**Table 1.** Q1 swimmers by split.

We split by graduating class rather than at random because that mimics real use: you'd train on past classes and predict a new one. A random split would put swimmers from the same year, and the same conditions, on both sides. We still ran a random split as a robustness check (Table 5). **The test set was used once**, after the model was chosen by cross-validation. No model was picked by its test score.

| Class | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|---|---|---|---|
| Swimmers | 7 | 594 | 948 | 1,087 | 1,257 | 1,346 | 1,393 | 1,530 | 1,467 |
| Share who swam D1 | .857 | .914 | .849 | .822 | .776 | .744 | .739 | .714 | .703 |

**Table 1b.** D1 rate by graduating class.

The D1 rate falls with every class (Table 1b), so the test classes have a lower D1 rate than the training classes (0.709 vs. 0.792). Two likely reasons:
- Our scrape covers seasons 2016–2022, so older classes appear only in their last high-school years, when only the very fastest are still ranked. That makes earlier classes more selective.
- The most recent graduates may be missing a season or two of college results.

Either way, the model has to cope with a real shift between training and test. That makes the test harder, and we report the shift rather than hiding it.

### Baseline and metric

**Baseline:** always predict "D1" (`DummyClassifier(strategy="most_frequent")`). Any useful model has to beat it.

**Metric: macro F1.** 79% of training swimmers swam D1, so accuracy rewards simply guessing "D1": the baseline already gets 0.709 test accuracy. Macro F1 is the plain average of the F1 score for "D1" and the F1 score for "not D1". A model scores well only if it also finds the swimmers who *won't* swim D1, which is the more useful prediction for a family or a recruiter.

## Approaches tried

We answered the question in three ways: **three model types** (KNN, logistic regression, linear SVM), **two feature sets** (level only vs. full profile), and **alternative targets, splits, and populations** (Table 5). All of these methods were covered in class.

| Model | Features | Best setting | CV macro F1 | SD across folds |
|---|---|---|---|---|
| Baseline (always D1) | none | – | 0.442 | 0.000 |
| KNN | level only | K = 15 | 0.651 | 0.010 |
| **Logistic regression** | **level only** | **class_weight = balanced** | **0.671** | **0.009** |
| Linear SVM | level only | C = 1, balanced | 0.668 | 0.012 |
| KNN | full profile | K = 9 | 0.662 | 0.014 |
| Logistic regression | full profile | balanced | 0.669 | 0.013 |
| Linear SVM | full profile | C = 0.1, balanced | 0.666 | 0.013 |

**Table 2.** Five-fold cross-validated macro F1 on the training classes, best setting per model.

**Chosen model: logistic regression, level only, balanced.** It had the highest cross-validated score. The top logistic and SVM models are within one fold standard deviation of each other (0.666–0.671), so they are effectively tied, and we broke the tie toward the simpler model with fewer features.

What the full grid showed:
- **Balancing matters a lot.** The linear SVM *without* balancing scored 0.442, exactly the baseline, at every C: it predicted "D1" for everyone. With balancing it jumped to about 0.667. Logistic regression went from 0.657 unbalanced to 0.671 balanced.
- **K hardly matters in the middle of the range.** KNN scored 0.649–0.651 for every K from 9 to 51 and dropped only at K ≥ 75.
- **The full profile doesn't help.** Adding trend, versatility, and All-America record gave 0.669 vs. 0.671 for logistic regression.

| Approach | Accuracy | Precision (D1) | Recall (D1) | F1 (D1) | Macro F1 |
|---|---|---|---|---|---|
| **Logistic regression, level only (chosen)** | 0.742 | 0.888 | 0.727 | 0.800 | **0.718** |
| Linear SVM, level only | 0.741 | 0.887 | 0.728 | 0.800 | 0.717 |
| Logistic regression, full profile | 0.731 | 0.898 | 0.700 | 0.787 | 0.712 |
| Linear SVM, full profile | 0.728 | 0.900 | 0.693 | 0.783 | 0.709 |
| KNN, full profile | 0.770 | 0.792 | 0.918 | 0.850 | 0.681 |
| KNN, level only | 0.771 | 0.781 | 0.941 | 0.853 | 0.665 |
| Baseline (always D1) | 0.709 | 0.709 | 1.000 | 0.830 | 0.415 |

**Table 3.** Test-set performance (2021–2022 classes) of every approach. Each was fitted once on the training classes and scored once on the test classes.

## Implementation

- **Pipeline.** `OneHotEncoder(drop="if_binary")` turns gender into one 0/1 column (`gender_Male`, so Female is the reference). `StandardScaler()` rescales each numeric feature to mean 0 and SD 1. Both sit inside a scikit-learn pipeline (`make_column_transformer`, `make_pipeline`), so the scaling is learned from the training folds only and cross-validation never sees validation-fold statistics. Scaling is required for KNN and SVM, which work with distances, and it makes logistic coefficients comparable ("per 1 SD").
- **Hyperparameter search.** `GridSearchCV` with `StratifiedKFold(n_splits=5, shuffle=True, random_state=0)`, using the same five folds for every model. "Stratified" keeps the D1 share equal in every fold. We report the standard deviation across folds (Table 2) to show how much of a difference between models is just noise.

| Model | Settings tried | Defaults we kept, and why |
|---|---|---|
| KNN | K ∈ {3, 5, 9, 15, 25, 51, 75, 101} | Equal weight for every neighbor and Euclidean distance, which is why features are standardized. The grid is wide so the best K isn't at its edge. |
| Logistic regression | `class_weight` ∈ {None, balanced} | Default regularization strength C = 1.0. `max_iter=1000` only lets the solver finish; it doesn't change the model. |
| Linear SVM | C ∈ {0.01, 0.1, 1} × `class_weight` ∈ {None, balanced} | A linear kernel keeps it comparable to logistic regression. Smaller C tolerates more mistakes and gives a simpler boundary. |

**Table 2a.** Hyperparameter grids and the defaults we kept.

- **Class imbalance.** `class_weight="balanced"` weights each class by the inverse of its size, so a mistake on the rarer "not D1" class costs more. We offered it as a grid option, so cross-validation decided whether it helped, not us. It won for every linear model.
- **Missing values.** A blank NISCA field means the swimmer was never on an All-America list, so we filled it with 0 records and place 101 (one worse than last place). We dropped the 119 swimmers (1.2%) without an improvement trend rather than imputing, because that's too few to matter. No other features had missing values.
- **Leakage.** Every feature is from high school. The split is by graduating class, the model was chosen by cross-validation on training data only, and the test set was scored once.

## Results

```js
const q1Test = [
  {approach: "Logistic regression, level only", value: 0.718},
  {approach: "Linear SVM, level only", value: 0.717},
  {approach: "Logistic regression, full profile", value: 0.712},
  {approach: "Linear SVM, full profile", value: 0.709},
  {approach: "KNN, full profile", value: 0.681},
  {approach: "KNN, level only", value: 0.665},
  {approach: "Baseline (always D1)", value: 0.415, baseline: true}
];
```

<div class="card">
  ${resize((width) => scoreBars(q1Test, {width, label: "Macro F1 on the 2021–22 classes →"}))}
</div>

**Figure 1.** Test macro F1 by approach; the grey bar is the always-D1 baseline. All models beat the baseline by 0.25–0.30. The linear models (logistic regression, SVM) beat KNN, and adding the full profile doesn't help.

The chosen model reached a **test macro F1 of 0.718, against 0.415 for the baseline** (Table 3, Figure 1). The test score is higher than the cross-validated score (0.671). That isn't a sign of a lucky split or overfitting: the training macro F1 was 0.670. The test classes simply have more non-D1 swimmers (Table 1), which makes that class easier to score well on.

**KNN has the highest accuracy (0.770) but the lowest macro F1.** It predicts "D1" almost every time (recall 0.94) and misses most non-D1 swimmers. It's a clear example of why accuracy is the wrong metric here.

<div class="card">
  ${resize((width) => confusionMatrix({tn: 678, fp: 195, fn: 579, tp: 1545}, {neg: "not D1", pos: "D1", width}))}
</div>

**Figure 2.** Confusion matrix of the chosen model (logistic regression, level only) on the 2021–2022 classes. Cells are shaded by the share of each actual class.

| | Precision | Recall | F1 |
|---|---|---|---|
| Not D1 | 0.539 | 0.777 | 0.637 |
| D1 | 0.888 | 0.727 | 0.800 |

**Table 3a.** Per-class scores of the chosen model on the test set.

Figure 2 and Table 3a show what the model gets right and wrong:
- It catches **78% of swimmers who didn't swim D1** (678 of 873).
- When it says "D1", it's **right 89% of the time**.
- Its main error is calling 579 actual D1 swimmers "not D1", about 27% of them. That's the price of balancing. Some swimmers with modest high-school times still swim D1, for example at less competitive programs, as walk-ons, or after improving late.

| Feature | Coefficient (log-odds per 1 SD) | Odds multiplier |
|---|---|---|
| `gender_Male` | −1.269 | 0.281 |
| `best_pctile_class` | −0.467 | 0.627 |
| `max_hs_fina` | 0.438 | 1.550 |
| `nisca_records` | 0.417 | 1.518 |
| `n_hs_events` | 0.338 | 1.402 |
| `best_usa_rank` | −0.315 | 0.730 |
| `mean_trend_pct_per_year` | 0.186 | 1.205 |
| `nisca_best_place` | 0.033 | 1.033 |

**Table 4.** Logistic regression coefficients, full profile. Features are standardized, so each odds multiplier is the change in the odds of swimming D1 for one standard deviation more of that feature (for gender: men compared with women). The chosen level-only model's coefficients point the same way: `gender_Male` −1.172 (×0.31), `best_pctile_class` −0.651 (×0.52), `best_usa_rank` −0.403 (×0.67), `max_hs_fina` 0.395 (×1.49).

How to read Table 4:
- **Gender.** At equal speed, men have about 0.28–0.31 times the odds of swimming D1 that women do.
- **Speed.** Every speed feature points the expected way: faster means higher odds. One SD *slower* in class percentile multiplies the odds by about 0.52–0.63.
- **Other features.** More All-America listings (×1.52 per SD) and more events (×1.40 per SD) also raise the odds. Improvement trend has a small positive effect (×1.21).

These signs show what the model leaned on. They do **not** show that any feature *causes* D1 participation. Because the speed features are so correlated (r up to −0.82), the model can shift weight between them, so read them as a group rather than one sign at a time. NISCA place has a near-zero coefficient because `nisca_records` (r = −0.85 with it) already carries the same information, not because All-America place is irrelevant.

| Check | Accuracy | Precision | Recall | F1 | Macro F1 |
|---|---|---|---|---|---|
| Main result | 0.742 | 0.888 | 0.727 | 0.800 | 0.718 |
| Target = any NCAA division (D1, D2, or D3) | 0.680 | 0.951 | 0.657 | 0.777 | 0.605 |
| Random 80/20 split (ignoring year) | 0.740 | 0.907 | 0.736 | 0.813 | 0.694 |
| NISCA All-Americans only | 0.698 | 0.958 | 0.687 | 0.801 | 0.591 |

**Table 5.** The chosen model under a different target, split, and population.

| Group | Swimmers | D1 rate | Accuracy | Macro F1 |
|---|---|---|---|---|
| Class of 2021 | 1,530 | .714 | 0.723 | 0.699 |
| Class of 2022 | 1,467 | .703 | 0.761 | 0.738 |
| Women | 1,417 | .804 | 0.765 | 0.680 |
| Men | 1,580 | .623 | 0.721 | 0.719 |

**Table 5a.** The chosen model's test performance by class and gender.

What Tables 5 and 5a show:
- **A random split gives nearly the same result** (0.694 vs. 0.718), so our conclusion doesn't depend on how we split.
- **Predicting any NCAA division is harder** (0.605). Almost everyone in this elite group swims somewhere in college, so the "no college" class is tiny and hard to find.
- **All-Americans only, the proposal's original wording, is also harder** (0.591). When everyone is very fast, speed separates them less. That's a property of the narrower group, not evidence that speed doesn't matter.
- **No subgroup breaks down.** Performance is similar across both test classes and both genders (Table 5a).

## Interpretation and limitations

**What the results show.** For elite high-school swimmers, high-school performance predicts D1 participation well above chance. Logistic regression on three speed measures plus gender reached a macro F1 of 0.72 on the 2021–2022 classes, against 0.42 for always guessing D1, and correctly flagged 78% of the swimmers who didn't swim D1.

**What they don't show.** Adding improvement trend, versatility, and All-America record didn't improve predictions (0.712 vs. 0.718 on test, 0.669 vs. 0.671 in CV). That means those features add little *on top of* speed in this population. It doesn't mean they're unrelated to D1 participation: they're partly correlated with speed, and Table 4 gives them positive coefficients. None of this is causal.

**Our starting assumptions:**

| Assumption from the proposal | Status |
|---|---|
| Faster high-school swimmers are more likely to swim D1 | **Supported.** Table 1e, Table 4, Figure 1. |
| Improvement trajectory adds predictive information | **Not supported in this data.** The full profile didn't beat level only (Tables 2 and 3). We can't rule out a small effect. |
| All-America status adds predictive information | **Not supported beyond speed.** It has a positive coefficient but didn't improve predictions. |
| The gender gap reflects more D1 roster spots for women | **Untestable** with our data. |

**What could make these results wrong:**
- **Elite sample.** Only USA Swimming top-100 swimmers are included, so the results don't apply to typical high-school swimmers.
- **Changing D1 rate.** The rate falls from 0.91 (class of 2015) to 0.70 (2022). If recent classes are missing college seasons, some "not D1" labels are really "not yet recorded".
- **Linkage errors.** If a D1 swimmer's college profile failed to link, they're labeled "not D1". We used only profiles confirmed by swim times to limit this.
- **Unmeasured factors.** Academics, finances, school choice, injuries, and walk-on decisions aren't in the data, so some errors can't be fixed with these features.

**What we'd try next:**
- Choose the decision threshold by cross-validation instead of using the default 0.5.
- Add classes after 2022 once their college careers are recorded.
- Extend the data beyond top-100 swimmers, so the results apply to more of the high-school population.
