-- ============================================================
-- SentinelAI: Business Analysis & KPI Queries
-- File: business_analysis.sql
-- Author: Khadyothamani Atla
-- Description: Production-ready SQL queries for KPI reporting,
--              executive dashboards, and fraud analysis.
--              Every query is explained inline.
-- ============================================================

-- ============================================================
-- SECTION 1: EXECUTIVE KPI QUERIES
-- These feed the top-line numbers on Page 1 of the dashboard.
-- ============================================================

-- 1.1 Overall Fraud Summary (MTD and YTD)
-- Answers: "How much fraud have we had this month and this year?"
SELECT
    -- Month-to-date figures
    SUM(CASE WHEN DATE_TRUNC('month', transaction_date) = DATE_TRUNC('month', CURRENT_DATE)
             AND is_fraud = TRUE THEN transaction_amount ELSE 0 END)            AS fraud_loss_mtd,

    SUM(CASE WHEN DATE_TRUNC('month', transaction_date) = DATE_TRUNC('month', CURRENT_DATE)
             AND is_fraud = TRUE THEN 1 ELSE 0 END)                             AS fraud_cases_mtd,

    -- Year-to-date figures
    SUM(CASE WHEN EXTRACT(YEAR FROM transaction_date) = EXTRACT(YEAR FROM CURRENT_DATE)
             AND is_fraud = TRUE THEN transaction_amount ELSE 0 END)            AS fraud_loss_ytd,

    SUM(CASE WHEN EXTRACT(YEAR FROM transaction_date) = EXTRACT(YEAR FROM CURRENT_DATE)
             AND is_fraud = TRUE THEN 1 ELSE 0 END)                             AS fraud_cases_ytd,

    -- Total transactions YTD (denominator for fraud rate)
    SUM(CASE WHEN EXTRACT(YEAR FROM transaction_date) = EXTRACT(YEAR FROM CURRENT_DATE)
             THEN 1 ELSE 0 END)                                                 AS total_txn_ytd,

    -- Fraud Rate = fraud transactions / total transactions * 100
    ROUND(100.0 *
        SUM(CASE WHEN EXTRACT(YEAR FROM transaction_date) = EXTRACT(YEAR FROM CURRENT_DATE)
                  AND is_fraud = TRUE THEN 1 ELSE 0 END) /
        NULLIF(SUM(CASE WHEN EXTRACT(YEAR FROM transaction_date) = EXTRACT(YEAR FROM CURRENT_DATE)
                        THEN 1 ELSE 0 END), 0),
    4)                                                                          AS fraud_rate_ytd_pct

FROM fact_transactions;

-- ============================================================

-- 1.2 Monthly Fraud Trend (last 12 months)
-- Answers: "Is fraud getting worse or better over time?"
-- The window function at the end adds month-over-month % change.
SELECT
    TO_CHAR(transaction_date, 'YYYY-MM')                AS month,
    COUNT(*)                                            AS total_transactions,
    SUM(transaction_amount)                             AS total_volume,
    SUM(CASE WHEN is_fraud = TRUE THEN 1 ELSE 0 END)    AS fraud_count,
    SUM(CASE WHEN is_fraud = TRUE THEN transaction_amount ELSE 0 END) AS fraud_loss,

    -- Fraud rate as percentage
    ROUND(100.0 * SUM(CASE WHEN is_fraud = TRUE THEN 1 ELSE 0 END) /
          NULLIF(COUNT(*), 0), 4)                       AS fraud_rate_pct,

    -- Month-over-month change in fraud losses using LAG window function
    -- LAG() looks at the previous row — here, the previous month
    ROUND(
        100.0 * (
            SUM(CASE WHEN is_fraud = TRUE THEN transaction_amount ELSE 0 END) -
            LAG(SUM(CASE WHEN is_fraud = TRUE THEN transaction_amount ELSE 0 END))
                OVER (ORDER BY TO_CHAR(transaction_date, 'YYYY-MM'))
        ) /
        NULLIF(
            LAG(SUM(CASE WHEN is_fraud = TRUE THEN transaction_amount ELSE 0 END))
                OVER (ORDER BY TO_CHAR(transaction_date, 'YYYY-MM')),
        0),
    2)                                                  AS mom_fraud_loss_change_pct

FROM fact_transactions
WHERE transaction_date >= CURRENT_DATE - INTERVAL '12 months'
  AND transaction_date < DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month'
