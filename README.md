# ⚡ European Energy Data Platform
### OPSD → Postgres DW → Power BI → Databricks → Azure

End-to-end data engineering + analytics project using **real European electricity load data (OPSD)**, built as:

- **Raw ingestion** → **clean + feature engineering** → **star schema in PostgreSQL**
- **SQL analysis queries** (window functions, aggregations)
- **Power BI dashboard**
- **PySpark implementation in Databricks (Community Edition)**
- **Azure ADLS Gen2 + Azure Databricks deployment guide** (with real ADLS provisioning + bronze upload executed)

---

## ✅ What This Project Does (Plain Words)

1. We start with **hourly electricity load** for multiple European countries from **Open Power System Data (OPSD)**.
2. We convert hourly **MW** into **daily energy consumption (GWh/day)**.
3. We clean and enrich the dataset (time features, moving averages, YoY growth).
4. We load it into a **PostgreSQL data warehouse** (fact + dimension tables).
5. We run **SQL analytics** and export clean datasets for **Power BI**.
6. We implement similar analytics using **PySpark** on **Databricks**.
7. We document (and partially execute) a cloud setup on **Azure** (ADLS + Databricks).

---

## 📌 Dataset

### Source
- **Open Power System Data (OPSD) – Time Series**
- File used: `time_series_60min_singleindex.csv` (hourly data)
- Browse releases: https://data.open-power-system-data.org/time_series/

### What It Contains
- One row per hour (UTC timestamp)
- Many columns like `<COUNTRY>_load_actual_...` (MW)
- We convert MW → daily GWh:
  - Hourly energy (MWh) = MW × 1 hour
  - Daily energy (GWh) = sum(MWh per day) / 1000

### Final Dataset Grain
| Attribute | Value |
|-----------|-------|
| Granularity | Daily per country |
| Date range | 2015-01-01 → 2020-09-30 |
| Countries | Austria, Belgium, France, Germany, Italy, Netherlands, Poland, Portugal, Spain, Sweden |

---

## 🏗️ Architecture (Local)

```
OPSD hourly CSV
      ↓  (adapter)
data/raw/energy.csv  (daily GWh)
      ↓
scripts/ingestion.py
      ↓
scripts/transformation.py  →  Parquet + monthly/yearly aggregates
      ↓
scripts/load.py  →  PostgreSQL star schema
      ↓
sql/analysis.sql  (analytics queries)
      ↓
scripts/export_for_powerbi.py  →  dashboard/energy_data.xlsx
      ↓
Power BI dashboard (.pbix)
```

---

## 📁 Project Structure

```
energy-data-project/
├── data/
│   ├── raw/
│   │   ├── time_series_60min_singleindex.csv   ← OPSD hourly input
│   │   └── energy.csv                          ← daily output for pipeline
│   └── processed/
│       ├── energy_clean.parquet
│       ├── energy_clean.csv
│       ├── energy_monthly.parquet
│       └── energy_yearly.parquet
│
├── scripts/
│   ├── prepare_opsd_energy.py     ← OPSD hourly → daily GWh
│   ├── ingestion.py
│   ├── transformation.py
│   ├── load.py                    ← loads into Postgres DW
│   └── export_for_powerbi.py
│
├── sql/
│   ├── schema.sql
│   └── analysis.sql
│
├── dashboard/
│   ├── energy_data.xlsx
│   ├── energy_data.csv
│   └── energy_dashboard.pbix      ← Power BI file
│
├── spark/
│   ├── 01_energy_pyspark.py       ← Databricks CE export
│   └── README_SPARK.md
│
├── azure/
│   ├── AZURE_SETUP.md             ← cloud deployment guide
│   ├── cli/                       ← optional scripts
│   └── databricks/
│       ├── notebooks/             ← bronze→silver→gold notebooks
│       └── jobs/energy_workflow_job.json
│
├── reports/
│   ├── screenshots/
│   └── *.csv                      ← exported analysis results
│
├── .env.example
├── requirements.txt
└── README.md
```

---

## 🧰 Prerequisites (Windows)

