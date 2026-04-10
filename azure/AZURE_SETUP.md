# ☁️ Azure + Azure Databricks Deployment Guide (ADLS Gen2 Bronze/Silver/Gold)

This document describes how the project would be deployed to Azure using:

- **Azure Data Lake Storage Gen2 (ADLS)** for Bronze/Silver/Gold storage layers
- **Azure Databricks** for Spark/Delta processing
- **Databricks Workflows (Jobs)** for orchestration

It also records what was **actually executed** during this project (ADLS provision + file upload), and provides the notebook/job artifacts stored in this repo.

---

## 1) What was executed (completed)

### 1.1 Azure resources created
- Resource Group: `rg-energy-data`
- Storage Account (ADLS Gen2 / HNS enabled): `energydatalake83921`
- Containers created: `bronze`, `silver`, `gold`
- Bronze file uploaded: `bronze/energy/energy.csv`

### 1.2 Commands executed (no secrets)
> Notes:
> - These are the same commands used during implementation.
> - Do **not** paste keys into documentation. Use Key Vault / Databricks secrets.

```bash
# Create resource group
az group create --name rg-energy-data --location westeurope

# Create storage account (ADLS Gen2: HNS enabled)
# (older flag --hierarchical-namespace is deprecated; prefer --hns true)
az storage account create \
  --name energydatalake83921 \
  --resource-group rg-energy-data \
  --location westeurope \
  --sku Standard_LRS \
  --kind StorageV2 \
  --hns true

# Verify HNS enabled (should return true)
az storage account show \
  --name energydatalake83921 \
  --resource-group rg-energy-data \
  --query isHnsEnabled -o tsv

# Create containers (bronze/silver/gold)
az storage container create --name bronze --account-name energydatalake83921 --account-key <STORAGE_KEY>
az storage container create --name silver --account-name energydatalake83921 --account-key <STORAGE_KEY>
az storage container create --name gold   --account-name energydatalake83921 --account-key <STORAGE_KEY>

# Upload raw CSV to Bronze
az storage blob upload \
  --account-name energydatalake83921 \
  --account-key <STORAGE_KEY> \
  --container-name bronze \
  --name energy/energy.csv \
  --file data/raw/energy.csv \
  --overwrite true

# Verify uploaded blob exists
az storage blob list \
  --account-name energydatalake83921 \
  --account-key <STORAGE_KEY> \
  --container-name bronze \
  --prefix energy/ \
  -o table

#### 1.3 Evidence (screenshots)
Saved under reports/screenshots/ (names may vary depending on local export):

azure_adls_overview.png — Storage account overview (HNS enabled)
azure_adls_containers.png — Containers list (bronze/silver/gold)
azure_bronze_blob_uploaded.png — Blob list showing energy/energy.csv
azure_databricks_overview.png — Azure Databricks workspace overview (Azure Portal)
azure_databricks_workspace.png — Launched Databricks workspace home
azure_databricks_cluster_create.png — Cluster creation page

### 2) Azure Databricks workspace creation (Portal steps)
2.1 Create workspace
Azure Portal → Create a resource → Azure Databricks:

Resource group: rg-energy-data
Workspace name: dbw-energy-data
Region: West Europe
Pricing tier: Standard
After deployment:
Open the workspace resource in Azure Portal
Click Launch Workspace

2.2 Cluster configuration (cost controlled)
Databricks Workspace → Compute → Create cluster:

Recommended:
Cluster name: energy-cluster
Auto-termination: 10–30 minutes
Smallest available node type
Workers: 1 (or single-node if available)
Runtime: LTS runtime (e.g., 13.x LTS or latest available)

### 3) Secrets + ADLS access (design)
Databricks needs credentials to access ADLS. For a demo deployment the simplest is Storage Account Key, but it should be stored in Databricks Secrets.

3.1 Secret scope and key
Secret scope: energy-scope
Secret key name: adls-key
Secret value: the storage account access key (do not hardcode in notebooks)

3.2 Spark configuration snippet (used in notebooks)
{} Python
- storage = "energydatalake83921"
- key = dbutils.secrets.get(scope="energy-scope", key="adls-key")
- spark.conf.set(f"fs.azure.account.key.{storage}.dfs.core.windows.net", key)

### 4) Cloud pipeline notebooks (Bronze → Silver → Gold)
This repo includes two Databricks notebook source files (ready to import into Azure Databricks):
azure/databricks/notebooks/01_bronze_to_silver.py
azure/databricks/notebooks/02_silver_to_gold.py

4.1 ADLS paths (used only inside Databricks/Spark)
These are not Windows commands. They are Spark filesystem URIs.

{} Bronze input
text
abfss://bronze@energydatalake83921.dfs.core.windows.net/energy/energy.csv

{}Silver Delta output
text
abfss://silver@energydatalake83921.dfs.core.windows.net/delta/energy_clean

{}Gold Delta outputs
text
abfss://gold@energydatalake83921.dfs.core.windows.net/delta/energy_monthly
abfss://gold@energydatalake83921.dfs.core.windows.net/delta/energy_yearly

4.2 Notebook 1: Bronze → Silver
Purpose: Read raw CSV from Bronze, clean/standardize columns, add time fields, write Delta partitioned by (year, country) into Silver.

Repo file:
azure/databricks/notebooks/01_bronze_to_silver.py
Expected outcome in ADLS:
silver/delta/energy_clean/ (Delta table directory containing _delta_log/)

4.3 Notebook 2: Silver → Gold
Purpose: Read the Silver Delta table, create curated aggregations (monthly + yearly), write to Gold as Delta.
Repo file:
azure/databricks/notebooks/02_silver_to_gold.py
Expected outcomes in ADLS:
gold/delta/energy_monthly/
gold/delta/energy_yearly/


### 5) Orchestration (Databricks Workflows / Jobs)
This repo contains a Databricks job definition JSON:
azure/databricks/jobs/energy_workflow_job.json

It defines a two-task workflow:
bronze_to_silver runs Notebook 1
silver_to_gold depends on task 1 and runs Notebook 2

How to use (in Azure Databricks):
Workflows → Jobs → Create Job
Add tasks pointing to the imported notebooks
Configure a job cluster (auto-termination enabled)
(Optional) schedule daily/weekly

### 6) Verification steps (post-run checks)
These checks confirm the pipeline worked after executing notebooks in Azure Databricks.

6.1 Verify Silver Delta exists (ADLS)
Azure Portal → Storage account → Containers → silver → browse:
You should see a folder structure like:
delta/energy_clean/
_delta_log/ ✅ (this confirms it’s Delta)
year=.../country=.../part-...parquet

You can also verify with Azure CLI (conceptually):
{}Bash
az storage blob list \
  --account-name energydatalake83921 \
  --account-key <STORAGE_KEY> \
  --container-name silver \
  --prefix delta/energy_clean/ \
  -o table


6.2 Verify Gold outputs exist (ADLS)
In gold container, look for:
delta/energy_monthly/ (with _delta_log/)
delta/energy_yearly/ (with _delta_log/)

CLI check (conceptual):
{}Bash
az storage blob list \
  --account-name energydatalake83921 \
  --account-key <STORAGE_KEY> \
  --container-name gold \
  --prefix delta/energy_monthly/ \
  -o table

az storage blob list \
  --account-name energydatalake83921 \
  --account-key <STORAGE_KEY> \
  --container-name gold \
  --prefix delta/energy_yearly/ \
  -o table


6.3 Verify from Databricks (Spark read)
In a Databricks notebook:
{}Python
storage = "energydatalake83921"
key = dbutils.secrets.get(scope="energy-scope", key="adls-key")
spark.conf.set(f"fs.azure.account.key.{storage}.dfs.core.windows.net", key)

silver_delta_path = f"abfss://silver@{storage}.dfs.core.windows.net/delta/energy_clean"
df = spark.read.format("delta").load(silver_delta_path)

print(df.count())
display(df.limit(10))

### 7) Notes / Best Practices
Do not hardcode keys. Use secrets.
Enable cluster auto-termination to control cost.
Use Delta Lake for ACID + efficient reads.
Use Bronze/Silver/Gold folders to keep data lifecycle clear.
Consider Managed Identity / Service Principal for enterprise deployments.