GROUP BY TO_CHAR(transaction_date, 'YYYY-MM')
ORDER BY month;

-- ============================================================

-- 1.3 False Positive Rate by Week (Model Performance Monitoring)
-- Answers: "Is our model improving? Are analysts wasting time on false positives?"
-- This is the key metric for tracking the 88% -> 55% improvement goal.
SELECT
    DATE_TRUNC('week', s.score_date)                    AS week_start,
    COUNT(*)                                            AS total_reviewed,

    SUM(CASE WHEN s.analyst_disposition = 'CONFIRMED_FRAUD'  THEN 1 ELSE 0 END) AS confirmed_fraud,
    SUM(CASE WHEN s.analyst_disposition = 'FALSE_POSITIVE'   THEN 1 ELSE 0 END) AS false_positives,
    SUM(CASE WHEN s.analyst_disposition = 'INVESTIGATING'    THEN 1 ELSE 0 END) AS investigating,

    -- False Positive Rate = FP / (FP + TP) — the % of flagged transactions that were NOT fraud
    ROUND(100.0 *
        SUM(CASE WHEN s.analyst_disposition = 'FALSE_POSITIVE' THEN 1 ELSE 0 END) /
        NULLIF(
            SUM(CASE WHEN s.analyst_disposition IN ('CONFIRMED_FRAUD','FALSE_POSITIVE') THEN 1 ELSE 0 END),
        0),
    2)                                                  AS false_positive_rate_pct

FROM fraud_scored_transactions s
WHERE s.analyst_disposition IS NOT NULL    -- Only count reviewed transactions
GROUP BY DATE_TRUNC('week', s.score_date)
ORDER BY week_start DESC;

-- ============================================================
-- SECTION 2: FRAUD PATTERN ANALYSIS
-- ============================================================

-- 2.1 Fraud by Channel
-- Answers: "Where is fraud happening? Online? In-store? ATM?"
SELECT
    t.channel,
    COUNT(*)                                                    AS total_transactions,
    SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END)         AS fraud_count,
    SUM(CASE WHEN t.is_fraud = TRUE THEN t.transaction_amount ELSE 0 END) AS fraud_loss,
    ROUND(100.0 * SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END) /
          NULLIF(COUNT(*), 0), 4)                              AS fraud_rate_pct,
    ROUND(AVG(CASE WHEN t.is_fraud = TRUE THEN t.transaction_amount END), 2) AS avg_fraud_amount
FROM fact_transactions t
GROUP BY t.channel
ORDER BY fraud_rate_pct DESC;

-- 2.2 Top 10 High-Risk Merchant Categories
-- Answers: "Which merchant types have the highest fraud rates?"
SELECT
    m.merchant_category,
    m.merchant_category_code,
    COUNT(t.transaction_id)                                         AS total_transactions,
    SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END)             AS fraud_count,
    SUM(CASE WHEN t.is_fraud = TRUE THEN t.transaction_amount ELSE 0 END) AS fraud_loss,
    ROUND(100.0 * SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END) /
          NULLIF(COUNT(*), 0), 4)                                  AS fraud_rate_pct
FROM fact_transactions t
JOIN dim_merchants m ON t.merchant_id = m.merchant_id
GROUP BY m.merchant_category, m.merchant_category_code
HAVING COUNT(t.transaction_id) >= 100    -- Minimum sample size for reliability
ORDER BY fraud_rate_pct DESC
LIMIT 10;

-- 2.3 Fraud by Hour of Day
-- Answers: "When during the day does fraud spike?"
-- This feeds the "Time-of-Day Risk Band" feature in the ML model.
SELECT
    EXTRACT(HOUR FROM transaction_time)                         AS hour_of_day,
    COUNT(*)                                                    AS total_transactions,
    SUM(CASE WHEN is_fraud = TRUE THEN 1 ELSE 0 END)           AS fraud_count,
    ROUND(100.0 * SUM(CASE WHEN is_fraud = TRUE THEN 1 ELSE 0 END) /
          NULLIF(COUNT(*), 0), 4)                              AS fraud_rate_pct,
    -- Time band label for dashboard readability
    CASE
        WHEN EXTRACT(HOUR FROM transaction_time) BETWEEN 0 AND 5   THEN 'Late Night (12am-6am)'
        WHEN EXTRACT(HOUR FROM transaction_time) BETWEEN 6 AND 11  THEN 'Morning (6am-12pm)'
        WHEN EXTRACT(HOUR FROM transaction_time) BETWEEN 12 AND 17 THEN 'Afternoon (12pm-6pm)'
        WHEN EXTRACT(HOUR FROM transaction_time) BETWEEN 18 AND 23 THEN 'Evening (6pm-12am)'
    END                                                         AS time_band
