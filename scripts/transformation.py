import os
import pandas as pd
import numpy as np

class DataTransformation:
    def __init__(self, input_path: str, output_path: str):
        self.input_path = input_path
        self.output_path = output_path
        self.df = None

    def load_data(self):
        if not os.path.exists(self.input_path):
            raise FileNotFoundError(f"Missing file: {self.input_path}")

        print("📥 Loading raw data...")
        self.df = pd.read_csv(self.input_path)
        print(f"✅ Loaded {len(self.df):,} rows")

    def clean_data(self):
        print("\n🧹 Cleaning data...")

        initial_rows = len(self.df)

        # Date parsing
        self.df["date"] = pd.to_datetime(self.df["date"], errors="coerce")

        # Drop rows with invalid date
        self.df = self.df.dropna(subset=["date"])

        # Ensure numeric
        self.df["consumption_gwh"] = pd.to_numeric(self.df["consumption_gwh"], errors="coerce")
        self.df["population_millions"] = pd.to_numeric(self.df.get("population_millions"), errors="coerce")

        # Remove duplicates
        self.df = self.df.drop_duplicates()

        # Sort before fill
        self.df = self.df.sort_values(["country", "date"])

        # Fill missing consumption per country
        before = int(self.df["consumption_gwh"].isna().sum())
        self.df["consumption_gwh"] = self.df.groupby("country")["consumption_gwh"].ffill().bfill()
        self.df = self.df.dropna(subset=["consumption_gwh"])
        after = int(self.df["consumption_gwh"].isna().sum())

        print(f"   Missing consumption before: {before}")
        print(f"   Missing consumption after:  {after}")
        print(f"   Removed {initial_rows - len(self.df):,} rows")

        # Default sector if missing
        if "sector" not in self.df.columns:
            self.df["sector"] = "TotalLoad"
        self.df["sector"] = self.df["sector"].fillna("TotalLoad")

    def get_season(self, month: int) -> str:
        if month in [12, 1, 2]:
            return "Winter"
        if month in [3, 4, 5]:
            return "Spring"
        if month in [6, 7, 8]:
            return "Summer"
        return "Fall"

    def feature_engineering(self):
        print("\n⚙️ Engineering features...")

        d = self.df["date"]
        self.df["year"] = d.dt.year
        self.df["month"] = d.dt.month
        self.df["quarter"] = d.dt.quarter
        self.df["day_of_week"] = d.dt.dayofweek
        self.df["week_of_year"] = d.dt.isocalendar().week.astype(int)
        self.df["season"] = self.df["month"].apply(self.get_season)

        # Per capita
        self.df["consumption_per_capita"] = self.df["consumption_gwh"] / self.df["population_millions"]

        # Moving averages (daily)
        self.df = self.df.sort_values(["country", "date"])
        self.df["consumption_ma_7"] = (
            self.df.groupby("country")["consumption_gwh"]
            .transform(lambda x: x.rolling(window=7, min_periods=1).mean())
        )
        self.df["consumption_ma_30"] = (
            self.df.groupby("country")["consumption_gwh"]
            .transform(lambda x: x.rolling(window=30, min_periods=1).mean())
        )

        # YoY growth: compare with ~365 days earlier (simple daily approximation)
        prev = self.df.groupby("country")["consumption_gwh"].shift(365)
        self.df["yoy_growth"] = (self.df["consumption_gwh"] / prev - 1.0) * 100

        print(f"   Final columns: {len(self.df.columns)}")

    def create_aggregations(self):
        print("\n📊 Creating aggregations...")
        os.makedirs("data/processed", exist_ok=True)

        monthly = (
            self.df.groupby(["country", "year", "month"], as_index=False)
            .agg(
                total_consumption=("consumption_gwh", "sum"),
                avg_consumption=("consumption_gwh", "mean"),
                min_consumption=("consumption_gwh", "min"),
                max_consumption=("consumption_gwh", "max"),
                avg_per_capita=("consumption_per_capita", "mean"),
            )
        )
        monthly.to_parquet("data/processed/energy_monthly.parquet", index=False)
        print(f"   ✅ Saved monthly: {len(monthly):,} rows")

        yearly = (
            self.df.groupby(["country", "year"], as_index=False)
            .agg(
                total_consumption=("consumption_gwh", "sum"),
                avg_consumption=("consumption_gwh", "mean"),
                avg_per_capita=("consumption_per_capita", "mean"),
                avg_yoy_growth=("yoy_growth", "mean"),
            )
        )
        yearly.to_parquet("data/processed/energy_yearly.parquet", index=False)
        print(f"   ✅ Saved yearly: {len(yearly):,} rows")

    def save_data(self):
        print("\n💾 Saving cleaned data...")
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)

        self.df.to_parquet(self.output_path, index=False)
        csv_path = self.output_path.replace(".parquet", ".csv")
        self.df.to_csv(csv_path, index=False)

        print(f"   ✅ Parquet: {self.output_path}")
        print(f"   ✅ CSV:    {csv_path}")
        print(f"📊 Final dataset: {len(self.df):,} rows × {len(self.df.columns)} columns")

    def run_pipeline(self):
        print("=" * 60)
        print("🚀 STARTING DATA TRANSFORMATION PIPELINE")
        print("=" * 60)

        self.load_data()
        self.clean_data()
        self.feature_engineering()
        self.create_aggregations()
        self.save_data()

        print("=" * 60)
        print("✅ TRANSFORMATION COMPLETE!")
        print("=" * 60)
        return self.df


if __name__ == "__main__":
    transformer = DataTransformation(
        input_path="data/raw/energy.csv",
        output_path="data/processed/energy_clean.parquet",
    )
    df = transformer.run_pipeline()
    print(df.head())