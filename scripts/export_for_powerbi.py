import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

class PowerBIExporter:
    def __init__(self):
        self.engine = self.create_connection()

    def create_connection(self):
        print("🔌 Connecting to PostgreSQL (safe connect_args)...")

        connect_args = {
            "host": os.getenv("DB_HOST"),
            "port": int(os.getenv("DB_PORT")),
            "dbname": os.getenv("DB_NAME"),
            "user": os.getenv("DB_USER"),
            "password": os.getenv("DB_PASSWORD"),
        }

        engine = create_engine(
            "postgresql+psycopg2://",
            connect_args=connect_args,
            pool_pre_ping=True,
            future=True,
        )

        # Force connection test
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        print("✅ Connected successfully!")
        return engine

    def export_dashboard_data(self):
        print("\n📊 Exporting data for Power BI...")

        os.makedirs("dashboard", exist_ok=True)

        query = """
        SELECT 
            f.energy_id,
            c.country_name,
            c.region,
            c.population_millions,
            t.date,
            t.year,
            t.quarter,
            t.month,
            t.month_name,
            t.week_of_year,
            t.day_of_week,
            t.day_name,
            t.season,
            s.sector_name,
            f.consumption_gwh,
            f.consumption_per_capita,
            f.consumption_ma_7,
            f.consumption_ma_30,
            f.yoy_growth
        FROM fact_energy f
        JOIN dim_country c ON f.country_id = c.country_id
        JOIN dim_time t ON f.time_id = t.time_id
        JOIN dim_sector s ON f.sector_id = s.sector_id
        ORDER BY t.date, c.country_name;
        """

        print("   Loading main dataset...")
        df_main = pd.read_sql(query, self.engine)

        df_monthly = pd.read_sql("SELECT * FROM agg_monthly_consumption", self.engine)
        df_yearly = pd.read_sql("SELECT * FROM agg_yearly_consumption", self.engine)

        summary_query = """
        SELECT 
            c.country_name,
            COUNT(*) as total_records,
            ROUND(SUM(f.consumption_gwh), 2) as total_consumption_gwh,
            ROUND(AVG(f.consumption_gwh), 2) as avg_daily_consumption_gwh,
            ROUND(MIN(f.consumption_gwh), 2) as min_daily_consumption_gwh,
            ROUND(MAX(f.consumption_gwh), 2) as max_daily_consumption_gwh
        FROM fact_energy f
        JOIN dim_country c ON f.country_id = c.country_id
        GROUP BY c.country_name
        ORDER BY total_consumption_gwh DESC;
        """
        df_summary = pd.read_sql(summary_query, self.engine)

        # Excel export
        xlsx_path = "dashboard/energy_data.xlsx"
        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
            df_main.to_excel(writer, sheet_name="Main_Data", index=False)
            df_monthly.to_excel(writer, sheet_name="Monthly_Agg", index=False)
            df_yearly.to_excel(writer, sheet_name="Yearly_Agg", index=False)
            df_summary.to_excel(writer, sheet_name="Summary", index=False)

        # CSV export (Main only)
        csv_path = "dashboard/energy_data.csv"
        df_main.to_csv(csv_path, index=False)

        print(f"   ✅ Excel: {xlsx_path}")
        print(f"   ✅ CSV:   {csv_path}")
        print(f"   Rows exported: {len(df_main):,}")

    def create_powerbi_m_query(self):
        """
        Optional helper: saves a simple M snippet for Power BI.
        (You can also connect via the Power BI PostgreSQL connector directly.)
        """
        os.makedirs("dashboard", exist_ok=True)

        host = os.getenv("DB_HOST")
        db = os.getenv("DB_NAME")

        m = f"""let
    Source = PostgreSQL.Database("{host}", "{db}"),
    vw_dashboard_summary = Source{{[Schema="public",Item="vw_dashboard_summary"]}}[Data]
in
    vw_dashboard_summary
"""
        with open("dashboard/powerbi_connection_m.txt", "w", encoding="utf-8") as f:
            f.write(m)

        print("   ✅ Saved: dashboard/powerbi_connection_m.txt")

    def run(self):
        print("=" * 60)
        print("🚀 STARTING POWER BI EXPORT")
        print("=" * 60)

        self.export_dashboard_data()
        self.create_powerbi_m_query()

        print("=" * 60)
        print("✅ EXPORT COMPLETE!")
        print("=" * 60)
        print("Next: Open Power BI Desktop → Get Data → Excel → dashboard/energy_data.xlsx")

if __name__ == "__main__":
    PowerBIExporter().run()