FROM fact_transactions
GROUP BY EXTRACT(HOUR FROM transaction_time)
ORDER BY hour_of_day;

-- 2.4 Fraud by State (Geographic Heatmap)
-- Answers: "Which states have the highest fraud exposure?"
SELECT
    c.state,
    COUNT(t.transaction_id)                                         AS total_transactions,
    SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END)             AS fraud_count,
    SUM(CASE WHEN t.is_fraud = TRUE THEN t.transaction_amount ELSE 0 END) AS fraud_loss,
    ROUND(100.0 * SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END) /
          NULLIF(COUNT(*), 0), 4)                                  AS fraud_rate_pct
FROM fact_transactions t
JOIN dim_customers c ON t.customer_id = c.customer_id
GROUP BY c.state
ORDER BY fraud_loss DESC;

-- ============================================================
-- SECTION 3: CUSTOMER RISK ANALYTICS
-- ============================================================

-- 3.1 Customer Risk Segmentation
-- Answers: "Which customers are our highest risk?"
-- Uses CTE to compute customer-level metrics, then classifies.
WITH customer_fraud_stats AS (
    SELECT
        t.customer_id,
        c.first_name || ' ' || c.last_name     AS customer_name,
        c.account_type,
        c.state,
        c.credit_score,
        c.avg_monthly_spend,
        COUNT(t.transaction_id)                 AS total_transactions,
        SUM(t.transaction_amount)               AS total_spend,
        SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END)          AS fraud_count,
        SUM(CASE WHEN t.is_fraud = TRUE THEN t.transaction_amount ELSE 0 END) AS fraud_loss,
        MAX(t.transaction_date)                 AS last_transaction_date,
        -- Calculate fraud rate per customer
        ROUND(100.0 * SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END) /
              NULLIF(COUNT(t.transaction_id), 0), 2) AS customer_fraud_rate
    FROM fact_transactions t
    JOIN dim_customers c ON t.customer_id = c.customer_id
    GROUP BY t.customer_id, c.first_name, c.last_name, c.account_type,
             c.state, c.credit_score, c.avg_monthly_spend
)
SELECT
    customer_id,
    customer_name,
    account_type,
    state,
    credit_score,
    total_transactions,
    fraud_count,
    fraud_loss,
    customer_fraud_rate,
    -- Risk tier based on fraud count and rate
    CASE
        WHEN fraud_count >= 5 OR customer_fraud_rate >= 10  THEN 'HIGH RISK'
        WHEN fraud_count >= 2 OR customer_fraud_rate >= 3   THEN 'MEDIUM RISK'
        WHEN fraud_count = 1                                THEN 'LOW RISK'
        ELSE 'CLEAN'
    END                                                     AS customer_risk_tier
FROM customer_fraud_stats
ORDER BY fraud_loss DESC, fraud_count DESC;

-- 3.2 Transaction Velocity Analysis (Fraud Indicator)
-- Answers: "Are there customers making unusually many transactions in a short time?"
-- This is the velocity feature used in ML model feature engineering.
WITH velocity AS (
    SELECT
        t.customer_id,
        t.transaction_id,
        t.transaction_datetime,
        t.transaction_amount,
        t.is_fraud,
        -- Count transactions from same customer in last 1 hour
        COUNT(*) OVER (
            PARTITION BY t.customer_id
            ORDER BY t.transaction_datetime
            RANGE BETWEEN INTERVAL '1 hour' PRECEDING AND CURRENT ROW
        )   AS txn_count_1hr,
        -- Count transactions from same customer in last 24 hours
        COUNT(*) OVER (
            PARTITION BY t.customer_id
            ORDER BY t.transaction_datetime
            RANGE BETWEEN INTERVAL '24 hours' PRECEDING AND CURRENT ROW
        )   AS txn_count_24hr,
        -- Sum of amounts in last 24 hours
        SUM(t.transaction_amount) OVER (
            PARTITION BY t.customer_id
            ORDER BY t.transaction_datetime
            RANGE BETWEEN INTERVAL '24 hours' PRECEDING AND CURRENT ROW
        )   AS amount_sum_24hr
    FROM fact_transactions t
)
SELECT
    customer_id,
    transaction_id,
    transaction_datetime,
    transaction_amount,
    is_fraud,
    txn_count_1hr,
    txn_count_24hr,
    amount_sum_24hr,
    -- Flag high-velocity events
    CASE
        WHEN txn_count_1hr >= 5  THEN 'HIGH VELOCITY (1hr)'
        WHEN txn_count_24hr >= 15 THEN 'HIGH VELOCITY (24hr)'
        ELSE 'NORMAL'
    END                         AS velocity_flag
