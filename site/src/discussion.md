---
title: Discussion & Conclusions
---

# Discussion & Conclusions

## What the results say together

Do high-school swim times help us predict collegiate success? **Yes, but it depends on how success is measured: high-school times predict *where* a swimmer ends up in college (Division I, the NCAA meet, how fast they are) reasonably well, mostly because fast swimmers stay fast, but predict *how much a swimmer changes* in college only modestly.**

<span id="disc-table-1"></span>

| Question | What we predicted | Best result vs. baseline | What it shows |
|---|---|---|---|
| [Q1: Division I participation](./q1-d1-participation) | Swims Division I | Macro F1 0.72 vs. 0.42 (always guess D1) | **Predicts reasonably well** |
| [Q2: NCAA qualification](./q2-ncaa-qualification) | A D1 swimmer qualifies for the NCAA Championships | F1 0.47 for the model chosen by cross-validation (0.51 for the best model on test) vs. 0 (always guess no); top fifth of logistic regression's predictions (full profile) 45% qualified vs. 0.5% in the bottom fifth | **Ranks swimmers well**; exact yes/no calls are hard |
| [Q3: College best times](./q3-collegiate-times) | College best time in the primary event | R² 0.53 vs. 0.38 (high-school best plus the average change); average miss 1.81% of the swimmer's time vs. 2.08% | **Predicts reasonably well**, mostly from high-school speed |
| [Q4: College improvement](./q4-collegiate-improvement) | % improvement from high-school to college best | R² 0.19 vs. 0 (training mean); average miss 2.16 vs. 2.38 percentage points | **Modest**: right for groups, not individuals |
| [Q5: Club and region](./q5-club-region) | Swims D1, adding club and region | Balanced accuracy about 0.74 vs. 0.50 (always guess D1); at the same regularization strength, club and region changed it by less than 0.01 | **Nothing clear beyond performance** |

**Table 1.** Each question's best model against its baseline, on its test swimmers. The baselines are not the same kind: Q3's already uses each swimmer's high-school speed, while the others guess the most common answer or the average, so the gaps are not comparable across rows. Q1, Q2, Q4 and Q5 test on the 2021–2022 graduating classes; Q3 tests on a random 20% of swimmers from all classes, which its page notes may be slightly optimistic for a new class.

If success means whether a high-school swimmer goes on to swim Division I, or how fast they will be in college, our models predict it reasonably well, at least within our dataset (Table 1). How much a swimmer *improves* is trickier: our models were not a good guide to it, explaining only about a fifth of the differences between swimmers (Q4). Q3 and Q4 fit together: college speed is fairly predictable (R² 0.53) mainly because high-school speed carries over, while the *change* from high school to college, which is what's left over, is much harder to predict.

### Is a model better than a sorted list of times?

A coach could skip the models entirely and rank recruits by their best times. We tested that simpler tool: rank swimmers by their best high-school FINA points (a score that makes times comparable across events), and for D1, predict "yes" above a cutoff chosen on the training classes.

<span id="disc-table-2"></span>

| Question | Simple speed-based rule | Our best model |
|---|---|---|
| Q1 · Swims D1 | Sorting by best FINA points: macro F1 0.70 | 0.72 |
| Q2 · NCAA qualification rate, fastest vs. slowest fifth | Sorting by best FINA points: 43% vs. 0.9% | 45% vs. 0.5% (logistic regression, full profile) |
| Q3 · College best time | High-school best plus the average change: R² 0.38 | 0.53 |
| Q4 · Improvement | Speed-only model: R² 0.06 | 0.19 (trajectory features alone: 0.07) |

**Table 2.** Simple speed-based rules compared with our models. The Q1 and Q2 sorting rules use slightly different filters from those pages, so those comparisons are approximate (code: `notebooks/discussion_checks.py`). The Q3 rule is Q3's own second baseline.

**For yes/no levels, a sorted list of times does about as well as our models.** For D1 participation and NCAA qualification, the differences in Table 2 (0.70 vs. 0.72; 43% vs. 45%) are too small to call either one better. That is less surprising than it sounds: Q1's chosen model itself uses only gender and three measures of speed, so the comparison is one speed measure against three. It also fits how swimming works: coaches recruit mostly on times, so D1 rosters are partly built from the same numbers we used to predict them. The models' main value here is putting a number on how well times work, not beating them.

