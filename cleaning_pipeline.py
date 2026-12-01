"""Reusable data-cleaning pipeline for mobile money agent transactions."""

from __future__ import annotations

from typing import Any
import pandas as pd


def clean_agent_data(
    txns: pd.DataFrame, agents: pd.DataFrame
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Clean mobile money agent transactions and join with the agent register.

    Parameters
    ----------
    txns : pd.DataFrame
        Raw transaction records.
    agents : pd.DataFrame
        Agent register containing at least ``agent_id`` and ``county``.

    Returns
    -------
    tuple[pd.DataFrame, list[dict[str, Any]]]
        The cleaned, merged DataFrame and a step-by-step cleaning log.
    """
    log: list[dict[str, Any]] = []
    df = txns.copy()

    initial_rows = len(df)
    log.append(
        {
            "step": "load_input",
            "dimension": "Volume",
            "rows_before": initial_rows,
            "rows_after": len(df),
            "rows_affected": initial_rows,
            "details": f"Loaded {initial_rows} raw transaction rows and {len(agents)} agent rows.",
        }
    )

    # 1. Uniqueness: remove duplicate txn_id records, keeping first occurrence
    before_dedup = len(df)
    dup_txn_mask = df.duplicated(subset=["txn_id"], keep="first")
    dup_removed = int(dup_txn_mask.sum())
    df = df.loc[~dup_txn_mask].copy()
    log.append(
        {
            "step": "deduplicate_txn_id",
            "dimension": "Uniqueness",
            "rows_before": before_dedup,
            "rows_after": len(df),
            "rows_affected": dup_removed,
            "details": f"Removed {dup_removed} duplicate txn_id rows (keep='first').",
        }
    )

    # 2. Consistency: standardise txn_type to 'Deposit' or 'Withdrawal'
    valid_types = {"Deposit", "Withdrawal"}
    raw_type = df["txn_type"]
    std_type = raw_type.astype("string").str.strip().str.title()
    invalid_type_mask = std_type.isna() | (~std_type.isin(valid_types))
    invalid_type_count = int(invalid_type_mask.sum())
    changed_type_count = int(
        (raw_type.fillna("<NA>").astype(str) != std_type.fillna("<NA>").astype(str)).sum()
    )
    if invalid_type_count > 0:
        df = df.loc[~invalid_type_mask].copy()
        std_type = std_type.loc[~invalid_type_mask]
    df["txn_type"] = std_type.astype(str)
    log.append(
        {
            "step": "standardise_txn_type",
            "dimension": "Consistency",
            "rows_before": len(df) + invalid_type_count,
            "rows_after": len(df),
            "rows_affected": changed_type_count,
            "details": (
                f"Standardised {changed_type_count} txn_type strings to Deposit/Withdrawal; "
                f"dropped {invalid_type_count} missing/invalid rows."
            ),
        }
    )

    # 3. Validity & types: convert amount to numeric and txn_date to datetime
    raw_amount = df["amount"]
    amt_cleaned_str = (
        raw_amount.astype("string")
        .str.strip()
        .str.replace(",", "", regex=False)
        .str.replace(r"^(?:KES|KSH|USD|\$)\s*", "", regex=True, case=False)
    )
    amt_numeric = pd.to_numeric(amt_cleaned_str, errors="coerce")
    invalid_amount_count = int(amt_numeric.isna().sum())

    raw_date = df["txn_date"]
    slash_date_count = int(
        raw_date.astype("string").str.contains("/", regex=False).fillna(False).sum()
    )
    parsed_date = pd.to_datetime(
        raw_date.astype("string").str.strip(), format="mixed", errors="coerce"
    )
    nat_date_count = int(parsed_date.isna().sum())

    df["txn_date"] = parsed_date
    log.append(
        {
            "step": "convert_types",
            "dimension": "Validity",
            "rows_before": len(df),
            "rows_after": len(df),
            "rows_affected": invalid_amount_count + slash_date_count,
            "details": (
                f"Coerced amount to numeric ({invalid_amount_count} missing/non-numeric); "
                f"parsed txn_date to datetime ({slash_date_count} slash dates, {nat_date_count} NaT)."
            ),
        }
    )

    # 4. Completeness: impute missing/invalid amounts with group median by txn_type + flag
    missing_amt_mask = amt_numeric.isna()
    group_median = amt_numeric.groupby(df["txn_type"]).transform("median")
    overall_median = amt_numeric.median()
    fill_values = group_median.fillna(overall_median)

    df["amount_imputed"] = missing_amt_mask.astype(bool)
    df["amount"] = amt_numeric.where(~missing_amt_mask, other=fill_values)
    log.append(
        {
            "step": "impute_missing_amount",
            "dimension": "Completeness",
            "rows_before": len(df),
            "rows_after": len(df),
            "rows_affected": int(missing_amt_mask.sum()),
            "details": (
                f"Imputed {int(missing_amt_mask.sum())} missing/invalid amounts using "
                "txn_type median (fallback overall median); added amount_imputed."
            ),
        }
    )

    # 5. Validity / outlier flagging via 1.5 * IQR on observed non-null numeric amounts
    observed_amt = amt_numeric.dropna()
    if len(observed_amt) > 0:
        q1 = observed_amt.quantile(0.25)
        q3 = observed_amt.quantile(0.75)
        iqr = q3 - q1
        lower_fence = q1 - 1.5 * iqr
        upper_fence = q3 + 1.5 * iqr
        iqr_outlier_mask = amt_numeric.notna() & (
            (amt_numeric < lower_fence) | (amt_numeric > upper_fence)
        )
    else:
        iqr_outlier_mask = pd.Series(False, index=df.index)

    df["is_outlier"] = iqr_outlier_mask.astype(bool)
    df["is_250k_anomaly"] = (df["amount"] == 250000).astype(bool)
    log.append(
        {
            "step": "flag_outliers_iqr",
            "dimension": "Validity",
            "rows_before": len(df),
            "rows_after": len(df),
            "rows_affected": int(iqr_outlier_mask.sum()),
            "details": (
                f"Flagged {int(iqr_outlier_mask.sum())} IQR outliers and "
                f"{int(df['is_250k_anomaly'].sum())} KES 250,000 rows without dropping."
            ),
        }
    )

    # 6. Accuracy & relational join: flag unknown agent_id and left-join agent register
    valid_agent_ids = set(agents["agent_id"].dropna())
    unknown_agent_mask = ~df["agent_id"].isin(valid_agent_ids)
    df["unknown_agent_flag"] = unknown_agent_mask.astype(bool)

    before_merge = len(df)
    df = df.merge(agents, on="agent_id", how="left", validate="many_to_one")
    if "county" not in df.columns:
        df["county"] = "Unknown"
    else:
        df["county"] = df["county"].fillna("Unknown").astype(str)

    log.append(
        {
            "step": "merge_agents",
            "dimension": "Accuracy",
            "rows_before": before_merge,
            "rows_after": len(df),
            "rows_affected": int(unknown_agent_mask.sum()),
            "details": (
                f"Left-joined agents register; flagged {int(unknown_agent_mask.sum())} rows "
                "with unknown agent_id and set missing county to 'Unknown'."
            ),
        }
    )

    df = df.reset_index(drop=True)
    return df, log