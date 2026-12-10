---
title: Decisions & Reflection
---

# Decisions & Reflection

## Major decisions

<!-- TODO: Table: decision | options considered | why chosen | would we choose it again? Cover data sources, joins, target definitions, split/evaluation. Include AI-suggested decisions and how we checked them. -->

| Decision | Options considered | What we chose and why | Made by | How we checked it | Same choice again? |
|---|---|---|---|---|---|
| Q1/Q2 unit of analysis | One row per swimmer × event; one row per swimmer | **One row per swimmer.** The targets (D1, NCAA Championships) belong to a swimmer, and event rows would count the same person several times. | Team + AI | _TODO_ | _TODO_ |
| Q1/Q2 train/test split | Random 80/20; by graduating class | **By class** (2014–2020 train, 2021–22 test). Mimics predicting a new class. | AI suggested, team agreed | Reran with a random split: similar for Q1 (0.694 vs. 0.718, Table 5) and easier for Q2 (0.536 vs. 0.469, Table 11). | _TODO_ |
| Q1/Q2 model selection | Best test score; best cross-validated score | **Best 5-fold CV score.** Choosing by test score is leakage; the test set is used once. In Q2 we kept the CV choice (KNN) even though logistic regression scored higher on test. | AI | _TODO_ | _TODO_ |
| Q1 metric | Accuracy; macro F1 | **Macro F1.** 79% swam D1, so accuracy rewards always guessing D1. | AI | The always-D1 baseline scores 0.709 accuracy but 0.415 macro F1 (Table 3), and KNN had the best accuracy but the worst macro F1. | _TODO_ |
| Q2 metric | Accuracy; F1 for qualifiers | **F1 for qualifiers.** 12–15% qualify, so guessing "no" gets 0.879 accuracy and finds nobody. | AI | Baseline accuracy 0.879, F1 0 (Table 8). | _TODO_ |
| Q1/Q2 class imbalance | Ignore; always use `class_weight="balanced"`; let CV choose | **A grid option chosen by CV**, so the data decides. Balanced won in Q1; unbalanced won for logistic regression in Q2. | AI | CV results in Tables 2 and 7, including the unbalanced SVM collapsing to the baseline in Q1. | _TODO_ |
| Q1/Q2 feature sets | Speed only; full profile | **Both compared**, to test whether trend, versatility, and All-America record add anything. | Team + AI | Tables 2, 3, 7, 8. | _TODO_ |
| Missing NISCA values | Drop; impute; fill | **0 records, place 101.** Missing means "never listed", which is real information. | AI | _TODO_ | _TODO_ |
| Missing improvement trend | Impute; drop | **Drop 119 swimmers (1.2%).** Too few to matter, and avoids an imputation method not covered in class. | AI | _TODO_ | _TODO_ |
| Methods | Gradient boosting, ROC-AUC, permutation importance; class methods | **Class methods only.** The rubric requires explaining any method not covered in class, and class methods were sufficient. | Team (from rubric) | – | _TODO_ |
| Q1 population | NISCA All-Americans only (proposal); all ranked swimmers | **All ranked swimmers**, with All-Americans only as a check. Larger sample, and still answers the proposal's version. | AI suggested, team agreed | All-Americans-only result in Table 5 (macro F1 0.591). | _TODO_ |
| Q2 population | All swimmers; D1 swimmers only | **D1 swimmers.** Makes Q2 a different question from Q1: given D1, who reaches the NCAA Championships? | AI | Broader target checked in Table 11 (F1 0.331). | _TODO_ |
| SwimCloud profile filter | All matches; time-verified only | **Time-verified, with no suspected merged profiles.** A wrong link would attach the wrong college outcome to a swimmer. | AI | _TODO_ | _TODO_ |
| Grade-time outliers | Keep; blank them | **Blank any grade best more than 1.2× the high-school best.** Removes obvious bad links and typos. | AI | _TODO_ | _TODO_ |

**Table D1.** Major project decisions. "Made by" records whether a decision came from the team or from an AI tool. "How we checked it" says what evidence we used to confirm it.