**For college times and improvement, the models do add something.** In Q3, the random forest explained more than "high-school best plus the average change" (R² 0.53 vs. 0.38); Q3's importance checks show that high-school speed dominates and that how a swimmer was improving adds a little, but they don't split the gain any further. In Q4, speed alone explained R² 0.06 and trajectory features alone (how fast a swimmer was improving, and whether their best came as a senior) 0.07, while all features together reached 0.19. The gains are real but modest, and we did not test which combination of features produces them.

**Beyond speed, how a swimmer was improving in high school added little on average** ([Q1](./q1-d1-participation), [Q5](./q5-club-region)). It may have helped a little for NCAA qualification, where the full profile scored best on the test set but tied in cross-validation ([Q2](./q2-ncaa-qualification)), and it helped for college improvement, where adding trajectory features to speed raised R² from 0.06 to 0.15 ([Q4](./q4-collegiate-improvement)). In [Q3](./q3-collegiate-times), the most useful trajectory feature was whether a swimmer's senior year fell short of their best, the most important feature after the three speed measures. The yearly rate of improvement added little in Q3, and Q4 did not test it on its own, so we can't say whether swimmers who improved quickly in high school keep improving in college.

### Patterns that repeat across questions

1. **Speed does most of the work.** In Q1, improvement trend, versatility and All-America status added little on top of speed. In Q3, shuffling the speed features made the model worse than guessing the average, while improvement trend came a distant second and All-America status added nothing measurable. In Q5, club and region added nothing consistent. In Q4, other features added to speed (0.06 to 0.19), but trajectory features alone predicted little (R² about 0.06–0.07), so we can't credit any single group.
2. **Reaching a level is easier to predict than what happens after.** College improvement likely depends on things high-school times can't show. From our experience of the sport, the first college year brings much higher training volume than club or high-school swimming, a structured lifting program and a packed schedule, along with new coaching, event changes and injuries; we did not test these. Faster high-school swimmers also improved *less* (median 2.6% for the slowest quarter vs. 0.9% for the fastest). Two likely reasons are that they had less room left to drop time, and *regression to the mean*: a best time that was unusually good partly by luck tends to be followed by a more ordinary one. Q4 could not test either.
3. **Newer classes look different from older ones.** The share who swam D1 falls from 91% (class of 2015) to 70% (2022). Mostly, we think, this comes from how the data was collected: our lists start in 2016, so the class of 2015 appears only as 18-year-olds, when only the very fastest are still in the top 100 ([EDA](./eda)). Unfinished college careers may add to it, as may COVID, which cancelled the 2020 NCAA Championships and disrupted the 2020–21 season, and NCAA rule changes (an extra year of eligibility after COVID, and the 2021 transfer rule) that may have squeezed roster spots. This shift doesn't always make prediction harder: Q1 scored *higher* on the class of 2022 than on 2021. But Q4 overpredicts the class of 2022's improvement by about 0.2 points, probably because their college careers weren't finished.

### What swimming itself does to the numbers

From our experience, swimmers train all season to be fastest at their championship meets, such as a conference championship or the NCAA meet, while mid-season meets are mostly for refining technique. Our comparisons use each swimmer's *best* time, so they depend on whether an event gets a championship meet in college. The 1000 free shows what may happen when it doesn't: it is the only event where the typical swimmer got slower in college (median −0.94%). College championships swim the 500 and 1650 instead, and only 21% of college 1000 bests came from a championship or invitational, against 93% for the 1650 (training classes; meets classified by their names, so these shares are approximate). Among the 1,022 swimmers who swam both, the median change was −0.78% in the 1000 but +0.91% in the 1650. Q3 found the same thing from a different angle: among swimmers whose main event was the 1000, the median change was −1.8%, the only event below zero. This suggests the swimmers didn't get slower and their college 1000s simply weren't rested, though we did not test this directly.

## What these results do not show

**The biggest caveat is who is in our data.** Every swimmer was an elite high-school swimmer: each was in USA Swimming's national top 100 for their age in at least one event ([EDA, Figure 1](./eda)). We searched for about 15,000 swimmers and linked 13,792, and each question modeled between about 7,400 and 9,600 of them, but they are not representative of high-school swimmers as a whole, and they are skewed toward the fastest.

