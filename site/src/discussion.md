---
title: Discussion & Conclusions
---

# Discussion & Conclusions

## What the results say together

Do high-school swim times help us predict collegiate success? **Yes, but it depends on how success is measured.**

If success means whether a high-school swimmer goes on to swim Division I, our models predict it reasonably well, at least within our dataset: the best model scored a macro F1 of 0.72, compared with 0.42 for always guessing D1 ([Q1](./q1-d1-participation)).

Performance after high school is trickier. Our models were not a good guide to how much a swimmer will improve in college: the best model explained only about a fifth of the differences in improvement (R² 0.19, [Q4](./q4-collegiate-improvement)).

## What these results do not show

The biggest caveat is who is in our data. Every swimmer was an **elite** high-school swimmer: each was in USA Swimming's national top 100 for their age in at least one event, with high FINA point scores. Our sample is large (about 15,000 swimmers), but it is not representative of high-school swimmers as a whole, and it is skewed toward the fastest swimmers.

Because everyone in our data was already fast, there is only a narrow range of high-school speed, which leaves little room for speed to tell swimmers apart. That may make the links between high-school times and college outcomes look weaker than they would across all high-school swimmers.

## Advice for someone using our models

To recruiters and coaches: this tool is a preliminary signal of whether a high-school swimmer will make it to D1, but it does not replace years of judgment and intuition.

To swimmers: you are not defined by what the model outputs. It is a tool that describes patterns found among elite swimmers, and it can't predict any one person's future.

## What we learned about predictive data science

- **The right metric depends on the question being asked.** Each of our questions needed a different one: macro F1 for D1 participation, F1 for NCAA qualifiers, and RMSE and balanced accuracy for improvement.
- **Accuracy alone can be misleading.** In Q1, always guessing "D1" scored 0.71 accuracy while finding none of the swimmers who didn't swim D1, so prioritizing accuracy would not have helped us.

## What comes next

1. Follow the 2022 graduates and add their data once their college seasons are over.
2. Collect data on high-school swimmers outside the national top 100, so the results describe more than elite swimmers.



