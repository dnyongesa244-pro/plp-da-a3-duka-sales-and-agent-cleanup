# PLP Data Analysis — Assignment 3: Duka Sales & Mobile Money Agent Cleanup

End-to-end exploratory analysis, spreadsheet verification, modular data-cleaning pipeline, and six-dimension data quality reporting across two datasets: **Duka Electronics** (Engagement 1) and **Mobile Money Agent Network** (Engagement 2).

## Repository Structure

```text
plp-da-a3-duka-sales-and-agent-cleanup/
├── README.md
├── requirements.txt
├── duka_sales.csv
├── duka_sales_exploration.ipynb
├── excel/
│   └── duka_branch_summary.xlsx
├── outputs/
│   └── premium_online_coast_capital.csv
├── agents.csv
├── agent_transactions.csv
├── cleaning_pipeline.py
└── agent_cleanup.ipynb
```

## Engagement 1: Duka Electronics (`duka_sales_exploration.ipynb`)

* **Dataset & Revenue:** `1,000` orders (`seed=2026`, `2026-01-01` to `2026-06-29`) generating **`71,792,500`** in total revenue.
* **Derived Features:** `revenue` (`quantity * unit_price`), `month`, `weekday`, `is_weekend`, and `price_band` (`Premium` for `unit_price >= 28000`, `Value` otherwise).
* **Key Findings:**
  * **Top & Bottom Months:** Best month is **`2026-04`** (`13,518,300` across `167` orders) and worst month is **`2026-06`** (`10,903,400` across `162` orders), a difference of **`2,614,900`** (**`23.98%`** higher in April vs. June; **`19.34%`** lower in June vs. April; **`21.41%`** symmetric).
  * **Branch Rankings:** Nairobi leads (`26,106,100`, `36.36%`), followed by Mombasa (`14,003,700`), Nakuru (`11,970,400`), Kisumu (`10,868,100`), and Eldoret (`8,844,200`).
  * **Filtered Segment Export:** **`83`** Premium online orders from Nairobi (`50` orders, `6,522,000`) and Mombasa (`33` orders, `3,696,000`) totaling **`10,218,000`**, exported to `outputs/premium_online_coast_capital.csv`.
  * **Spreadsheet Workbook:** `excel/duka_branch_summary.xlsx` reproduces branch rankings with `SUMIFS`, maps regions with `XLOOKUP`, provides a Branch × Channel PivotTable/matrix, and matches pandas totals (`71,792,500`).

## Engagement 2: Mobile Money Agent Network (`cleaning_pipeline.py` & `agent_cleanup.ipynb`)

* **Inputs:** `agent_transactions.csv` (`612` raw rows via `seed=44`) and `agents.csv` (`20` registered agents `AG001`–`AG020`).
* **Pipeline (`clean_agent_data(txns, agents)` in `cleaning_pipeline.py`):**
  1. **Uniqueness:** Drops **`12`** duplicate `txn_id` rows (`keep="first"`), leaving **`600`** unique transactions.
  2. **Consistency:** Standardises `txn_type` to `"Deposit"` (`373`) and `"Withdrawal"` (`227`) and parses `txn_date` (`YYYY-MM-DD` and `YYYY/MM/DD`) to `datetime64[ns]`.
  3. **Validity & Outliers:** Coerces `amount` to numeric (`float64`), flags **`40`** IQR outliers (`1.5 × IQR` above `6,084.50` on the `580` deduplicated non-null rows) and **`5`** `250,000` transactions (`is_outlier_iqr`, `is_250k_anomaly`) without dropping rows.
  4. **Completeness:** Imputes **`20`** missing/non-numeric `amount` values using `txn_type` group medians (`1,803.50` Deposit / `1,750.50` Withdrawal) and records `amount_imputed_flag`.
  5. **Accuracy & Join:** Left-joins `agents.csv`, flags **`7`** deduplicated rows with unknown `agent_id` (`AG099`, `unknown_agent_flag = True`), and labels missing counties as `"Unknown"` (`2,688,596.00` total cleaned transaction value across all `600` rows).
* **Outputs & Reporting:** Produces county-by-`txn_type` summaries, a weekly transaction-value-by-county pivot table, a step-by-step cleaning `log`, and a six-dimension Data Quality Report including Kenya Data Protection Act (2019) privacy safeguards.

## Setup & How to Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Test the cleaning pipeline module:**
   ```bash
   python -c "import pandas as pd, cleaning_pipeline; df, log = cleaning_pipeline.clean_agent_data(pd.read_csv('agent_transactions.csv'), pd.read_csv('agents.csv')); print(df.shape, len(log))"
   ```

3. **Launch JupyterLab to inspect and run both notebooks:**
   ```bash
   jupyter lab
   ```