-- ============================================
-- EUROPEAN ENERGY DATA ANALYSIS
-- SQL Queries for Interview Preparation
-- ============================================

-- ============================================
-- SECTION 1: BASIC QUERIES
-- ============================================

-- Q1: Total consumption by country
SELECT 
    c.country_name,
    SUM(f.consumption_gwh) as total_consumption,
    ROUND(AVG(f.consumption_gwh), 2) as avg_daily_consumption
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
GROUP BY c.country_name
ORDER BY total_consumption DESC;

-- Q2: Consumption trends by year
SELECT 
    t.year,
    SUM(f.consumption_gwh) as total_consumption,
    COUNT(*) as num_records
FROM fact_energy f
JOIN dim_time t ON f.time_id = t.time_id
GROUP BY t.year
ORDER BY t.year;

-- Q3: Top 5 countries by average consumption
SELECT 
    c.country_name,
    ROUND(AVG(f.consumption_gwh), 2) as avg_consumption
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
GROUP BY c.country_name
ORDER BY avg_consumption DESC
LIMIT 5;

-- ============================================
-- SECTION 2: INTERMEDIATE QUERIES
-- ============================================

-- Q4: Monthly consumption patterns
SELECT 
    t.month,
    t.month_name,
    ROUND(AVG(f.consumption_gwh), 2) as avg_consumption,
    COUNT(DISTINCT c.country_name) as num_countries
FROM fact_energy f
JOIN dim_time t ON f.time_id = t.time_id
JOIN dim_country c ON f.country_id = c.country_id
GROUP BY t.month, t.month_name
ORDER BY t.month;

-- Q5: Seasonal consumption analysis
SELECT 
    t.season,
    c.country_name,
    ROUND(SUM(f.consumption_gwh), 2) as total_consumption
FROM fact_energy f
JOIN dim_time t ON f.time_id = t.time_id
JOIN dim_country c ON f.country_id = c.country_id
GROUP BY t.season, c.country_name
ORDER BY c.country_name, 
         CASE t.season 
            WHEN 'Winter' THEN 1 
            WHEN 'Spring' THEN 2 
            WHEN 'Summer' THEN 3 
            ELSE 4 
         END;

-- Q6: Consumption by sector
SELECT 
    s.sector_name,
    c.country_name,
    ROUND(SUM(f.consumption_gwh), 2) as total_consumption
FROM fact_energy f
JOIN dim_sector s ON f.sector_id = s.sector_id
JOIN dim_country c ON f.country_id = c.country_id
GROUP BY s.sector_name, c.country_name
ORDER BY total_consumption DESC;

-- ============================================
-- SECTION 3: ADVANCED QUERIES (WINDOW FUNCTIONS)
-- ============================================

-- Q7: Rank countries by yearly consumption
SELECT 
    t.year,
    c.country_name,
    SUM(f.consumption_gwh) as total_consumption,
    RANK() OVER (PARTITION BY t.year ORDER BY SUM(f.consumption_gwh) DESC) as country_rank
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
JOIN dim_time t ON f.time_id = t.time_id
GROUP BY t.year, c.country_name
ORDER BY t.year, country_rank;

-- Q8: Running total of consumption by country
SELECT 
    c.country_name,
    t.date,
    f.consumption_gwh,
    SUM(f.consumption_gwh) OVER (
        PARTITION BY c.country_name 
        ORDER BY t.date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) as running_total
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
JOIN dim_time t ON f.time_id = t.time_id
WHERE c.country_name = 'Italy' 
  AND t.year = 2023
ORDER BY t.date;

-- Q9: Moving average comparison
SELECT 
    c.country_name,
    t.date,
    f.consumption_gwh,
    f.consumption_ma_7,
    f.consumption_ma_30,
    ROUND(
        (f.consumption_gwh - f.consumption_ma_30) / f.consumption_ma_30 * 100, 
        2
    ) as deviation_from_ma30_pct
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
JOIN dim_time t ON f.time_id = t.time_id
WHERE t.year = 2023 AND t.month = 12
ORDER BY c.country_name, t.date;

-- Q10: Year-over-year growth by country
SELECT 
    c.country_name,
    t.year,
    ROUND(SUM(f.consumption_gwh), 2) as total_consumption,
    ROUND(AVG(f.yoy_growth), 2) as avg_yoy_growth_pct,
    LAG(SUM(f.consumption_gwh)) OVER (
        PARTITION BY c.country_name ORDER BY t.year
    ) as prev_year_consumption
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
JOIN dim_time t ON f.time_id = t.time_id
GROUP BY c.country_name, t.year
ORDER BY c.country_name, t.year;

-- ============================================
-- SECTION 4: COMPLEX ANALYTICAL QUERIES
-- ============================================

-- Q11: Top performing countries per quarter
WITH quarterly_consumption AS (
    SELECT 
        c.country_name,
        t.year,
        t.quarter,
        SUM(f.consumption_gwh) as total_consumption,
        RANK() OVER (
            PARTITION BY t.year, t.quarter 
            ORDER BY SUM(f.consumption_gwh) DESC
        ) as quarter_rank
    FROM fact_energy f
    JOIN dim_country c ON f.country_id = c.country_id
    JOIN dim_time t ON f.time_id = t.time_id
    GROUP BY c.country_name, t.year, t.quarter
)
SELECT * FROM quarterly_consumption
WHERE quarter_rank <= 3
ORDER BY year, quarter, quarter_rank;

-- Q12: Consumption volatility by country
SELECT 
    c.country_name,
    ROUND(AVG(f.consumption_gwh), 2) as avg_consumption,
    ROUND(STDDEV(f.consumption_gwh), 2) as std_dev,
    ROUND(STDDEV(f.consumption_gwh) / AVG(f.consumption_gwh) * 100, 2) as coefficient_of_variation
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
GROUP BY c.country_name
ORDER BY coefficient_of_variation DESC;