- Python 3.10+ (tested with Python 3.11)
- PostgreSQL installed + pgAdmin (or equivalent)
- Power BI Desktop (Windows)
- *(Optional)* Databricks Community Edition account
- *(Optional)* Azure account (for cloud provisioning/docs)

---

## ✅ Local Setup

### Step 0 — Open the Project After Restart
```bat
cd /d D:\project\energy-data-project
```

### Step 1 — Create + Activate Virtual Environment
```bat
python -m venv venv
venv\Scripts\activate
```

### Step 2 — Install Dependencies
```bat
pip install -r requirements.txt
```
If you don't have `requirements.txt` yet, install minimum packages:
```bat
pip install pandas numpy sqlalchemy psycopg2-binary python-dotenv pyarrow openpyxl sqlparse
```

---

## 📥 Step A — Get OPSD Hourly Data (Input)

Download from the OPSD time series portal:
https://data.open-power-system-data.org/time_series/

Place the file at the exact path expected by the adapter script:
```
data/raw/time_series_60min_singleindex.csv
```

---

## 🔄 Step B — Convert OPSD Hourly → Daily `energy.csv`
```bat
python scripts/prepare_opsd_energy.py
```
**Output:** `data/raw/energy.csv`

This file is the standardized raw input for the rest of the pipeline.

---

## 🔎 Step C — Ingestion (Basic Profiling)
```bat
python scripts/ingestion.py
```
This prints: rows, columns, nulls, countries, and date range.

---

## 🧼 Step D — Transformation (Clean + Features + Aggregations)
```bat
python scripts/transformation.py
```
**Outputs:**
- `data/processed/energy_clean.parquet`
- `data/processed/energy_clean.csv`
- `data/processed/energy_monthly.parquet`
- `data/processed/energy_yearly.parquet`

**Engineered features include:**
- year / month / quarter / week / day + season
- per-capita metric
- 7-day and 30-day moving averages
- YoY growth (`shift(365)`)

---

## 🗄️ Step E — PostgreSQL Data Warehouse

### E1) Create Database (One Time)
Via pgAdmin or psql — database name: `energy_db`