FROM velocity
WHERE txn_count_1hr >= 5 OR txn_count_24hr >= 15   -- Filter to only show flagged cases
ORDER BY txn_count_1hr DESC, transaction_datetime DESC;

-- ============================================================
-- SECTION 4: OPERATIONAL ANALYTICS
-- ============================================================

-- 4.1 Analyst Workload & Review Queue Statistics
-- Answers: "How many cases are in queue? How fast are analysts working?"
SELECT
    s.score_date,
    COUNT(*)                                                            AS total_scored,
    SUM(CASE WHEN s.risk_tier = 'LOW'      THEN 1 ELSE 0 END)         AS low_tier,
    SUM(CASE WHEN s.risk_tier = 'MEDIUM'   THEN 1 ELSE 0 END)         AS medium_tier,
    SUM(CASE WHEN s.risk_tier = 'HIGH'     THEN 1 ELSE 0 END)         AS high_tier,
    SUM(CASE WHEN s.risk_tier = 'CRITICAL' THEN 1 ELSE 0 END)         AS critical_tier,
    SUM(CASE WHEN s.is_queued_for_review   THEN 1 ELSE 0 END)         AS queued_for_review,
    SUM(CASE WHEN s.is_auto_declined       THEN 1 ELSE 0 END)         AS auto_declined,
    SUM(CASE WHEN s.analyst_disposition IS NOT NULL THEN 1 ELSE 0 END) AS dispositioned,
    -- Pending = queued but not yet reviewed
    SUM(CASE WHEN s.is_queued_for_review AND s.analyst_disposition IS NULL THEN 1 ELSE 0 END) AS pending_review
FROM fraud_scored_transactions s
GROUP BY s.score_date
ORDER BY s.score_date DESC;

-- 4.2 Model Performance Metrics (Precision, Recall)
-- This is the technical scorecard showing whether the ML model is working.
-- Precision = Of all flagged transactions, what % were actually fraud?
-- Recall = Of all actual fraud cases, what % did we catch?
WITH confusion_matrix AS (
    SELECT
        -- True Positives: model flagged as high/critical AND is confirmed fraud
        SUM(CASE WHEN s.risk_tier IN ('HIGH','CRITICAL') AND t.is_fraud = TRUE THEN 1 ELSE 0 END)  AS true_positive,
        -- False Positives: model flagged as high/critical BUT was NOT fraud
        SUM(CASE WHEN s.risk_tier IN ('HIGH','CRITICAL') AND (t.is_fraud = FALSE OR t.is_fraud IS NULL) THEN 1 ELSE 0 END) AS false_positive,
        -- False Negatives: model did NOT flag (low/medium) BUT WAS fraud
        SUM(CASE WHEN s.risk_tier IN ('LOW','MEDIUM')    AND t.is_fraud = TRUE THEN 1 ELSE 0 END)  AS false_negative,
        -- True Negatives: model did NOT flag AND was NOT fraud
        SUM(CASE WHEN s.risk_tier IN ('LOW','MEDIUM')    AND (t.is_fraud = FALSE OR t.is_fraud IS NULL) THEN 1 ELSE 0 END) AS true_negative
    FROM fraud_scored_transactions s
    JOIN fact_transactions t ON s.transaction_id = t.transaction_id
    WHERE s.score_date >= CURRENT_DATE - INTERVAL '30 days'   -- Last 30 days
)
SELECT
    true_positive,
    false_positive,
    false_negative,
    true_negative,

    -- Precision = TP / (TP + FP)
    -- "Of what we flagged, how much was actually fraud?"
    ROUND(100.0 * true_positive / NULLIF(true_positive + false_positive, 0), 2) AS precision_pct,

    -- Recall = TP / (TP + FN)
    -- "Of all the actual fraud, how much did we catch?"
    ROUND(100.0 * true_positive / NULLIF(true_positive + false_negative, 0), 2) AS recall_pct,

    -- F1 = 2 * (Precision * Recall) / (Precision + Recall)
    -- Harmonic mean of precision and recall — the balanced scorecard
    ROUND(
        2.0 * (
            (100.0 * true_positive / NULLIF(true_positive + false_positive, 0)) *
            (100.0 * true_positive / NULLIF(true_positive + false_negative, 0))
        ) / NULLIF(
            (100.0 * true_positive / NULLIF(true_positive + false_positive, 0)) +
            (100.0 * true_positive / NULLIF(true_positive + false_negative, 0)),
        0),
    2)                                                          AS f1_score_pct

