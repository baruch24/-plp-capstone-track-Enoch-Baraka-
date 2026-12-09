# Data documentation

## Source, licence and date accessed

| Item | Detail |
|---|---|
| Dataset | SaaS customer retention (1,000 customer accounts, signups Oct 2024 to Aug 2026) |
| Source | **Synthetic data** produced by the generator in this repository: `src/generate_retention_data.py` (NumPy seed 42, called from the repository root). No real customer or third-party data is used. |
| Raw file | `data/raw/saas_customer_retention.csv` (re-create it with `python src/generate_retention_data.py`) |
| Licence | Created for this coursework by the author; free to reuse and share with attribution. Code and data are released under the MIT licence. |
| Date accessed | 8 December 2026 (date the file was generated) |

The generator deliberately injects realistic data problems (duplicates, mixed formats, blanks and billing errors), which are audited and fixed in `notebooks/01_cleaning.ipynb` using `src/cleaning.py`.

## Grain of each table

| Table | Grain (one row per...) | Location |
|---|---|---|
| Raw accounts | customer account, including 7 near-duplicate rows | `data/raw/saas_customer_retention.csv` |
| `accounts` (clean) | customer account (993 rows) | `data/processed/cleaned_accounts.csv`, SQLite table `accounts` |
| `plan_catalog` | plan tier and billing cycle (6 rows): list price and seat range | SQLite table `plan_catalog` |
| `cleaning_log` | cleaning action (13 rows) | `data/processed/cleaning_log.csv`, SQLite table `cleaning_log` |

SQLite database: `data/processed/retention.db` (built by notebook 01).

## Fields used

| Field | Type | Meaning |
|---|---|---|
| `account_id` | text | Pseudonymous account key (ACC-1001 ...) |
| `signup_date` | date | Date the account signed up |
| `plan_tier` | category | Starter, Growth or Scale |
| `billing_cycle` | category | Monthly or Annual |
| `mrr_usd` | integer | Monthly recurring revenue in US dollars (list price) |
| `seats_purchased` | integer | Seats bought |
| `avg_weekly_active_users` | integer | Average weekly active users (blank for 20 accounts) |
| `support_tickets_30d` | integer | Support tickets in the last 30 days |
| `nps_score` | integer 0-10 | Net promoter score (blank for 30 accounts) |
| `days_since_last_login` | integer 0-45 | Days since the account last logged in |
| `churned_90d` | 0 or 1 | 1 = churned within 90 days (the outcome) |

Derived fields added by cleaning: `signup_month`, `wau_ratio` (weekly active users / seats), `engagement_band` (Low below 0.40, Medium 0.40 to 0.69, High 0.70 and above, Unknown if usage is missing), `observation_complete` (account at least 90 days old at 31 Aug 2026), and flags `mrr_corrected`, `nps_missing`, `wau_missing`.

## Ethics and Privacy Statement

**Personal data.** The dataset contains no personal data: there are no names, email addresses, phone numbers, locations or user-level records. Each row is a business account, and the data is synthetic, so no real person or company is described.

**Fields that would be personal or sensitive in a real deployment, and how they are handled here:**

| Field | Why it could be sensitive | What was done |
|---|---|---|
| `account_id` | An identifier that could be linked back to a customer through the company's CRM | Kept only as a pseudonymous key (a sequential code with no embedded information). No lookup table to real customers exists in this repository. In a real project it would be replaced by a salted hash before analysis. |
| `nps_score`, `support_tickets_30d`, `days_since_last_login` | Behaviour and opinion of the account's staff | Used only in aggregate (averages, bands and rates). |
| `mrr_usd` | Commercially sensitive pricing information | Equals public list price here; reported in aggregate only. |
| `signup_date` | Could help re-identify an account in a small dataset | Reduced to month (`signup_month`) for the cohort analysis. |

**Removed or minimised:** no direct identifiers were ever collected; dates are generalised to months in cohort outputs; account-level rows are never shown in the reports.

**Why published outputs cannot identify individuals:** everything in `reports/` and `outputs/` is aggregated. The Excel stakeholder summary shows segments (plan, billing cycle and engagement band), and no segment under 10 accounts is published on its own (the smallest published segment has 20). No account IDs appear in any report, chart or slide. The cleaning log mentions a handful of account IDs (the duplicates removed and the three pricing corrections), but it is a technical file in `data/processed/` and is not part of the published reports.

**Fairness and honest use.** The findings describe associations in synthetic data and must not be used to treat customers unfairly or to make decisions about individuals; the early-warning rule is meant to trigger helpful outreach, not penalties.
