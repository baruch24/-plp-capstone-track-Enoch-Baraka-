-- ============================================================================
-- SaaS customer retention: analytical queries (SQLite)
-- Database: data/processed/retention.db, built by notebooks/01_cleaning.ipynb
-- Tables:   accounts (one row per account), plan_catalog (list price per plan and billing cycle),
--           cleaning_log (one row per cleaning action)
-- Each query starts with a "-- QUERY n:" header; notebooks/03_analysis.ipynb runs them with
-- pd.read_sql. Conventions: churned_90d = 1 means the account churned within 90 days;
-- mrr_usd is monthly recurring revenue in US dollars.
-- ============================================================================


-- QUERY 1: Headline retention KPIs (logo churn and revenue churn)
-- Question: how many accounts and how much recurring revenue do we lose in 90 days?
SELECT
    COUNT(*)                                                         AS accounts,
    SUM(churned_90d)                                                 AS churned_accounts,
    ROUND(100.0 * SUM(churned_90d) / COUNT(*), 1)                    AS churn_rate_pct,
    SUM(mrr_usd)                                                     AS total_mrr_usd,
    SUM(CASE WHEN churned_90d = 1 THEN mrr_usd ELSE 0 END)           AS churned_mrr_usd,
    ROUND(100.0 * SUM(CASE WHEN churned_90d = 1 THEN mrr_usd ELSE 0 END)
          / SUM(mrr_usd), 1)                                         AS mrr_churn_pct
FROM accounts;


-- QUERY 2: Churn by plan and billing cycle, ignoring tiny groups (GROUP BY with HAVING)
-- Question: which plan and billing combinations churn most?
-- HAVING keeps only groups with at least 50 accounts so rates are not driven by noise.
SELECT
    plan_tier,
    billing_cycle,
    COUNT(*)                                          AS accounts,
    SUM(churned_90d)                                  AS churned_accounts,
    ROUND(100.0 * SUM(churned_90d) / COUNT(*), 1)     AS churn_rate_pct
FROM accounts
GROUP BY plan_tier, billing_cycle
HAVING COUNT(*) >= 50
ORDER BY churn_rate_pct DESC;


-- QUERY 3: Revenue at risk by plan, with list prices (JOIN)
-- Question: how much recurring revenue is lost in each plan, and how does it compare with the list price?
-- JOIN accounts to plan_catalog on the plan and billing cycle (composite key).
SELECT
    a.plan_tier,
    a.billing_cycle,
    p.list_mrr_usd,
    COUNT(*)                                                       AS accounts,
    SUM(a.churned_90d)                                             AS churned_accounts,
    SUM(CASE WHEN a.churned_90d = 1 THEN a.mrr_usd ELSE 0 END)     AS churned_mrr_usd,
    ROUND(1.0 * SUM(CASE WHEN a.churned_90d = 1 THEN a.mrr_usd ELSE 0 END)
          / SUM(a.seats_purchased), 2)                             AS churned_mrr_per_seat_usd
FROM accounts AS a
JOIN plan_catalog AS p
  ON p.plan_tier = a.plan_tier
 AND p.billing_cycle = a.billing_cycle
GROUP BY a.plan_tier, a.billing_cycle, p.list_mrr_usd
ORDER BY churned_mrr_usd DESC;


-- QUERY 4: Monthly signup cohorts with a rolling trend (window functions)
-- Question: is churn getting better or worse for newer cohorts?
-- Window functions: cumulative accounts and a 3-cohort moving average of the churn rate.
WITH cohort AS (
    SELECT
        signup_month,
        COUNT(*)                                       AS accounts,
        SUM(churned_90d)                               AS churned_accounts,
        100.0 * SUM(churned_90d) / COUNT(*)            AS churn_rate_pct
    FROM accounts
    GROUP BY signup_month
)
SELECT
    signup_month,
    accounts,
    churned_accounts,
    ROUND(churn_rate_pct, 1)                                                            AS churn_rate_pct,
    SUM(accounts) OVER (ORDER BY signup_month)                                          AS cumulative_accounts,
    ROUND(AVG(churn_rate_pct) OVER (ORDER BY signup_month
                                    ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1)       AS churn_3mo_moving_avg_pct
FROM cohort
ORDER BY signup_month;


-- QUERY 5: Top revenue-at-risk segments inside each plan (window function with PARTITION BY)
-- Question: within each plan, which billing and engagement segments lose the most revenue?
WITH segment AS (
    SELECT
        plan_tier,
        billing_cycle,
        engagement_band,
        COUNT(*)                                                       AS accounts,
        ROUND(100.0 * SUM(churned_90d) / COUNT(*), 1)                  AS churn_rate_pct,
        SUM(CASE WHEN churned_90d = 1 THEN mrr_usd ELSE 0 END)         AS churned_mrr_usd
    FROM accounts
    GROUP BY plan_tier, billing_cycle, engagement_band
)
SELECT *
FROM (
    SELECT
        segment.*,
        RANK() OVER (PARTITION BY plan_tier ORDER BY churned_mrr_usd DESC) AS rank_in_plan
    FROM segment
)
WHERE rank_in_plan <= 2
ORDER BY plan_tier, rank_in_plan;


-- QUERY 6: Early-warning rule and how many churners it catches (CASE WHEN, HAVING, window total)
-- Question: if Customer Success contacts accounts that have not logged in for 15+ days
-- or raised 5+ tickets, how well does that rule find the accounts that churn?
SELECT
    risk_flag,
    accounts,
    churned_accounts,
    ROUND(100.0 * churned_accounts / accounts, 1)                               AS churn_rate_pct,
    ROUND(100.0 * churned_accounts / SUM(churned_accounts) OVER (), 1)          AS share_of_all_churners_pct
FROM (
    SELECT
        CASE WHEN days_since_last_login >= 15 OR support_tickets_30d >= 5
             THEN 'Flagged' ELSE 'Not flagged' END    AS risk_flag,
        COUNT(*)                                      AS accounts,
        SUM(churned_90d)                              AS churned_accounts
    FROM accounts
    GROUP BY risk_flag
    HAVING COUNT(*) >= 30
)
ORDER BY risk_flag;
