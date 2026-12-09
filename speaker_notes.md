# Presentation plan: 10 minutes (7 story + 3 live code) and 5 minutes of questions

## Story: 7 minutes (slides.pdf)

| Slide | Time | What to say |
|---|---|---|
| 1 Title | 0:15 | One sentence: "I analysed 993 SaaS accounts to find who leaves and what to do about it." |
| 2 Problem | 0:45 | The VP of Customer Success must decide where to spend the retention budget. Four questions, one success test: findings the team can act on and a pilot to measure. |
| 3 Data and cleaning | 0:45 | Audited against six quality dimensions. 7 duplicates removed, 3 pricing errors corrected, formats standardised; blanks left blank and flagged, not guessed. Everything is in a cleaning log. |
| 4 Headline | 0:40 | 31% of accounts and 28% of recurring revenue, $146K, are lost in 90 days. |
| 5 Billing | 1:00 | Monthly 44% vs annual 12%: 3.5 times as often. Not luck: chi-square p < 0.001, and it holds after controlling for everything else. |
| 6 Warning signs | 1:00 | Quiet accounts and busy support queues churn first: 19% to 81% by login gap, 16% to 62% by tickets. |
| 7 Money | 0:50 | Scale monthly accounts: 9% of accounts, 45% of lost revenue. Act there first. |
| 8 Evidence | 0:40 | Three tests plus a sensitivity check agree. Say plainly: association, not proof of cause. |
| 9 Recommendations | 0:50 | Annual offer, early-warning alerts, adoption programme. Scenario: about $12K MRR per cohort, an illustration not a forecast. |
| 10 Limitations | 0:25 | Synthetic snapshot, no reasons for leaving; next step is a pilot with a control group. |

## Live code walk-through: 3 minutes

1. **`src/cleaning.py` (60 s).** Show `clean_accounts()` returning `(clean, log)`. Point at the duplicate rule (`DUPLICATE_KEY`) and say why money-related fields are excluded from it. Run it and show the 13-line log.
2. **`sql/queries.sql` (60 s).** Open Query 4 (window functions) or Query 5 (RANK within plan); explain the CTE and what the window adds.
3. **`notebooks/03_analysis.ipynb` (60 s).** Show the chi-square cell: contingency table, test statistic, Cramer's V and relative risk. Then show `summary_metrics.json` to prove the slide numbers come from code.

Fallback if something breaks: every notebook already contains saved outputs, so scroll to them instead of re-running.

## Likely panel questions

- **Why can you not say annual billing prevents churn?** Observational data: committed customers may choose annual billing. A pilot with a control group would test the cause.
- **Why did you not impute the missing NPS and usage values?** Usage drives churn, so imputing would bias the engagement analysis; only 3% and 2% of rows are affected.
- **How reliable is the early-warning rule?** It is precise (60% of flagged accounts churn) but catches only 49% of leavers; it is a first filter, not a complete model.
- **Why did you keep the 116 young accounts?** Their outcome may be incomplete, so I flagged them and re-ran the main test without them: same result.
- **Is the $12K impact guaranteed?** No. It assumes converted accounts take on the annual churn rate for their plan; treat it as an order of magnitude to test.
- **How did you protect privacy?** No personal fields exist; IDs are pseudonymous; every published output is aggregated with a minimum group size of 10.
