import os
import pandas as pd
import numpy as np

INPUT_PATH = "data/raw/time_series_60min_singleindex.csv"
OUTPUT_PATH = "data/raw/energy.csv"

# Countries you used earlier
COUNTRIES = {
    "Italy": "IT",
    "Germany": "DE",
    "France": "FR",
    "Spain": "ES",
    "Poland": "PL",
    "Netherlands": "NL",
    "Belgium": "BE",
    "Austria": "AT",
    "Sweden": "SE",
    "Portugal": "PT",
}

# Optional: static population (OPSD doesn’t provide it reliably)
POP_MILLIONS = {
    "Italy": 59.0, "Germany": 83.0, "France": 68.0, "Spain": 48.0, "Poland": 38.0,
    "Netherlands": 17.8, "Belgium": 11.7, "Austria": 9.1, "Sweden": 10.6, "Portugal": 10.3
}

def pick_load_column(columns, code):
    """
    OPSD columns often look like:
      DE_load_actual_entsoe_transparency
    We’ll prefer entsoe_transparency if present, else any load_actual column.
    """
    preferred = f"{code}_load_actual_entsoe_transparency"
    if preferred in columns:
        return preferred

    # fallback: any load_actual column for that country code
    candidates = [c for c in columns if c.startswith(f"{code}_") and "load_actual" in c]
    if candidates:
        # choose the shortest/most canonical-looking one
        candidates = sorted(candidates, key=len)
        return candidates[0]

    return None

def main():
    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(f"Missing file: {INPUT_PATH}")

    os.makedirs("data/raw", exist_ok=True)

    # Read only the header first to find the right columns
    header = pd.read_csv(INPUT_PATH, nrows=0)
    cols = header.columns.tolist()

    if "utc_timestamp" not in cols:
        raise ValueError("Expected 'utc_timestamp' column not found. Check the OPSD file format.")

    # Decide which columns to load
    load_cols = {}
    for country, code in COUNTRIES.items():
        col = pick_load_column(cols, code)
        if not col:
            print(f"⚠️ No load_actual column found for {country} ({code}). Skipping.")
            continue
        load_cols[country] = col

    if not load_cols:
        raise ValueError("No usable load columns found. Inspect columns that contain 'load'.")

    usecols = ["utc_timestamp"] + list(load_cols.values())
    df = pd.read_csv(INPUT_PATH, usecols=usecols)

    # Parse time
    df["utc_timestamp"] = pd.to_datetime(df["utc_timestamp"], utc=True)
    df = df.set_index("utc_timestamp").sort_index()

    rows = []
    for country, col in load_cols.items():
        ts_mw = pd.to_numeric(df[col], errors="coerce")

        # hourly MW -> daily GWh:
        # energy per hour = MW * 1h = MWh; daily GWh = sum(MWh)/1000
        daily_gwh = ts_mw.resample("D").sum(min_count=1) / 1000.0

        out = pd.DataFrame({
            "date": daily_gwh.index.date,
            "country": country,
            "consumption_gwh": np.round(daily_gwh.values, 2),
            "population_millions": POP_MILLIONS.get(country, np.nan),
            "sector": "TotalLoad"
        }).dropna(subset=["consumption_gwh"])

        rows.append(out)
        print(f"✅ {country}: {len(out)} daily rows from column '{col}'")

    energy = pd.concat(rows, ignore_index=True)
    energy["date"] = pd.to_datetime(energy["date"])
    energy = energy.sort_values(["country", "date"]).drop_duplicates()

    energy.to_csv(OUTPUT_PATH, index=False)
    print(f"\n✅ Wrote {OUTPUT_PATH}")
    print("Date range:", energy["date"].min(), "→", energy["date"].max())
    print(energy.head())

if __name__ == "__main__":
    main()