-- ============================================================
-- SentinelAI: Data Cleaning & Validation Scripts
-- File: data_cleaning.sql
-- Author: Khadyothamani Atla
-- Description: Data quality checks, standardization, and
--              cleaning procedures for the SentinelAI dataset.
--              Run these BEFORE scoring. Bad data = bad scores.
-- ============================================================

-- ============================================================
-- SECTION 1: DATA QUALITY AUDIT
-- Run these first to understand the state of incoming data.
-- ============================================================

-- 1.1 Check total row counts across all tables
-- Use this to verify that the daily batch loaded correctly.
SELECT
    'fact_transactions'         AS table_name, COUNT(*) AS row_count FROM fact_transactions
UNION ALL SELECT
    'dim_customers',            COUNT(*) FROM dim_customers
UNION ALL SELECT
    'dim_cards',                COUNT(*) FROM dim_cards
UNION ALL SELECT
    'dim_merchants',            COUNT(*) FROM dim_merchants
UNION ALL SELECT
    'fraud_scored_transactions', COUNT(*) FROM fraud_scored_transactions
ORDER BY table_name;

-- 1.2 Check for NULL values in critical columns
-- These are fields the model CANNOT score without. Any NULLs here = problem.
SELECT
    COUNT(*)                                                    AS total_rows,
    SUM(CASE WHEN transaction_id IS NULL THEN 1 ELSE 0 END)    AS null_transaction_id,
    SUM(CASE WHEN card_id IS NULL THEN 1 ELSE 0 END)           AS null_card_id,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END)       AS null_customer_id,
    SUM(CASE WHEN merchant_id IS NULL THEN 1 ELSE 0 END)       AS null_merchant_id,
    SUM(CASE WHEN transaction_amount IS NULL THEN 1 ELSE 0 END) AS null_amount,
    SUM(CASE WHEN transaction_datetime IS NULL THEN 1 ELSE 0 END) AS null_datetime,
    SUM(CASE WHEN channel IS NULL THEN 1 ELSE 0 END)           AS null_channel,
    -- Calculate the % of rows with any critical null
    ROUND(
        100.0 * SUM(CASE WHEN
            transaction_id IS NULL OR card_id IS NULL OR customer_id IS NULL OR
            merchant_id IS NULL OR transaction_amount IS NULL OR transaction_datetime IS NULL
        THEN 1 ELSE 0 END) / COUNT(*), 2
    )                                                          AS critical_null_pct
FROM fact_transactions;

-- 1.3 Check for duplicate transactions
-- A transaction appearing twice = double-processing risk. Must be zero.
SELECT
    transaction_id,
    COUNT(*) AS duplicate_count
FROM fact_transactions
GROUP BY transaction_id
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC;

-- 1.4 Check transaction amount ranges
-- Business rule: no transaction should be > $50,000 or negative (except refunds)
-- Flag outliers for manual review.
SELECT
    COUNT(*)                                                                AS total_transactions,
    MIN(transaction_amount)                                                 AS min_amount,
    MAX(transaction_amount)                                                 AS max_amount,
    ROUND(AVG(transaction_amount), 2)                                       AS avg_amount,
    PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY transaction_amount)        AS median_amount,
    PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY transaction_amount)        AS p95_amount,
    PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY transaction_amount)        AS p99_amount,
    SUM(CASE WHEN transaction_amount > 50000 THEN 1 ELSE 0 END)            AS suspicious_high_amount,
    SUM(CASE WHEN transaction_amount < 0 AND transaction_type != 'REFUND'
             THEN 1 ELSE 0 END)                                            AS negative_non_refund
FROM fact_transactions;

-- 1.5 Check for invalid category/channel values
-- Catch any data that doesn't match our allowed value lists.
SELECT
    'Invalid channel' AS issue_type,
    channel AS bad_value,
    COUNT(*) AS count
FROM fact_transactions
WHERE channel NOT IN ('IN_STORE','ONLINE','ATM','PHONE','CONTACTLESS')
GROUP BY channel

UNION ALL

SELECT
    'Invalid transaction_type',
    transaction_type,
    COUNT(*)
FROM fact_transactions
WHERE transaction_type NOT IN ('PURCHASE','REFUND','CASH_ADVANCE','BALANCE_INQUIRY')
GROUP BY transaction_type;

-- 1.6 Check for orphaned records (transactions with no matching customer/card/merchant)
-- These records cannot be enriched for model scoring.
SELECT 'Orphaned transactions (no customer match)' AS issue, COUNT(*) AS count
FROM fact_transactions t
LEFT JOIN dim_customers c ON t.customer_id = c.customer_id
WHERE c.customer_id IS NULL

UNION ALL
SELECT 'Orphaned transactions (no card match)', COUNT(*)
FROM fact_transactions t
LEFT JOIN dim_cards cd ON t.card_id = cd.card_id
WHERE cd.card_id IS NULL

UNION ALL
SELECT 'Orphaned transactions (no merchant match)', COUNT(*)
FROM fact_transactions t
LEFT JOIN dim_merchants m ON t.merchant_id = m.merchant_id
WHERE m.merchant_id IS NULL;

