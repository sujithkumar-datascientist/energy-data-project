import pandas as pd
import os

class DataIngestion:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.df = None

    def load_data(self):
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"Missing file: {self.file_path}")

        print("📥 Loading data...")
        self.df = pd.read_csv(self.file_path)

        # try parse date for inspection
        if "date" in self.df.columns:
            self.df["date"] = pd.to_datetime(self.df["date"], errors="coerce")

        print(f"✅ Loaded {len(self.df):,} rows × {len(self.df.columns)} columns")
        return self.df

    def inspect_data(self):
        if self.df is None:
            raise ValueError("Run load_data() first")

        print("\n" + "=" * 60)
        print("📊 DATA INSPECTION REPORT")
        print("=" * 60)

        print("\n🔍 First 5 rows:")
        print(self.df.head())

        print("\n📋 Data Info:")
        print(self.df.info())

        print("\n❌ Missing Values (non-zero only):")
        missing = self.df.isnull().sum()
        missing = missing[missing > 0]
        print(missing if len(missing) else "None")

        if "country" in self.df.columns:
            print("\n🌍 Unique Countries:")
            print(sorted(self.df["country"].dropna().unique().tolist()))

        if "date" in self.df.columns:
            print("\n📅 Date Range:")
            print(f"From: {self.df['date'].min()}")
            print(f"To:   {self.df['date'].max()}")

        return self.generate_report()

    def generate_report(self):
        report = {
            "total_rows": int(len(self.df)),
            "total_columns": int(len(self.df.columns)),
            "missing_values": int(self.df.isnull().sum().sum()),
            "duplicate_rows": int(self.df.duplicated().sum()),
        }
        if "country" in self.df.columns:
            report["countries"] = int(self.df["country"].nunique())
        if "date" in self.df.columns:
            report["date_range"] = f"{self.df['date'].min()} to {self.df['date'].max()}"

        print("\n" + "=" * 60)
        print("📑 QUALITY REPORT SUMMARY")
        print("=" * 60)
        for k, v in report.items():
            print(f"{k}: {v}")

        return report


if __name__ == "__main__":
    ingestion = DataIngestion("data/raw/energy.csv")
    ingestion.load_data()
    ingestion.inspect_data()
    print("\n✅ Ingestion complete!")