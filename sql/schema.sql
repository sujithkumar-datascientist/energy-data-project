DROP TABLE IF EXISTS fact_energy CASCADE;
DROP TABLE IF EXISTS dim_country CASCADE;
DROP TABLE IF EXISTS dim_time CASCADE;
DROP TABLE IF EXISTS dim_sector CASCADE;
DROP TABLE IF EXISTS agg_monthly_consumption CASCADE;
DROP TABLE IF EXISTS agg_yearly_consumption CASCADE;

CREATE TABLE dim_country (
    country_id SERIAL PRIMARY KEY,
    country_name VARCHAR(100) UNIQUE NOT NULL,
    region VARCHAR(50),
    population_millions DECIMAL(10,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE dim_time (
    time_id SERIAL PRIMARY KEY,
    date DATE UNIQUE NOT NULL,
    year INT NOT NULL,
    quarter INT NOT NULL,
    month INT NOT NULL,
    month_name VARCHAR(20),
    week_of_year INT,
    day_of_week INT,
    day_name VARCHAR(20),
    season VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE dim_sector (
    sector_id SERIAL PRIMARY KEY,
    sector_name VARCHAR(50) UNIQUE NOT NULL,
    sector_description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE fact_energy (
    energy_id SERIAL PRIMARY KEY,
    country_id INT REFERENCES dim_country(country_id),
    time_id INT REFERENCES dim_time(time_id),
    sector_id INT REFERENCES dim_sector(sector_id),
    consumption_gwh DECIMAL(15,2),
    consumption_per_capita DECIMAL(15,6),
    consumption_ma_7 DECIMAL(15,2),
    consumption_ma_30 DECIMAL(15,2),
    yoy_growth DECIMAL(10,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_fact_country ON fact_energy(country_id);
CREATE INDEX idx_fact_time ON fact_energy(time_id);
CREATE INDEX idx_fact_sector ON fact_energy(sector_id);
CREATE INDEX idx_time_date ON dim_time(date);

CREATE TABLE agg_monthly_consumption (
    id SERIAL PRIMARY KEY,
    country_name VARCHAR(100),
    year INT,
    month INT,
    total_consumption DECIMAL(15,2),
    avg_consumption DECIMAL(15,2),
    min_consumption DECIMAL(15,2),
    max_consumption DECIMAL(15,2),
    avg_per_capita DECIMAL(15,6),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE agg_yearly_consumption (
    id SERIAL PRIMARY KEY,
    country_name VARCHAR(100),
    year INT,
    total_consumption DECIMAL(15,2),
    avg_consumption DECIMAL(15,2),
    avg_per_capita DECIMAL(15,6),
    avg_yoy_growth DECIMAL(10,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);