-- ============================================================
-- SECTION 2: DATA STANDARDIZATION
-- Fix known issues in the data so it's model-ready.
-- ============================================================

-- 2.1 Standardize channel values to uppercase (handles case inconsistency from CBS)
-- Example: 'online' -> 'ONLINE', 'In_Store' -> 'IN_STORE'
UPDATE fact_transactions
SET channel = UPPER(TRIM(channel))
WHERE channel != UPPER(TRIM(channel));

-- 2.2 Standardize transaction_type to uppercase
UPDATE fact_transactions
SET transaction_type = UPPER(TRIM(transaction_type))
WHERE transaction_type != UPPER(TRIM(transaction_type));

-- 2.3 Set is_international = TRUE wherever merchant_country != 'US' and it's currently wrong
-- This can happen if the CBS populates is_international incorrectly.
UPDATE fact_transactions
SET is_international = TRUE
WHERE merchant_country != 'US'
  AND is_international = FALSE;

-- 2.4 Fix is_declined flag: if response_code is not '00', the transaction was declined
-- Sometimes CBS sends is_declined = FALSE even though the response code shows decline
UPDATE fact_transactions
SET is_declined = TRUE
WHERE response_code != '00'
  AND is_declined = FALSE;

-- 2.5 Set device_id and ip_address_hash to NULL for in-store transactions
-- In-store transactions don't have a device fingerprint. NULL here is correct.
UPDATE fact_transactions
SET device_id = NULL,
    ip_address_hash = NULL
WHERE channel = 'IN_STORE'
  AND (device_id IS NOT NULL OR ip_address_hash IS NOT NULL);

-- 2.6 Update merchant high-risk flag based on current fraud rate
-- Recalculate monthly — any merchant with >2% fraud rate is high-risk.
UPDATE dim_merchants
SET is_high_risk_merchant = TRUE
WHERE fraud_rate_12m > 0.02;

UPDATE dim_merchants
SET is_high_risk_merchant = FALSE
WHERE fraud_rate_12m <= 0.02
  AND is_high_risk_merchant = TRUE;

-- 2.7 Update card status to EXPIRED where expiry date has passed
UPDATE dim_cards
SET card_status = 'EXPIRED',
    is_active   = FALSE
WHERE card_expiry_date < CURRENT_DATE
  AND card_status = 'ACTIVE';

-- ============================================================
-- SECTION 3: DATA VALIDATION POST-CLEANING
-- Run after cleaning to confirm the data is ready for scoring.
-- ============================================================

-- 3.1 Post-cleaning null check
-- After cleaning, critical fields should have 0 nulls.
SELECT
    'PASS' AS status,
    'No critical NULLs found' AS message
WHERE NOT EXISTS (
    SELECT 1 FROM fact_transactions
    WHERE transaction_id IS NULL
       OR card_id IS NULL
       OR customer_id IS NULL
       OR merchant_id IS NULL
       OR transaction_amount IS NULL
       OR transaction_datetime IS NULL
)
UNION ALL
SELECT
    'FAIL',
    'Critical NULL values found — halt processing'
WHERE EXISTS (
    SELECT 1 FROM fact_transactions
    WHERE transaction_id IS NULL
       OR card_id IS NULL
       OR customer_id IS NULL
       OR merchant_id IS NULL
       OR transaction_amount IS NULL
       OR transaction_datetime IS NULL
);

-- 3.2 Post-cleaning duplicate check
SELECT
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS status,
    CASE WHEN COUNT(*) = 0 THEN 'No duplicates found'
         ELSE COUNT(*) || ' duplicate transaction_ids found — investigate'
    END AS message
FROM (
    SELECT transaction_id
    FROM fact_transactions
    GROUP BY transaction_id
    HAVING COUNT(*) > 1
) dups;

-- 3.3 Confirm is_international is correct for all records
SELECT
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS status,
    CASE WHEN COUNT(*) = 0 THEN 'is_international flag is correct'
         ELSE COUNT(*) || ' rows have incorrect is_international flag'
    END AS message
FROM fact_transactions
WHERE merchant_country != 'US' AND is_international = FALSE;

-- 3.4 Final data readiness report
-- This is the gate: if all checks pass, send to scoring pipeline.
SELECT
    COUNT(*)                                                        AS total_records,
    SUM(CASE WHEN t.customer_id = c.customer_id THEN 1 ELSE 0 END) AS matched_customers,
    SUM(CASE WHEN t.card_id = cd.card_id THEN 1 ELSE 0 END)        AS matched_cards,
    SUM(CASE WHEN t.merchant_id = m.merchant_id THEN 1 ELSE 0 END) AS matched_merchants,
    ROUND(100.0 * SUM(CASE WHEN t.customer_id = c.customer_id THEN 1 ELSE 0 END) / COUNT(*), 2) AS customer_match_pct,
    ROUND(100.0 * SUM(CASE WHEN t.card_id = cd.card_id THEN 1 ELSE 0 END) / COUNT(*), 2) AS card_match_pct
FROM fact_transactions t
LEFT JOIN dim_customers c  ON t.customer_id = c.customer_id
LEFT JOIN dim_cards cd     ON t.card_id = cd.card_id
LEFT JOIN dim_merchants m  ON t.merchant_id = m.merchant_id;
