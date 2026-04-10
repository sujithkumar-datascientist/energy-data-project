import os
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import sqlparse
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv()
print("DB_HOST =", os.getenv("DB_HOST"))
print("DB_PORT =", os.getenv("DB_PORT"))
print("DB_NAME =", os.getenv("DB_NAME"))
print("DB_USER =", os.getenv("DB_USER"))

class DataLoader:
    def __init__(self):
        self.engine = self.create_connection()
        self.df = None

    def create_connection(self):
        print("🔌 Connecting to PostgreSQL...")

        connect_args = {
            "host": os.getenv("DB_HOST"),
            "port": int(os.getenv("DB_PORT")),
            "dbname": os.getenv("DB_NAME"),
            "user": os.getenv("DB_USER"),
            "password": os.getenv("DB_PASSWORD"),
        }

        # IMPORTANT: no username/password/host in the URL string at all
        engine = create_engine(
            "postgresql+psycopg2://",
            connect_args=connect_args,
            pool_pre_ping=True,
            future=True,
        )

        # Force a real connection test right now (so “Connected” is real)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        print("✅ Connected successfully!")
        return engine

    def execute_schema(self):
        print("\n🏗️ Creating database schema...")

        with open("sql/schema.sql", "r", encoding="utf-8") as f:
            schema_sql = f.read()

        statements = [s.strip() for s in sqlparse.split(schema_sql) if s.strip()]

        with self.engine.begin() as conn:
            for stmt in statements:
                conn.execute(text(stmt))

        print("✅ Schema created successfully!")

    def get_region(self, country):
        regions = {
            "Italy": "Southern Europe", "Spain": "Southern Europe", "Portugal": "Southern Europe",
            "Germany": "Central Europe", "Poland": "Central Europe", "Austria": "Central Europe",
            "France": "Western Europe", "Belgium": "Western Europe", "Netherlands": "Western Europe",
            "Sweden": "Northern Europe",
        }
        return regions.get(country, "Europe")

    def load_dimensions(self):
        print("\n📊 Loading dimension tables...")

        self.df = pd.read_parquet("data/processed/energy_clean.parquet")
        self.df["date"] = pd.to_datetime(self.df["date"])

        # Country dim
        countries = (
            self.df[["country", "population_millions"]]
            .drop_duplicates()
            .rename(columns={"country": "country_name"})
        )
        countries["region"] = countries["country_name"].apply(self.get_region)
        countries = countries[["country_name", "region", "population_millions"]]

        countries.to_sql("dim_country", self.engine, if_exists="append", index=False)
        print(f"   ✅ dim_country: {len(countries):,} rows")

        # Time dim
        dates = pd.Series(self.df["date"].dt.date.unique(), name="date")
        time_df = pd.DataFrame({"date": pd.to_datetime(dates)})
        time_df["year"] = time_df["date"].dt.year
        time_df["quarter"] = time_df["date"].dt.quarter
        time_df["month"] = time_df["date"].dt.month
        time_df["month_name"] = time_df["date"].dt.month_name()
        time_df["week_of_year"] = time_df["date"].dt.isocalendar().week.astype(int)
        time_df["day_of_week"] = time_df["date"].dt.dayofweek
        time_df["day_name"] = time_df["date"].dt.day_name()
        # season already exists in df, but compute again for dim
        def season(m):
            return "Winter" if m in [12,1,2] else "Spring" if m in [3,4,5] else "Summer" if m in [6,7,8] else "Fall"
        time_df["season"] = time_df["month"].apply(season)

        time_df.to_sql("dim_time", self.engine, if_exists="append", index=False)
        print(f"   ✅ dim_time: {len(time_df):,} rows")

        # Sector dim
        sectors = pd.DataFrame({"sector_name": self.df["sector"].dropna().unique()})
        sectors["sector_description"] = sectors["sector_name"] + " energy consumption"
        sectors.to_sql("dim_sector", self.engine, if_exists="append", index=False)
        print(f"   ✅ dim_sector: {len(sectors):,} rows")

    def load_facts(self):
        print("\n📈 Loading fact table...")

        df = self.df.copy()
        df["date"] = pd.to_datetime(df["date"]).dt.date

        with self.engine.connect() as conn:
            dim_country = pd.read_sql("SELECT country_id, country_name FROM dim_country", conn)
            dim_time = pd.read_sql("SELECT time_id, date FROM dim_time", conn)
            dim_sector = pd.read_sql("SELECT sector_id, sector_name FROM dim_sector", conn)

        # Merge IDs
        fact = (
            df.merge(dim_country, left_on="country", right_on="country_name", how="inner")
              .merge(dim_time, on="date", how="inner")
              .merge(dim_sector, left_on="sector", right_on="sector_name", how="inner")
        )

        fact_final = fact[[
            "country_id", "time_id", "sector_id",
            "consumption_gwh", "consumption_per_capita",
            "consumption_ma_7", "consumption_ma_30", "yoy_growth"
        ]]

        # Insert in chunks
        chunk_size = 20000
        for i in range(0, len(fact_final), chunk_size):
            chunk = fact_final.iloc[i:i+chunk_size]
            chunk.to_sql("fact_energy", self.engine, if_exists="append", index=False)
            print(f"   Loaded {min(i+chunk_size, len(fact_final)):,}/{len(fact_final):,}", end="\r")

        print(f"\n   ✅ fact_energy: {len(fact_final):,} rows")

    def load_aggregations(self):
        print("\n📊 Loading aggregated tables...")

        monthly = pd.read_parquet("data/processed/energy_monthly.parquet")
        yearly = pd.read_parquet("data/processed/energy_yearly.parquet")

        # schema tables already exist; truncate then append
        with self.engine.begin() as conn:
            conn.execute(text("TRUNCATE TABLE agg_monthly_consumption"))
            conn.execute(text("TRUNCATE TABLE agg_yearly_consumption"))

        monthly.rename(columns={"country": "country_name"}).to_sql(
            "agg_monthly_consumption", self.engine, if_exists="append", index=False
        )
        yearly.rename(columns={"country": "country_name"}).to_sql(
            "agg_yearly_consumption", self.engine, if_exists="append", index=False
        )

        print(f"   ✅ agg_monthly_consumption: {len(monthly):,} rows")
        print(f"   ✅ agg_yearly_consumption:  {len(yearly):,} rows")

    def verify_load(self):
        print("\n🔍 Verifying row counts...")
        tables = ["dim_country", "dim_time", "dim_sector", "fact_energy",
                  "agg_monthly_consumption", "agg_yearly_consumption"]
        with self.engine.connect() as conn:
            for t in tables:
                n = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar_one()
                print(f"   {t}: {n:,}")

    def run_pipeline(self):
        print("=" * 60)
        print("🚀 STARTING DATA LOADING PIPELINE")
        print("=" * 60)

        self.execute_schema()
        self.load_dimensions()
        self.load_facts()
        self.load_aggregations()
        self.verify_load()

        print("=" * 60)
        print("✅ LOADING COMPLETE!")
        print("=" * 60)

if __name__ == "__main__":
    DataLoader().run_pipeline()