### E2) Create `.env` File
Create `.env` in the project root (do **NOT** commit it):
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=energy_db
DB_USER=postgres
DB_PASSWORD=your_password
```

### E3) Load Schema + Data into Postgres
```bat
python scripts/load.py
```
This executes `sql/schema.sql`, loads dim tables + fact table, loads agg tables, and prints row counts.

---

## 🧠 Step F — SQL Analysis (pgAdmin)

1. Open pgAdmin → `energy_db` → Query Tool
2. Open `sql/analysis.sql`
3. Run queries one-by-one (recommended) or run the full file

> **Note:** Dataset range is 2015–2020. If any queries reference 2023, change the filter to 2020.

Export results to: `reports/*.csv`

---

## 📊 Step G — Power BI Export + Dashboard

### G1) Export Power BI-Friendly Dataset
```bat
python scripts/export_for_powerbi.py
```
**Outputs:** `dashboard/energy_data.xlsx` and `dashboard/energy_data.csv`

### G2) Build Dashboard in Power BI Desktop

1. Power BI Desktop → **Get Data → Excel**
2. Select `dashboard/energy_data.xlsx` → Load `Main_Data`

**Recommended visuals:**
| Visual | Fields |
|--------|--------|
| Slicers | `country_name`, `year`, `season`, *(optional)* `date` |
| Line chart | `date` vs `Total Consumption` |
| Bar chart | `country_name` vs `Total Consumption` |
| Donut chart | `region` vs `Total Consumption` |
| KPI cards | Total, Avg, Countries count |

Save as: `dashboard/energy_dashboard.pbix`

---

## ⚡ PySpark (Databricks Community Edition)

PySpark analysis was implemented in Databricks CE using Unity Catalog Volumes:
- Uploaded `energy_clean.parquet`
- Ran `groupBy` aggregations + window function MA7
- Wrote Delta and queried it directly (due to UC table creation restrictions)
- Exported results CSV to Volume

**Artifacts:**
- `spark/01_energy_pyspark.py`
- `spark/README_SPARK.md`
- Screenshots under `reports/screenshots/`

---

## ☁️ Azure + Azure Databricks (Cloud)

### What Was Executed for Real
- ADLS Gen2 storage account created (HNS enabled)
- Containers created: `bronze` / `silver` / `gold`
- Uploaded `energy.csv` to `bronze`

### What Is Documented + Ready to Run
| Resource | Path |
|----------|------|
| Full guide | `azure/AZURE_SETUP.md` |
| Bronze → Silver notebook | `azure/databricks/notebooks/01_bronze_to_silver.py` |
| Silver → Gold notebook | `azure/databricks/notebooks/02_silver_to_gold.py` |
| Orchestration job JSON | `azure/databricks/jobs/energy_workflow_job.json` |

Screenshots stored under: `reports/screenshots/azure_*`

---

## 🔁 How to Rerun Everything (After Restart)

From the project root:
```bat
venv\Scripts\activate
python scripts/prepare_opsd_energy.py
python scripts/ingestion.py
python scripts/transformation.py
python scripts/load.py
python scripts/export_for_powerbi.py
```
> If Postgres credentials change, update `.env`.

---

## 🧯 Troubleshooting

**Power BI shows date as numbers (e.g., 43800)**
> Date column imported as numeric (Excel serial). Fix in Power Query:
> Transform data → select `date` → Data type = **Date**
> Or use the CSV export instead of Excel.

**`psql` not recognized**
> Use pgAdmin Query Tool, or install PostgreSQL "Command Line Tools", or run `psql` by its full path.

**Postgres connection fails due to special characters in password**
> `load.py` uses `connect_args` (safe). Ensure `.env` is correct.

---

## ✅ Final Deliverables Checklist

- [x] Postgres DW built (`fact_energy`, `dim_*`, `agg_*`)
- [x] `sql/analysis.sql` executed + results saved to `reports/`
- [x] Power BI dashboard saved: `dashboard/energy_dashboard.pbix`
- [x] Databricks CE PySpark notebook exported: `spark/01_energy_pyspark.py`
- [x] Azure guide + notebooks + job JSON committed under `azure/`

---

## 📌 Notes / Limitations

- OPSD time series coverage depends on the release version downloaded.
- We treat load as "total load" (not sector-split).
- YoY growth uses a simple daily shift of 365 days (approximate; suitable for interview demos).

---

## Screenshots

### Local Pipeline
- ![Ingestion](reports/screenshots/01_local_pipeline/01_ingestion_report.png)
- ![Transformation](reports/screenshots/01_local_pipeline/02_transformation_complete.png)

### PostgreSQL & SQL Analysis
- ![Schema](reports\screenshots\02_03_postgres_&_sql_analysis/01_postgre_schema_for_dashboard.png)
- ![Query](reports\screenshots\02_03_postgres_&_sql_analysis/02_query_avg_per_capita.png)
- ![view table](reports\screenshots\02_03_postgres_&_sql_analysis/03_view_full_table.png)

### Power BI
- ![Dashboard](reports/screenshots/04_powerbi/power_BI_Dashboard.png)

### Databricks CE (PySpark + Delta)
- ![clean parquet](reports/screenshots/05_databricks_ce/01_ce_clean_parquet.png)
- ![schema preview](reports/screenshots/05_databricks_ce/02_ce_schema_preview.png)
- ![Country totals](reports/screenshots/05_databricks_ce/03_ce_country_total.png)
- ![delta written](reports/screenshots/05_databricks_ce/04_ce_delta_written.png)
- ![Export csv listing](reports/screenshots/05_databricks_ce/05_ce_export_csv_listing.png)

### Azure (ADLS + Databricks workspace)
- ![ADLS HNS](reports/screenshots/06_azure/01_adls_hns_enabled.png)
- ![Containers](reports/screenshots/06_azure/02_adls_containers.png)
- ![Bronze upload](reports/screenshots/06_azure/03_bronze_energy_csv.png)
- ![Workspace](reports/screenshots/06_azure/04_workspace_view.png)
- ![Cluster](reports/screenshots/06_azure/05_azure_databricks_compute.png)

## 👤 Author / Contact

Sujithkumar Chettiar || github.com/sujithkumar-datascientist
