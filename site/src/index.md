---
title: From Pool Deck to D1
---

# From Pool Deck to D1

_Can a swimmer's high-school performance and improvement trajectory predict their success in college swimming?_

**Project:** From Pool Deck to D1 · **Team:** Data Divers · DATA 3301

## Team

| Member | Email | Focus area(s) | Report sections where it appears |
|---|---|---|---|
| Yanitsa Ivanova | yivanova@calpoly.edu | Ensemble methods, Random Forests | [Q3](./q3-collegiate-times) Approaches tried (random forest vs. linear regression and KNN, and its tuning grid) and Results → "Focus area: what the random forest relies on" (permutation importance, built-in importance, retraining without features, partial dependence) |
| Dhvani Goel | dhgoel@calpoly.edu | One-Hot Encoding and Predictive Modeling | [Q5](./q5-club-region) Implementation (one-hot encoding of gender, primary event, region and club) and Approaches tried (individual vs. grouped club categories, regularization comparison for the many club columns) |
| Isaac Pressman | ipressma@calpoly.edu | Classification | [Q1](./q1-d1-participation) and [Q2](./q2-ncaa-qualification) (logistic regression, KNN and linear SVM classifiers, class balancing, macro F1 and F1, confusion matrices, Q2's probability cutoff in Figure 5) |
| Samson Chang | schan119@calpoly.edu | Model Evaluation and Cross-Validation | Q4 Design (grouped cross-validation, split by class, metric choices) and Interpretation (Table 7 checks: grouped vs. plain CV, shuffled target, random vs. class split); Data → Integration (SwimCloud linking); Decisions (Q4 rows) |

## Introduction

This project asks whether what a swimmer does in high school (their times, rankings, and how quickly they improve) can help predict what happens once they reach college swimming. We look at several different outcomes: whether a swimmer competes in NCAA Division I, whether they qualify for the NCAA Championships, how fast their best college times are, whether they keep improving after high school, and whether a swimmer's club and region add anything beyond their own performance.

We chose this topic out of a shared interest in sports, and swimming suits it well: every race produces a time, so performances can be compared across meets, seasons and swimmers. That also sets a high bar. Anyone could rank recruits simply by their best times, so a model is only worth having if it does better. Our models therefore use more than times: national rankings, improvement trend, how a swimmer's senior year compared with their best, the number of events they swam, All-America honors, and club and region. Throughout the report we ask whether that extra information predicts college outcomes better than speed alone.

To study this, we bring together three sources: NISCA High School All-America records, USA Swimming historical times and rankings, and SwimCloud swimmer profiles and collegiate outcomes. The USA Swimming top-100 lists for ages 14–18 (2016–2022 seasons) give us 98,000 swims by about 15,000 swimmers. We linked 13,792 of them to a SwimCloud profile by finding one of their USA Swimming times in the profile's race history, and matched NISCA All-America results (2011–2022) by name, gender and graduation year. Because every swimmer was in the national top 100 for their age, our results describe elite high-school swimmers, not high-school swimmers in general. The [Data](./data) page explains the collection and linking. All of the data shown in this report has had identifying information removed.

Each member of our team took on one or more of the predictive questions, comparing several modeling approaches against a simple baseline. In short, high-school performance predicts *where* a swimmer ends up in college reasonably well, but *how much they change* only modestly:

- **D1 participation and NCAA qualification** are predictable well above the baseline, but sorting swimmers by their best times did about as well as our models.
- **College best times** are predictable (R² 0.53), and here the models clearly beat a rule based on high-school speed alone (R² 0.38).
- **College improvement** is hard to predict (R² 0.19). Speed alone (R² 0.06) or trajectory alone (0.07) explains very little; all the features together reach 0.19.
- **Beyond speed, how a swimmer was improving in high school added little on average.** The most useful trajectory signal was whether a swimmer's senior year fell short of their best (Q3's most important feature beyond speed), and a fast rate of improvement did not identify who would keep improving in college.
- **Club and region** added nothing consistent beyond a swimmer's own performance.

None of these results are causal. The [Discussion & Conclusions](./discussion) page brings them together.

## Questions

1. [Q1 · D1 Participation](./q1-d1-participation): will a top high-school swimmer compete in Division I?
2. [Q2 · D1 Championship Qualification](./q2-ncaa-qualification): among D1 swimmers, who qualifies for the D1 NCAA Championships?
3. [Q3 · Collegiate Best Times](./q3-collegiate-times): how fast will they swim their primary event in college?
4. [Q4 · Collegiate Improvement](./q4-collegiate-improvement): how much, if at all, do they improve on their high-school best?
5. [Q5 · Club & Region](./q5-club-region): do club and region add anything beyond individual performance?

## Key terms

<span id="intro-table-1"></span>

| Term | Meaning in this report |
|---|---|
| **NCAA Division I (D1)** | The highest level of U.S. college athletics. Divisions II and III (D2, D3) are smaller programs. Q1, Q2 and Q5 are about D1; Q3 and Q4 include all three divisions. |
| **NCAA Championships** | The end-of-season national meet, which only the fastest college swimmers qualify for. Here it means swimming an individual event at the D1 meet at least once. |
| **Short course yards** | Races in a 25-yard pool, the format of U.S. high-school and college swimming. All times in this report are short course yards. |
| **Personal best** | A swimmer's fastest time in an event over a period, such as their high-school best or college best. |
| **Primary event** | The event in which a swimmer's high-school best was strongest. |
| **FINA points** | A score that puts times from different events and genders on one scale; faster times score higher. |
| **National ranking** | A swimmer's place on the USA Swimming top-100 list for their age, or across ages 14–18. |
| **Improvement trend** | How quickly a swimmer's best time dropped from year to year in high school, as a % per year. With the gap between a swimmer's senior-year best and their overall high-school best, this makes up their **trajectory**. |
| **NISCA All-America** | National high-school honor lists of the fastest high-school swimmers each year. |
| **Club and LSC (region)** | Most competitive swimmers train with a USA Swimming club. Clubs belong to a Local Swimming Committee (LSC), one of the regions USA Swimming is divided into. |
| **Graduating class** | The year a swimmer finished high school. Most questions train on the classes of 2014–2020 and test on 2021–2022, the way a model would be used on future recruits. |
| **Baseline** | The simplest prediction, such as always guessing the most common outcome. A model is only useful if it beats its baseline. |

**Table 1.** Terms used throughout the report.