-- Q13: Identify consumption spikes (outliers)
WITH stats AS (
    SELECT 
        country_id,
        AVG(consumption_gwh) as avg_consumption,
        STDDEV(consumption_gwh) as std_consumption
    FROM fact_energy
    GROUP BY country_id
)
SELECT 
    c.country_name,
    t.date,
    f.consumption_gwh,
    s.avg_consumption,
    ROUND((f.consumption_gwh - s.avg_consumption) / s.std_consumption, 2) as z_score
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
JOIN dim_time t ON f.time_id = t.time_id
JOIN stats s ON f.country_id = s.country_id
WHERE ABS((f.consumption_gwh - s.avg_consumption) / s.std_consumption) > 2
ORDER BY ABS((f.consumption_gwh - s.avg_consumption) / s.std_consumption) DESC
LIMIT 20;

-- Q14: Month-over-month growth
WITH monthly_totals AS (
    SELECT 
        c.country_name,
        t.year,
        t.month,
        SUM(f.consumption_gwh) as total_consumption
    FROM fact_energy f
    JOIN dim_country c ON f.country_id = c.country_id
    JOIN dim_time t ON f.time_id = t.time_id
    GROUP BY c.country_name, t.year, t.month
)
SELECT 
    country_name,
    year,
    month,
    total_consumption,
    LAG(total_consumption) OVER (
        PARTITION BY country_name ORDER BY year, month
    ) as prev_month_consumption,
    ROUND(
        (total_consumption - LAG(total_consumption) OVER (
            PARTITION BY country_name ORDER BY year, month
        )) / LAG(total_consumption) OVER (
            PARTITION BY country_name ORDER BY year, month
        ) * 100,
        2
    ) as mom_growth_pct
FROM monthly_totals
WHERE year >= 2023
ORDER BY country_name, year, month;

-- Q15: Market share analysis
WITH total_consumption AS (
    SELECT SUM(consumption_gwh) as europe_total
    FROM fact_energy
),
country_consumption AS (
    SELECT 
        c.country_name,
        SUM(f.consumption_gwh) as country_total
    FROM fact_energy f
    JOIN dim_country c ON f.country_id = c.country_id
    GROUP BY c.country_name
)
SELECT 
    cc.country_name,
    cc.country_total,
    tc.europe_total,
    ROUND(cc.country_total / tc.europe_total * 100, 2) as market_share_pct,
    ROUND(SUM(cc.country_total / tc.europe_total * 100) OVER (
        ORDER BY cc.country_total DESC
    ), 2) as cumulative_share_pct
FROM country_consumption cc
CROSS JOIN total_consumption tc
ORDER BY cc.country_total DESC;

-- ============================================
-- SECTION 5: BUSINESS INTELLIGENCE QUERIES
-- ============================================

-- Q16: Peak consumption days per country
WITH ranked_days AS (
    SELECT 
        c.country_name,
        t.date,
        f.consumption_gwh,
        ROW_NUMBER() OVER (
            PARTITION BY c.country_name 
            ORDER BY f.consumption_gwh DESC
        ) as consumption_rank
    FROM fact_energy f
    JOIN dim_country c ON f.country_id = c.country_id
    JOIN dim_time t ON f.time_id = t.time_id
)
SELECT * FROM ranked_days
WHERE consumption_rank <= 10
ORDER BY country_name, consumption_rank;

-- Q17: Consumption efficiency (per capita)
SELECT 
    c.country_name,
    t.year,
    ROUND(AVG(f.consumption_per_capita), 4) as avg_per_capita,
    RANK() OVER (
        PARTITION BY t.year 
        ORDER BY AVG(f.consumption_per_capita)
    ) as efficiency_rank
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
JOIN dim_time t ON f.time_id = t.time_id
GROUP BY c.country_name, t.year
ORDER BY t.year, efficiency_rank;

-- Q18: Weekend vs Weekday consumption
SELECT 
    c.country_name,
    CASE 
        WHEN t.day_of_week IN (5, 6) THEN 'Weekend'
        ELSE 'Weekday'
    END as day_type,
    ROUND(AVG(f.consumption_gwh), 2) as avg_consumption
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
JOIN dim_time t ON f.time_id = t.time_id
GROUP BY c.country_name, day_type
ORDER BY c.country_name, day_type;

-- Q19: Create summary view for dashboard
CREATE OR REPLACE VIEW vw_dashboard_summary AS
SELECT 
    c.country_name,
    t.year,
    t.month,
    t.month_name,
    s.sector_name,
    SUM(f.consumption_gwh) as total_consumption,
    AVG(f.consumption_gwh) as avg_consumption,
    MIN(f.consumption_gwh) as min_consumption,
    MAX(f.consumption_gwh) as max_consumption,
    AVG(f.yoy_growth) as avg_yoy_growth
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
JOIN dim_time t ON f.time_id = t.time_id
JOIN dim_sector s ON f.sector_id = s.sector_id
GROUP BY c.country_name, t.year, t.month, t.month_name, s.sector_name;

-- Q20: Performance summary by region
SELECT 
    c.region,
    COUNT(DISTINCT c.country_name) as num_countries,
    ROUND(SUM(f.consumption_gwh), 2) as total_consumption,
    ROUND(AVG(f.consumption_gwh), 2) as avg_consumption,
    ROUND(AVG(f.consumption_per_capita), 4) as avg_per_capita
FROM fact_energy f
JOIN dim_country c ON f.country_id = c.country_id
GROUP BY c.region
ORDER BY total_consumption DESC;