**This caveat also helps explain our weaker results.** Because everyone in our data was already fast, there is only a narrow range of high-school speed, which leaves little room for speed to tell swimmers apart. That likely makes the links between high-school times and college outcomes look weaker than they would across all high-school swimmers (statisticians call this *range restriction*). Our modest results are a statement about elite swimmers. **They do not show that high-school times don't matter.**

**Nothing here is causal.** Our models find patterns, not causes. A feature the models rely on, such as speed, is a signal, not a lever: we have not shown that swimming faster in high school *makes* a swimmer more or less likely to succeed in college.

**Some swimmers are missing from every question.** We only see swimmers whose SwimCloud profile we could confirm by matching a race time (91% of those we searched), and in Q4 only those who swam the same event in college. In our experience, coaches usually recruit for a specific event and most swimmers keep it, but swimmers who switched events, stopped swimming, or whose results SwimCloud doesn't have are not in our comparisons, and their outcomes may differ. A few links may also be wrong; we did not hand-check a sample.

## Advice for someone using our models

**To recruiters and coaches:** this tool is a preliminary signal of whether a high-school swimmer will make it to D1, but it does not replace years of judgment and intuition. For D1 and NCAA qualification, a sorted list of times captures about as much as our models do (Table 2). When you use a model, choose it for the mistake you can afford: in Q2, a cautious model flags few swimmers and is usually right, while a wide-net model finds most future qualifiers but flags many who won't qualify.

**To swimmers:** you are not defined by what the model outputs. It is a tool that describes patterns found among elite swimmers, and it can't predict any one person's future. In Q4, an individual prediction can easily be off by 2 percentage points or more.

**To anyone reusing these models:** most were trained on swimmers who graduated in 2014–2020 (Q3 on a random 80% of all classes). Recruiting, roster sizes and college seasons change, so check them on new graduating classes before relying on them.

## What we learned about predictive data science

- **The right metric depends on the question being asked, and on choices we made.** Our questions used macro F1 (D1 participation), F1 for qualifiers (NCAA qualification), RMSE (college times and improvement) and balanced accuracy (club and region). Q1 and Q5 predict the same D1 outcome with different metrics and slightly different swimmers, so their scores can't be compared directly; that's a choice we would align next time.
- **Accuracy alone can be misleading.** In Q1, always guessing "D1" scored 0.71 accuracy while finding none of the swimmers who didn't swim D1. In Q4's yes/no version, always guessing "improved" had the highest F1 of any model (0.79).
- **The baseline you compare against matters.** "Always guess the most common answer" is the minimum. Comparing against a sorted list of times (Table 2) was a tougher, fairer test, and it changed how we read our D1 results.
- **How you split the data can change the answer.** In Q4, a random split by swimmer looked easier (R² 0.24) than predicting a new graduating class (0.19); in Q1 it went the other way (0.69 vs. 0.72). Splitting by class matches how the models would really be used, so it is the honest test, whichever way it moves the score.
- **Most of the work was data, not models.** Searching for about 15,000 swimmers across sources with no shared ID took longer than all of the modeling, and data problems changed results: some SwimCloud profiles mixed two different people with the same name, and we removed 106 suspected merged profiles before modeling ([Q1, Table 1a](./q1-d1-participation)).
- **Knowing the sport explains the numbers.** The 1000 free looked like swimmers getting slower until swimming knowledge (college championships don't swim it) pointed us to a likely reason.
- **Check the choices your tools make.** An AI tool proposed many of our defaults, such as cut-offs, imputation and search grids. Several were fine, and some were wrong until we checked them against the data.

## What comes next

This project is a first step, not a final answer. With more time, we would:

1. **Follow the 2022 graduates** and add their data once their college seasons are over.
2. **Collect data on swimmers outside the national top 100**, so the results describe more than elite swimmers and the range-restriction problem shrinks.
3. **Predict each college season** instead of one final best, to see whether swimmers start slower after the freshman transition and improve later.
4. **Hand-check a random sample of our SwimCloud matches** against real team rosters, to measure our matching error directly.
5. **Add what times can't capture**, such as training load, coaching and injuries, if that information could be found.

We want to end with a caution: our models are best read as a description of how elite high-school swimmers' careers tend to go, not as a forecast for any one athlete.
