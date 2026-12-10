// Shared chart helpers for the report pages.
import * as Plot from "npm:@observablehq/plot";

// Horizontal bar chart of one score per approach. The baseline row is drawn in grey.
// rows: [{approach, value, baseline?: boolean}]
export function scoreBars(rows, {label, width = 640, domain = [0, 1]} = {}) {
  return Plot.plot({
    width,
    marginLeft: 250,
    marginRight: 50,
    x: {domain, label, grid: true},
    y: {label: null},
    marks: [
      Plot.barX(rows, {
        y: "approach",
        x: "value",
        sort: {y: "-x"},
        fill: (d) => (d.baseline ? "#9aa0a6" : "#2f7fc1")
      }),
      Plot.text(rows, {
        y: "approach",
        x: "value",
        text: (d) => d.value.toFixed(3),
        dx: 4,
        textAnchor: "start",
        fill: "currentColor"
      }),
      Plot.ruleX([0])
    ]
  });
}

// 2×2 confusion matrix. Cells are shaded by the share of the actual (row) class.
export function confusionMatrix({tn, fp, fn, tp}, {neg, pos, width = 440} = {}) {
  const rowTotal = {[neg]: tn + fp, [pos]: fn + tp};
  const cells = [
    {actual: neg, predicted: neg, n: tn},
    {actual: neg, predicted: pos, n: fp},
    {actual: pos, predicted: neg, n: fn},
    {actual: pos, predicted: pos, n: tp}
  ].map((d) => ({...d, share: d.n / rowTotal[d.actual]}));
  return Plot.plot({
    width: Math.min(width, 440),
    height: 240,
    marginLeft: 120,
    marginTop: 40,
    padding: 0.04,
    x: {label: "Predicted", domain: [neg, pos], axis: "top"},
    y: {label: "Actual", domain: [neg, pos]},
    color: {type: "linear", domain: [0, 1], range: ["#e8f1fa", "#1f5f99"]},
    marks: [
      Plot.cell(cells, {x: "predicted", y: "actual", fill: "share"}),
      Plot.text(cells, {
        x: "predicted",
        y: "actual",
        text: (d) => `${d.n.toLocaleString()}\n${(d.share * 100).toFixed(0)}% of actual ${d.actual}`,
        fill: (d) => (d.share > 0.5 ? "white" : "#1a1a1a"),
        fontSize: 12,
        lineHeight: 1.3
      })
    ]
  });
}
