# Retention Analysis: Why do SaaS customers churn within 90 days?

A full analytics lifecycle project (Ask, Prepare, Process, Analyse, Share, Act) for the VP of Customer Success at a B2B SaaS company.

## Business problem
About one in three accounts leaves within 90 days. The VP of Customer Success must decide where to spend next quarter's retention budget. This project finds which accounts churn, what they have in common, how much revenue is at risk and what to do about it. The full brief is in [`docs/project_brief.md`](docs/project_brief.md).

## Key findings
- **31.0%** of 993 accounts churn within 90 days, taking **$146K of $521K MRR (28.1%)** with them.
- **Billing cycle is the biggest factor:** monthly accounts churn at 43.5% against 12.3% for annual accounts (3.5 times as often; chi-square p < 0.001; odds ratio 4.1 after controlling for plan and behaviour).
- **Behaviour warns early:** churned accounts went a median 12 days without logging in against 4 for retained accounts, and each extra support ticket raises the odds of churn by about 25%.
- **Revenue at risk is concentrated:** Scale / Monthly accounts are 9% of accounts but 45% of lost revenue.
- **A simple rule (15+ days silent or 5+ tickets)** flags 25% of accounts, 60% of whom churn, and finds 49% of all churners.
- **Recommendations:** offer annual plans to monthly accounts, add early-warning alerts, run an adoption programme for Starter and low-engagement accounts, and pilot with a control group. A scenario (20% of monthly accounts moving to annual) is worth about $12K of retained MRR per 90-day cohort, an illustration rather than a forecast.

Read more: [executive summary](reports/executive_summary.md) | [visual report (PDF)](reports/visual_report.pdf) | [slides (PDF)](reports/slides.pdf) | [stakeholder Excel summary](reports/stakeholder_summary.xlsx)

## Tools
Python 3 (pandas, NumPy, SciPy, statsmodels, matplotlib, seaborn, openpyxl), SQLite (SQL with joins, HAVING and window functions), Jupyter notebooks, Looker Studio for the live dashboard.

## Repository structure
```
retention-analysis/
├── README.md
├── requirements.txt
├── docs/
│   └── project_brief.md             # Phase 1: stakeholder, question, decision, success measures
├── data/
│   ├── README.md                    # source, licence, date, field dictionary, ethics and privacy statement
│   ├── raw/saas_customer_retention.csv
│   └── processed/                   # cleaned_accounts.csv, cleaning_log.csv, retention.db (SQLite)
├── src/
│   ├── generate_retention_data.py   # dataset generator (seed 42), unchanged
│   ├── cleaning.py                  # audit_quality() and clean_accounts() -> (clean data, cleaning log)
│   └── build_reports.py             # builds the Excel summary, visual report and slides
├── notebooks/
│   ├── 01_cleaning.ipynb            # six-dimension audit, cleaning log, load into SQLite
│   ├── 02_eda.ipynb                 # univariate, bivariate and segmentation analysis
│   └── 03_analysis.ipynb            # SQL results, KPI scorecard, statistical tests
├── sql/queries.sql                  # six commented queries (JOIN, GROUP BY + HAVING, window functions)
├── outputs/
│   ├── figures/                     # EDA charts
│   └── summary_metrics.json         # KPIs and test results used in the reports
└── reports/
    ├── executive_summary.md
    ├── visual_report.pdf
    ├── slides.pdf                   # 10 slides
    ├── stakeholder_summary.xlsx     # filterable segment table with KPI sheet
    ├── speaker_notes.md             # 10-minute presentation plan and likely questions
    └── dashboard_guide.md           # how to build the Looker Studio dashboard
```

## How to run
From the repository root:

```bash
pip install -r requirements.txt

python src/generate_retention_data.py            # 1. re-create data/raw/saas_customer_retention.csv

jupyter nbconvert --to notebook --execute --inplace notebooks/01_cleaning.ipynb   # 2. audit, clean, build SQLite
jupyter nbconvert --to notebook --execute --inplace notebooks/02_eda.ipynb        # 3. EDA and charts
jupyter nbconvert --to notebook --execute --inplace notebooks/03_analysis.ipynb   # 4. SQL, KPIs, tests

python src/build_reports.py                      # 5. Excel summary, visual report, slides
```

Run the notebooks in order (each one needs the output of the previous one). Every number and chart in the reports is recreated by these commands. You can also open the notebooks in Jupyter and choose Restart & Run All.

## Dashboard
Live Looker Studio dashboard: **TODO: paste the public link here** after publishing it (build steps in [`reports/dashboard_guide.md`](reports/dashboard_guide.md)). Until then, the visual deliverable is [`reports/visual_report.pdf`](reports/visual_report.pdf).

## Author
**Enoch Baraka**, junior data analyst. GitHub: TODO add your profile link. Contact: TODO add your preferred email or LinkedIn.
