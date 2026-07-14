-- =====================================================
-- NIFTY100 FINANCIAL INTELLIGENCE
-- Exploratory SQL Queries
-- =====================================================


-- 1. Company overview with basic financial indicators

SELECT
    company_name,
    roce_percentage,
    roe_percentage,
    book_value
FROM companies
ORDER BY roe_percentage DESC;



-- 2. Top 10 companies by market capitalization

SELECT
    c.company_name,
    m.market_cap_crore,
    m.enterprise_value_crore
FROM companies c
JOIN market_cap m
ON c.id = m.company_id
ORDER BY m.market_cap_crore DESC
LIMIT 10;



-- 3. Companies with highest ROE

SELECT
    company_name,
    roe_percentage,
    roce_percentage
FROM companies
ORDER BY roe_percentage DESC
LIMIT 10;



-- 4. Highest profit growth companies

SELECT
    c.company_name,
    a.compounded_profit_growth,
    a.compounded_sales_growth
FROM companies c
JOIN analysis a
ON c.id = a.company_id
ORDER BY a.compounded_profit_growth DESC;



-- 5. Companies with negative profit growth

SELECT
    c.company_name,
    a.compounded_profit_growth
FROM companies c
JOIN analysis a
ON c.id = a.company_id
WHERE a.compounded_profit_growth < 0
ORDER BY a.compounded_profit_growth;



-- 6. Best valuation companies (Low PE ratio)

SELECT
    c.company_name,
    m.pe_ratio,
    m.pb_ratio,
    m.market_cap_crore
FROM companies c
JOIN market_cap m
ON c.id = m.company_id
WHERE m.pe_ratio IS NOT NULL
ORDER BY m.pe_ratio ASC
LIMIT 10;



-- 7. Debt-heavy companies

SELECT
    c.company_name,
    f.total_debt_cr,
    f.debt_to_equity
FROM companies c
JOIN financial_ratios f
ON c.id = f.company_id
ORDER BY f.total_debt_cr DESC
LIMIT 10;



-- 8. Stock price performance summary

SELECT
    c.company_name,
    MIN(sp.close_price) AS lowest_price,
    MAX(sp.close_price) AS highest_price,
    AVG(sp.close_price) AS average_price,
    SUM(sp.volume) AS total_traded_volume
FROM companies c
JOIN stock_prices sp
ON c.id = sp.company_id
GROUP BY c.company_name
ORDER BY highest_price DESC
LIMIT 10;



-- 9. Financial data availability check

SELECT
    c.company_name
FROM companies c
LEFT JOIN financial_ratios f
ON c.id = f.company_id
WHERE f.company_id IS NULL;



-- 10. Overall market statistics

SELECT
    COUNT(DISTINCT c.id) AS total_companies,
    AVG(m.market_cap_crore) AS average_market_cap,
    MAX(m.market_cap_crore) AS highest_market_cap,
    AVG(m.pe_ratio) AS average_pe_ratio
FROM companies c
JOIN market_cap m
ON c.id = m.company_id;