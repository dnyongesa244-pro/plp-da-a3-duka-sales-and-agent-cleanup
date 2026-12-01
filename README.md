# PLP Data Analysis — Assignment 3: Duka Sales & Mobile Money Agent Cleanup

End-to-end exploratory analysis, spreadsheet verification, modular data-cleaning pipeline, and six-dimension data quality reporting across two datasets: **Duka Electronics** (Engagement 1) and **Mobile Money Agent Network** (Engagement 2).

## Repository Structure

```text
plp-da-a3-duka-sales-and-agent-cleanup/
├── README.md
├── requirements.txt
├── generate_data.py
├── duka_sales_exploration.ipynb
├── excel/
│   └── duka_branch_summary.xlsx
├── outputs/
│   ├── agent_transactions_clean.csv
│   └── premium_online_coast_capital.csv
├── cleaning_pipeline.py
└── agent_cleanup.ipynb
```

The three source CSVs (`duka_sales.csv`, `agents.csv`, and
`agent_transactions.csv`) are generated locally by `generate_data.py` and
excluded from version control. This keeps the repository reproducible without
committing generated raw data.

## Engagement 1: Duka Electronics (`duka_sales_exploration.ipynb`)

### Executive Summary

Duka Electronics recorded **1,000 orders** and **KES 71,792,500** in revenue from **2026-01-01** through **2026-06-29**. Nairobi led branch sales with **KES 26,106,100**, or **36.36%** of total revenue. Laptops generated **KES 41,535,000** across **639 units**, while Tablets led unit volume with **691 units**. April was the strongest month at **KES 13,518,300**, exceeding June's **KES 10,903,400** by **KES 2,614,900**. The **83** qualifying Premium online orders from Nairobi and Mombasa generated **KES 10,218,000**.

* **Dataset & Revenue:** `1,000` orders (`seed=2026`, `2026-01-01` to `2026-06-29`) generating **`71,792,500`** in total revenue.
* **Derived Features:** `revenue` (`quantity * unit_price`), `month`, `weekday`, `is_weekend`, and `price_band` (`Premium` for `unit_price >= 28000`, `Value` otherwise).
* **Key Findings:**
  * **Top & Bottom Months:** Best month is **`2026-04`** (`13,518,300` across `167` orders) and worst month is **`2026-06`** (`10,903,400` across `162` orders), a difference of **`2,614,900`** (**`23.98%`** higher in April vs. June; **`19.34%`** lower in June vs. April; **`21.41%`** symmetric).
  * **Branch Rankings:** Nairobi leads (`26,106,100`, `36.36%`), followed by Mombasa (`14,003,700`), Nakuru (`11,970,400`), Kisumu (`10,868,100`), and Eldoret (`8,844,200`).
  * **Filtered Segment Export:** **`83`** Premium online orders from Nairobi (`50` orders, `6,522,000`) and Mombasa (`33` orders, `3,696,000`) totaling **`10,218,000`**, exported to `outputs/premium_online_coast_capital.csv`.
  * **Spreadsheet Workbook:** `excel/duka_branch_summary.xlsx` reproduces branch rankings with `SUMIFS`, maps regions with `XLOOKUP`, provides a Branch × Channel PivotTable/matrix, and matches pandas totals (`71,792,500`).

## Engagement 2: Mobile Money Agent Network (`cleaning_pipeline.py` & `agent_cleanup.ipynb`)

* **Inputs:** `agent_transactions.csv` (`612` raw rows via `seed=44`) and `agents.csv` (`20` registered agents `AG001`–`AG020`).
* **Before and after:** The cleaning pipeline starts with **612** transaction rows and returns **600** unique transaction rows after removing **12** duplicate IDs.
* **Pipeline (`clean_agent_data(txns, agents)` in `cleaning_pipeline.py`):**
  1. **Uniqueness:** Drops **`12`** duplicate `txn_id` rows (`keep="first"`), leaving **`600`** unique transactions.
  2. **Consistency:** Standardises `txn_type` to `"Deposit"` (`373`) and `"Withdrawal"` (`227`) and parses `txn_date` (`YYYY-MM-DD` and `YYYY/MM/DD`) to `datetime64[ns]`.
  3. **Validity & Outliers:** Coerces `amount` to numeric (`float64`), flags **`40`** IQR outliers (upper fence **`5,465.62`** on the `580` deduplicated non-null rows) and **`5`** `250,000` transactions (`is_outlier`, `is_250k_anomaly`) without dropping rows.
  4. **Completeness:** Imputes **`20`** missing/non-numeric `amount` values using `txn_type` group medians (`1,803.50` Deposit / `1,750.50` Withdrawal) and records `amount_imputed`.
  5. **Accuracy & Join:** Left-joins `agents.csv`, flags **`7`** deduplicated rows with unknown `agent_id` (`AG099`, `unknown_agent_flag = True`), and labels missing counties as `"Unknown"`; those unknown-agent transactions total **`27,156.00`** in imputed/observed amounts.
* **Outputs & Reporting:** Produces county-by-`txn_type` summaries, a weekly transaction-value-by-county pivot table, a step-by-step cleaning `log`, and a six-dimension Data Quality Report including Kenya Data Protection Act (2019) privacy safeguards.

## Setup & How to Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Regenerate all source datasets** (run from the repository root):
   ```bash
   python generate_data.py
   ```

3. **Test the cleaning pipeline module:**
   ```bash
   python -c "import pandas as pd, cleaning_pipeline; df, log = cleaning_pipeline.clean_agent_data(pd.read_csv('agent_transactions.csv'), pd.read_csv('agents.csv')); print(df.shape, len(log))"
   ```

4. **Run either notebook from top to bottom** (repeat with the other filename):
   ```bash
   jupyter nbconvert --to notebook --execute --inplace duka_sales_exploration.ipynb
   jupyter nbconvert --to notebook --execute --inplace agent_cleanup.ipynb
   ```

   Or open each notebook in JupyterLab:
   ```bash
   jupyter lab duka_sales_exploration.ipynb agent_cleanup.ipynb
   ```
