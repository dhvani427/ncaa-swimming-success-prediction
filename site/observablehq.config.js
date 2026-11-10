// Observable Framework config: https://observablehq.com/framework/config
export default {
  title: "From Pool Deck to D1",

  // Sidebar order mirrors the required report sections.
  pages: [
    {name: "Data", path: "/data"},
    {name: "Exploratory Data Analysis", path: "/eda"},
    {
      name: "Predictive Questions",
      open: true,
      pages: [
        {name: "Q1 · D1 Participation", path: "/q1-d1-participation"},
        {name: "Q2 · NCAA Championship Qualification", path: "/q2-ncaa-qualification"},
        {name: "Q3 · Collegiate Best Times", path: "/q3-collegiate-times"},
        {name: "Q4 · Collegiate Improvement", path: "/q4-collegiate-improvement"},
        {name: "Q5 · Development Patterns", path: "/q5-development-patterns"}
      ]
    },
    {name: "Ground Truth", path: "/ground-truth"},
    {name: "Decisions & Reflection", path: "/decisions"},
    {name: "Discussion & Conclusions", path: "/discussion"},
    {name: "Appendix", path: "/appendix"}
  ],

  // Swim theme: pool-blue light theme, deep-water dark theme (follows the reader's OS setting).
  // For custom CSS later, add `style: "style.css"` — note that replaces `theme`, so the
  // stylesheet must @import "observablehq:default.css" and the theme files itself.
  theme: ["glacier", "ocean-floor"],

  root: "src",
  footer: "DATA 3301 final project.",
  toc: true,
  pager: true,
  search: true
};
