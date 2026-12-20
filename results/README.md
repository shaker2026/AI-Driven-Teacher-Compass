# Aggregate empirical results

These are supplied aggregate outputs from the four-teacher comparison, not newly generated teacher judgments. The primary comparison has 850 essay/category units, of which 700 have definite reference decisions and 150 are inconclusive. It reports 111 true-positive alerts, 93 false-positive alerts, 49 false-negative alerts and 447 true-negative non-alerts; overall F1 is 0.60989. The underlying expert majority is a reference judgment, not infallible ground truth.

- diagnostic_agreement_summary.csv: overall, dimension and category metrics, including agreement and available confidence intervals.
- decided_only_sensitivity.csv: separate analysis excluding prototype review-only decisions.
- evidence_screened_sensitivity.csv: separate analysis accounting for audited annotation evidence flags.
- category_class_prevalence.csv: aggregate flag and expert-reference prevalence in the selected sample.

The primary flag-based analysis and sensitivity analyses answer distinct questions; do not substitute favorable sensitivity results for primary results. Reading comprehension and numerical lexical diversity are outside the expert category comparison. Class-level prevalence in this score-balanced sample is illustrative, not population prevalence. The CSVs contain no case IDs, raw essays, or teacher identifiers.
