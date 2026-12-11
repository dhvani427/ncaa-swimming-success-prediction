---
title: From Pool Deck to D1
---

# From Pool Deck to D1

_Can a swimmer's high-school performance and improvement trajectory predict their success in NCAA Division I swimming?_

**Project:** From Pool Deck to D1 · **Team:** Data Divers · DATA 3301

## Team

<!-- Focus areas are the course lecture topics each member is responsible for.
     Replace each [sections TBD] with the report sections where that focus area appears. -->

| Member | Email | Focus area(s) | Report sections where it appears |
|---|---|---|---|
| Yanitsa Ivanova | yivanova@calpoly.edu | Ensemble methods, Random Forests | [sections TBD] |
| Dhvani Goel | dhgoel@calpoly.edu | One-Hot Encoding and Predictive Modeling | [sections TBD] |
| Isaac Pressman | ipressma@calpoly.edu | Classification | [sections TBD] |
| Samson Chang | schan119@calpoly.edu | Model Evaluation and Cross-Validation | Q4 Design (grouped cross-validation, split by class, metric choices) and Interpretation (Table 7 checks: grouped vs. plain CV, shuffled target, random vs. class split); Data → Integration (SwimCloud linking); Decisions (Q4 rows) |

## Introduction

<!-- Rough draft. Keep the facts that are already true (sources, question list), fill in the
     [TBD] parts, and rewrite the whole section at the end once results are final. -->

This project asks whether what a swimmer does in high school (their times, rankings, and how quickly they improve) can help predict what happens once they reach college swimming. We look at several different outcomes: whether a swimmer competes in NCAA Division I, whether they qualify for the NCAA Championships, how fast their best college times are, whether they keep improving after high school, and whether a swimmer's club and region add anything beyond their own performance. [TBD: add why these questions interested us.]

To study this, we bring together three sources: NISCA High School All-America records, USA Swimming historical times and rankings, and SwimCloud swimmer profiles and collegiate outcomes. [TBD: how many swimmers and years the data covers, and how swimmers were matched across sources.] All of the data shown in this report has had identifying information removed.

Each member of our team took on one or more of the predictive questions, comparing several modeling approaches against a simple baseline. [TBD: a short, plain-language summary of what we found, to be written only after the final results are confirmed. Results are still pending.]

## Questions

1. [Q1 · D1 Participation](./q1-d1-participation): will a top high-school swimmer compete in Division I?
2. [Q2 · D1 Championship Qualification](./q2-ncaa-qualification): among D1 swimmers, who qualifies for the D1 NCAA Championships?
3. [Q3 · Collegiate Best Times](./q3-collegiate-times): how fast will they swim their primary event in college?
4. [Q4 · Collegiate Improvement](./q4-collegiate-improvement): how much, if at all, do they improve on their high-school best?
5. [Q5 · Club & Region](./q5-club-region): do club and region add anything beyond individual performance?
