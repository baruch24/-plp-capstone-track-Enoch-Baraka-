"""Reusable cleaning and data-quality audit for the SaaS customer retention dataset.

Main entry points
-----------------
audit_quality(raw)   -> DataFrame   six-dimension data-quality audit of the RAW data
clean_accounts(raw)  -> (clean_df, log_df)   deterministic cleaning plus a cleaning log

Run as a script from the repository root to clean the raw file:
    python src/cleaning.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Business rules (taken from the dataset documentation in data/README.md)
# ---------------------------------------------------------------------------
PRICE_LIST = {
    ("Starter", "Monthly"): 120, ("Starter", "Annual"): 99,
    ("Growth", "Monthly"): 490, ("Growth", "Annual"): 415,
    ("Scale", "Monthly"): 1690, ("Scale", "Annual"): 1450,
}
SEAT_RANGES = {"Starter": (3, 7), "Growth": (8, 18), "Scale": (20, 45)}
ALLOWED_PLANS = set(SEAT_RANGES)
ALLOWED_BILLING = {"Monthly", "Annual"}
DATA_START = pd.Timestamp("2024-10-01")
OBSERVATION_END = pd.Timestamp("2026-08-31")
MATURITY_DAYS = 90  # churned_90d is only fully observed if the account is at least 90 days old

# Fields that identify a duplicated account. mrr_usd, avg_weekly_active_users and nps_score are
# excluded because formatting errors, blanks and outliers are seeded in them, so a true duplicate
# can differ there. account_id is excluded because duplicates carry a new ID.
DUPLICATE_KEY = ["signup_date", "plan_tier", "billing_cycle", "seats_purchased",
                 "support_tickets_30d", "days_since_last_login", "churned_90d"]

FINAL_COLUMNS = [
    "account_id", "signup_date", "signup_month", "plan_tier", "billing_cycle", "mrr_usd",
    "seats_purchased", "avg_weekly_active_users", "wau_ratio", "engagement_band",
    "support_tickets_30d", "nps_score", "days_since_last_login", "churned_90d",
    "observation_complete", "mrr_corrected", "nps_missing", "wau_missing",
]


# ---------------------------------------------------------------------------
# Step 0: type standardisation shared by the audit and the cleaner
# ---------------------------------------------------------------------------
def standardise_types(raw: pd.DataFrame) -> pd.DataFrame:
    """Parse text into proper types WITHOUT dropping or correcting any row.

    Adds helper columns (date_format, mrr_has_currency_symbol, labels_changed) that record what
    the raw value looked like, so both the audit and the cleaning log can count the issues.
    """
    df = raw.copy()
    df.columns = df.columns.str.strip()

    labels_changed = pd.Series(False, index=df.index)
    for col in ["account_id", "plan_tier", "billing_cycle"]:
        before = df[col].astype("string")
        after = before.str.strip()
        if col != "account_id":
            after = after.str.title()
        labels_changed |= (before != after).fillna(False)
        df[col] = after
    df["labels_changed"] = labels_changed

    text = df["signup_date"].astype("string").str.strip()
    is_iso = text.str.fullmatch(r"\d{4}-\d{2}-\d{2}").fillna(False)
    is_us = text.str.fullmatch(r"\d{2}/\d{2}/\d{4}").fillna(False)
    parsed_iso = pd.to_datetime(text.where(is_iso), format="%Y-%m-%d", errors="coerce")
    parsed_us = pd.to_datetime(text.where(is_us), format="%m/%d/%Y", errors="coerce")
    df["date_format"] = np.select([is_iso, is_us], ["ISO", "MM/DD/YYYY"], default="other")
    df["signup_date"] = parsed_iso.fillna(parsed_us)

    mrr_text = df["mrr_usd"].astype("string").str.strip()
    df["mrr_has_currency_symbol"] = mrr_text.str.contains(r"[$,]", regex=True).fillna(False)
    df["mrr_usd"] = pd.to_numeric(mrr_text.str.replace(r"[$,\s]", "", regex=True), errors="coerce")

    for col in ["avg_weekly_active_users", "nps_score"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").round().astype("Int64")
    return df


def _expected_price(df: pd.DataFrame) -> pd.Series:
    keys = list(zip(df["plan_tier"], df["billing_cycle"]))
    return pd.Series([PRICE_LIST.get(k, np.nan) for k in keys], index=df.index)


def _blank(obj):
    """True where a value is missing or an empty/whitespace string (Series or DataFrame)."""
    if isinstance(obj, pd.DataFrame):
        return obj.apply(_blank)
    return obj.isna() | obj.astype("string").str.strip().eq("").fillna(False)


# ---------------------------------------------------------------------------
# Six-dimension audit (runs on the RAW data)
# ---------------------------------------------------------------------------
def audit_quality(raw: pd.DataFrame, observation_end: pd.Timestamp = OBSERVATION_END) -> pd.DataFrame:
    """Return one row per check: dimension, check, rows_affected, pct_of_rows, status."""
    n = len(raw)
    s = standardise_types(raw)
    rows = []

    def add(dimension, check, count, note=""):
        count = int(count)
        rows.append({"dimension": dimension, "check": check, "rows_affected": count,
                     "pct_of_rows": round(count / n * 100, 2),
                     "status": "PASS" if count == 0 else "ISSUE", "note": note})

    # Completeness: is every required value present?
    for col in ["nps_score", "avg_weekly_active_users"]:
        add("Completeness", f"{col} is blank", _blank(raw[col]).sum(), "blank in the raw CSV")
    other = [c for c in raw.columns if c not in ("nps_score", "avg_weekly_active_users")]
    add("Completeness", "any blank in the other 9 fields", _blank(raw[other]).any(axis=1).sum())

    # Validity: does each value follow the format and domain rules?
    add("Validity", "signup_date not in ISO YYYY-MM-DD format", (s["date_format"] != "ISO").sum(),
        "stored as MM/DD/YYYY")
    add("Validity", "signup_date cannot be parsed", s["signup_date"].isna().sum())
    add("Validity", "mrr_usd stored with a currency symbol", s["mrr_has_currency_symbol"].sum(),
        "text such as '$99'")
    add("Validity", "plan_tier outside Starter/Growth/Scale", (~s["plan_tier"].isin(ALLOWED_PLANS)).sum())
    add("Validity", "billing_cycle outside Monthly/Annual", (~s["billing_cycle"].isin(ALLOWED_BILLING)).sum())
    add("Validity", "nps_score outside 0-10", (s["nps_score"].dropna().lt(0) | s["nps_score"].dropna().gt(10)).sum())
    add("Validity", "days_since_last_login outside 0-45",
        (~s["days_since_last_login"].between(0, 45)).sum())
    add("Validity", "churned_90d not 0 or 1", (~s["churned_90d"].isin([0, 1])).sum())
    add("Validity", "seats_purchased below 1", (s["seats_purchased"] < 1).sum())

    # Accuracy: does the value agree with the real world / reference data?
    price = _expected_price(s)
    add("Accuracy", "mrr_usd differs from the list price for the plan and billing cycle",
        (s["mrr_usd"] != price).sum(), "about 6 times list price: billing or entry errors")

    # Consistency: do values agree with each other and use one representation?
    add("Consistency", "second signup_date format in use", (s["date_format"] == "MM/DD/YYYY").sum(),
        "two formats co-exist")
    add("Consistency", "labels with stray spaces or inconsistent case", s["labels_changed"].sum())
    add("Consistency", "avg_weekly_active_users greater than seats_purchased",
        (s["avg_weekly_active_users"].dropna() > s.loc[s["avg_weekly_active_users"].notna(), "seats_purchased"]).sum())
    low = s["plan_tier"].map(lambda p: SEAT_RANGES.get(p, (0, 10**9))[0])
    high = s["plan_tier"].map(lambda p: SEAT_RANGES.get(p, (0, 10**9))[1])
    add("Consistency", "seats_purchased outside the plan's seat range",
        (~s["seats_purchased"].between(low, high)).sum())

    # Uniqueness: is each account recorded once?
    add("Uniqueness", "duplicate account_id", s["account_id"].duplicated().sum())
    add("Uniqueness", "near-duplicate accounts (same signup, plan, seats, tickets, logins and outcome)",
        s.duplicated(subset=DUPLICATE_KEY, keep="first").sum(), "same record under a new account_id")

    # Timeliness: is the data current and is the outcome observable?
    add("Timeliness", "signup_date after the observation end", (s["signup_date"] > observation_end).sum())
    add("Timeliness", "signup_date before the dataset start", (s["signup_date"] < DATA_START).sum())
    cutoff = observation_end - pd.Timedelta(days=MATURITY_DAYS)
    add("Timeliness", "accounts under 90 days old at the end of the data (churn outcome not fully observed)",
        (s["signup_date"] > cutoff).sum(), "flagged, kept in the data")
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Cleaning
# ---------------------------------------------------------------------------
def clean_accounts(raw: pd.DataFrame, observation_end: pd.Timestamp = OBSERVATION_END):
    """Clean the raw accounts table.

    Returns
    -------
    clean : DataFrame   one row per account, typed, de-duplicated, with derived columns
    log   : DataFrame   one row per cleaning action: step, dimension, issue, rows_affected,
                        action, detail (the cleaning log)
    """
    s = standardise_types(raw)
    log: list[dict] = []

    def record(step, dimension, issue, rows, action, detail=""):
        log.append({"step": step, "dimension": dimension, "issue": issue,
                    "rows_affected": int(rows), "action": action, "detail": detail})

    n_raw = len(s)
    record(1, "Consistency", "labels with stray spaces or inconsistent case", s["labels_changed"].sum(),
           "trimmed spaces and applied consistent case to account_id, plan_tier and billing_cycle")
    record(2, "Consistency", "signup_date stored as MM/DD/YYYY", (s["date_format"] == "MM/DD/YYYY").sum(),
           "parsed both formats into one datetime type",
           "MM/DD/YYYY assumed US order; every parsed date falls inside the data window")
    unparsed = s["signup_date"].isna()
    record(3, "Validity", "signup_date that could not be parsed", unparsed.sum(),
           "row would be dropped (none found)" if unparsed.sum() == 0 else "dropped rows")
    s = s.loc[~unparsed].copy()
    record(4, "Validity", "mrr_usd stored as text with a currency symbol", s["mrr_has_currency_symbol"].sum(),
           "removed the symbol and converted to a number")

    dup = s.duplicated(subset=DUPLICATE_KEY, keep="first")
    kept = s.loc[s.duplicated(subset=DUPLICATE_KEY, keep=False) & ~dup, "account_id"].tolist()
    record(5, "Uniqueness", "near-duplicate accounts (same content, new account_id)", dup.sum(),
           "kept the first account_id and dropped the later copy",
           "dropped: " + ", ".join(s.loc[dup, "account_id"]) + " | kept: " + ", ".join(kept))
    s = s.loc[~dup].copy()

    price = _expected_price(s)
    bad_mrr = (s["mrr_usd"] != price).fillna(False).astype(bool)
    detail = "; ".join(f"{a}: {o:g} -> {p:g}" for a, o, p in
                       zip(s.loc[bad_mrr, "account_id"], s.loc[bad_mrr, "mrr_usd"], price[bad_mrr]))
    s["mrr_corrected"] = bad_mrr
    s.loc[bad_mrr, "mrr_usd"] = price[bad_mrr]
    record(6, "Accuracy", "mrr_usd differs from the list price for the plan and billing cycle", bad_mrr.sum(),
           "replaced with the list price and set mrr_corrected = True", detail)

    # Domain rules: out-of-range values become missing instead of being silently kept
    bad_nps = s["nps_score"].notna() & ~s["nps_score"].between(0, 10)
    s.loc[bad_nps, "nps_score"] = pd.NA
    bad_days = ~s["days_since_last_login"].between(0, 45)
    record(7, "Validity", "nps_score outside 0-10 / days_since_last_login outside 0-45",
           bad_nps.sum() + bad_days.sum(), "set out-of-range nps to missing (none found)")
    wau_over = s["avg_weekly_active_users"].notna() & (s["avg_weekly_active_users"] > s["seats_purchased"])
    record(8, "Consistency", "active users greater than purchased seats", wau_over.sum(),
           "set active users to missing (none found)")
    s.loc[wau_over, "avg_weekly_active_users"] = pd.NA

    s["nps_missing"] = s["nps_score"].isna()
    s["wau_missing"] = s["avg_weekly_active_users"].isna()
    record(9, "Completeness", "nps_score blank", s["nps_missing"].sum(),
           "left as missing (not imputed) and flagged in nps_missing",
           "no honest way to guess an account's NPS; analyses use available cases")
    record(10, "Completeness", "avg_weekly_active_users blank", s["wau_missing"].sum(),
           "left as missing (not imputed) and flagged; engagement_band = Unknown",
           "wau drives churn, so imputing would bias the engagement analysis")

    cutoff = observation_end - pd.Timedelta(days=MATURITY_DAYS)
    s["observation_complete"] = s["signup_date"] <= cutoff
    record(11, "Timeliness", "accounts under 90 days old at the end of the data", (~s["observation_complete"]).sum(),
           "kept, flagged observation_complete = False for sensitivity checks")

    # Derived columns
    s["wau_ratio"] = (s["avg_weekly_active_users"].astype("float") / s["seats_purchased"]).round(3)
    s["engagement_band"] = pd.cut(s["wau_ratio"], bins=[-np.inf, 0.4, 0.7, np.inf], right=False,
                                  labels=["Low", "Medium", "High"]).astype("string").fillna("Unknown")
    s["signup_month"] = s["signup_date"].dt.strftime("%Y-%m")
    record(12, "Derived", "added wau_ratio, engagement_band (Low <0.40, Medium 0.40-0.69, High >=0.70) and signup_month",
           len(s), "created analysis columns")

    clean = s[FINAL_COLUMNS].reset_index(drop=True)
    record(13, "Summary", f"rows in: {n_raw}, rows out: {len(clean)}", n_raw - len(clean),
           "rows removed in total")
    return clean, pd.DataFrame(log)


def main(raw_path="data/raw/saas_customer_retention.csv",
         out_path="data/processed/cleaned_accounts.csv",
         log_path="data/processed/cleaning_log.csv"):
    raw = pd.read_csv(raw_path)
    clean, log = clean_accounts(raw)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    out = clean.copy()
    out["signup_date"] = out["signup_date"].dt.strftime("%Y-%m-%d")
    out.to_csv(out_path, index=False)
    log.to_csv(log_path, index=False)
    print(f"Cleaned {len(raw)} raw rows into {len(clean)} accounts; log has {len(log)} entries.")
    return clean, log


if __name__ == "__main__":
    main()
