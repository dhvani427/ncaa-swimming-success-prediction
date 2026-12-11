# Explorations: dropped approaches

Code for approaches we tried and dropped. The report cites each one in the question's **Approaches tried** section, and the [Appendix](../site/src/appendix.md) (Table 5) lists all dropped approaches by question.

| File | Question | What it tried | Why we dropped it | Cited in |
|---|---|---|---|---|
| `q4_first_version_dropna.ipynb` | Q4 | First version of Q4: linear regression, KNN and random forest on high-school features, dropping every row with a missing feature. | Dropping rows removed about 10% of rows, mostly swimmers with one season in an event. The final notebook fills missing values instead. | [Q4, Approaches tried](../site/src/q4-collegiate-improvement.md) |
| `q4_first_linear_baseline.py` | Q4 | Ridge-regression baseline for improvement % from high-school features, with a "was missing" 0/1 column per feature. Trained on graduating classes up to 2020, tested on 2021–22. | The "was missing" columns barely changed KNN or the forest, so we dropped them to keep the method simple to explain. | [Q4, Approaches tried](../site/src/q4-collegiate-improvement.md) |
| `q4_gradient_boosting_auc.py` | Q4 | Gradient boosting against linear models for improvement % and for the yes/no "improved" target, scored with ROC-AUC and permutation importance. | Not covered in class, and its test R² was similar (about 0.19), so we kept the models from class. | [Q4, Approaches tried](../site/src/q4-collegiate-improvement.md) |

The two `.py` scripts read `swimcloud_outputs/event_bests.csv` and `swimcloud_outputs/swimmers_college.csv`. To run them, point those paths at `data/processed/`. The notebook downloads its input files from Google Drive.