FROM confusion_matrix;

-- ============================================================
-- SECTION 5: EXECUTIVE REPORTING QUERIES
-- ============================================================

-- 5.1 Executive Weekly Fraud Report
-- A single query that produces the complete weekly summary.
-- This is what the CRO looks at every Monday.
WITH weekly_base AS (
    SELECT
        t.transaction_id,
        t.transaction_date,
        t.transaction_amount,
        t.is_fraud,
        t.channel,
        t.is_international,
        c.state,
        c.account_type,
        m.merchant_category,
        m.is_high_risk_merchant,
        s.fraud_risk_score,
        s.risk_tier,
        s.analyst_disposition
    FROM fact_transactions t
    LEFT JOIN dim_customers c               ON t.customer_id = c.customer_id
    LEFT JOIN dim_merchants m               ON t.merchant_id = m.merchant_id
    LEFT JOIN fraud_scored_transactions s   ON t.transaction_id = s.transaction_id
    WHERE t.transaction_date >= DATE_TRUNC('week', CURRENT_DATE - INTERVAL '7 days')
      AND t.transaction_date <  DATE_TRUNC('week', CURRENT_DATE)
)
SELECT
    'Current Week'                                              AS report_period,
    COUNT(*)                                                    AS total_transactions,
    SUM(transaction_amount)                                     AS total_volume,
    SUM(CASE WHEN is_fraud = TRUE THEN 1 ELSE 0 END)           AS confirmed_fraud_cases,
    SUM(CASE WHEN is_fraud = TRUE THEN transaction_amount ELSE 0 END) AS fraud_losses,
    ROUND(100.0 * SUM(CASE WHEN is_fraud = TRUE THEN 1 ELSE 0 END) /
          NULLIF(COUNT(*), 0), 4)                              AS fraud_rate_pct,
    SUM(CASE WHEN risk_tier = 'CRITICAL' THEN 1 ELSE 0 END)    AS critical_risk_cases,
    SUM(CASE WHEN risk_tier = 'HIGH'     THEN 1 ELSE 0 END)    AS high_risk_cases,
    SUM(CASE WHEN analyst_disposition = 'FALSE_POSITIVE' THEN 1 ELSE 0 END) AS false_positives,
    ROUND(100.0 *
        SUM(CASE WHEN analyst_disposition = 'FALSE_POSITIVE' THEN 1 ELSE 0 END) /
        NULLIF(SUM(CASE WHEN analyst_disposition IN ('CONFIRMED_FRAUD','FALSE_POSITIVE') THEN 1 ELSE 0 END), 0),
    2)                                                          AS false_positive_rate,
    SUM(CASE WHEN is_international = TRUE THEN 1 ELSE 0 END)   AS international_transactions,
    SUM(CASE WHEN is_high_risk_merchant = TRUE THEN 1 ELSE 0 END) AS high_risk_merchant_transactions
FROM weekly_base;

-- 5.2 Top 10 Fraud Incidents This Month (for risk committee)
SELECT
    t.transaction_id,
    t.transaction_date,
    t.transaction_amount,
    c.first_name || ' ' || c.last_name  AS customer_name,
    c.account_type,
    m.merchant_name,
    m.merchant_category,
    t.channel,
    s.fraud_risk_score,
    s.risk_tier,
    s.factor_1                          AS primary_risk_factor
FROM fact_transactions t
JOIN dim_customers c                    ON t.customer_id = c.customer_id
JOIN dim_merchants m                    ON t.merchant_id = m.merchant_id
LEFT JOIN fraud_scored_transactions s   ON t.transaction_id = s.transaction_id
WHERE t.is_fraud = TRUE
  AND DATE_TRUNC('month', t.transaction_date) = DATE_TRUNC('month', CURRENT_DATE)
ORDER BY t.transaction_amount DESC
LIMIT 10;
