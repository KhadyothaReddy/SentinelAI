-- ============================================================
-- SentinelAI: Fraud Detection & Risk Intelligence Platform
-- File: schema.sql
-- Author: Khadyothamani Atla
-- Organization: FirstEdge Financial Services (Analytics Team)
-- Description: Complete PostgreSQL schema for SentinelAI
-- ============================================================

-- Drop existing tables if re-running (order matters due to FK constraints)
DROP TABLE IF EXISTS audit_log CASCADE;
DROP TABLE IF EXISTS fraud_scored_transactions CASCADE;
DROP TABLE IF EXISTS fact_transactions CASCADE;
DROP TABLE IF EXISTS dim_cards CASCADE;
DROP TABLE IF EXISTS dim_merchants CASCADE;
DROP TABLE IF EXISTS dim_customers CASCADE;

-- ============================================================
-- TABLE: dim_customers
-- Purpose: One row per customer. Holds demographic and account
--          profile data used to establish behavioral baselines.
-- ============================================================
CREATE TABLE dim_customers (
    customer_id         VARCHAR(12)     NOT NULL,
    first_name          VARCHAR(50)     NOT NULL,
    last_name           VARCHAR(50)     NOT NULL,
    date_of_birth       DATE            NOT NULL,
    gender              CHAR(1)         NULL,               -- M / F / N
    state               CHAR(2)         NOT NULL,
    zip_code            CHAR(5)         NOT NULL,
    email               VARCHAR(100)    NOT NULL,
    phone               VARCHAR(15)     NOT NULL,
    account_open_date   DATE            NOT NULL,
    account_type        VARCHAR(20)     NOT NULL,           -- CHECKING, SAVINGS, CREDIT, PREMIUM
    credit_score        INTEGER         NULL                -- FICO 300-850; NULL for non-credit
                        CHECK (credit_score BETWEEN 300 AND 850 OR credit_score IS NULL),
    annual_income       DECIMAL(12,2)   NULL,
    credit_limit        DECIMAL(12,2)   NULL,
    avg_monthly_spend   DECIMAL(10,2)   NOT NULL DEFAULT 0,
    is_high_value       BOOLEAN         NOT NULL DEFAULT FALSE,
    kyc_status          VARCHAR(20)     NOT NULL DEFAULT 'PENDING',  -- VERIFIED, PENDING, FLAGGED
    is_active           BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMP       NOT NULL DEFAULT NOW(),

    -- Primary Key
    CONSTRAINT pk_customers PRIMARY KEY (customer_id),
    -- Ensure account type is one of the allowed values
    CONSTRAINT chk_account_type CHECK (account_type IN ('CHECKING','SAVINGS','CREDIT','PREMIUM')),
    -- KYC status must be valid
    CONSTRAINT chk_kyc_status CHECK (kyc_status IN ('VERIFIED','PENDING','FLAGGED'))
);

-- Index on state for geographic analysis queries
CREATE INDEX idx_customers_state ON dim_customers(state);
-- Index on account_type for segmentation
CREATE INDEX idx_customers_account_type ON dim_customers(account_type);

-- ============================================================
-- TABLE: dim_merchants
-- Purpose: One row per merchant. MCC and fraud rate data
--          enable merchant-level risk profiling.
-- ============================================================
CREATE TABLE dim_merchants (
    merchant_id             VARCHAR(10)     NOT NULL,
    merchant_name           VARCHAR(100)    NOT NULL,
    merchant_category_code  CHAR(4)         NOT NULL,   -- Standard 4-digit MCC
    merchant_category       VARCHAR(50)     NOT NULL,   -- Human-readable (GROCERY, ELECTRONICS, etc.)
    merchant_city           VARCHAR(50)     NULL,
    merchant_state          CHAR(2)         NULL,
    merchant_country        CHAR(2)         NOT NULL DEFAULT 'US',
    is_online_merchant      BOOLEAN         NOT NULL DEFAULT FALSE,
    fraud_rate_12m          DECIMAL(5,4)    NULL        -- Fraud rate 0.0000 to 1.0000
                            CHECK (fraud_rate_12m BETWEEN 0 AND 1 OR fraud_rate_12m IS NULL),
    is_high_risk_merchant   BOOLEAN         NOT NULL DEFAULT FALSE,
    created_at              TIMESTAMP       NOT NULL DEFAULT NOW(),

    CONSTRAINT pk_merchants PRIMARY KEY (merchant_id)
);

CREATE INDEX idx_merchants_category ON dim_merchants(merchant_category_code);
CREATE INDEX idx_merchants_country ON dim_merchants(merchant_country);
CREATE INDEX idx_merchants_high_risk ON dim_merchants(is_high_risk_merchant);

-- ============================================================
-- TABLE: dim_cards
-- Purpose: One row per card. A customer can have multiple cards.
--          Card-level attributes like stolen status are critical
--          for business rule enforcement.
-- ============================================================
CREATE TABLE dim_cards (
    card_id                 VARCHAR(16)     NOT NULL,   -- Hashed card identifier
    customer_id             VARCHAR(12)     NOT NULL,
    card_type               VARCHAR(20)     NOT NULL,   -- DEBIT, CREDIT, PREPAID
    card_network            VARCHAR(20)     NOT NULL,   -- VISA, MASTERCARD, AMEX, DISCOVER
    card_issue_date         DATE            NOT NULL,
    card_expiry_date        DATE            NOT NULL,
    is_active               BOOLEAN         NOT NULL DEFAULT TRUE,
    is_reported_stolen      BOOLEAN         NOT NULL DEFAULT FALSE,
    reported_stolen_date    DATE            NULL,
    pin_failed_attempts     INTEGER         NOT NULL DEFAULT 0,
    card_status             VARCHAR(20)     NOT NULL DEFAULT 'ACTIVE',  -- ACTIVE, SUSPENDED, CANCELLED, EXPIRED
    created_at              TIMESTAMP       NOT NULL DEFAULT NOW(),

    CONSTRAINT pk_cards PRIMARY KEY (card_id),
    CONSTRAINT fk_cards_customer FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
    CONSTRAINT chk_card_type CHECK (card_type IN ('DEBIT','CREDIT','PREPAID')),
    CONSTRAINT chk_card_status CHECK (card_status IN ('ACTIVE','SUSPENDED','CANCELLED','EXPIRED')),
    -- If card is reported stolen, stolen date must exist
    CONSTRAINT chk_stolen_date CHECK (
        (is_reported_stolen = FALSE) OR
        (is_reported_stolen = TRUE AND reported_stolen_date IS NOT NULL)
    )
);

CREATE INDEX idx_cards_customer ON dim_cards(customer_id);
CREATE INDEX idx_cards_status ON dim_cards(card_status);
CREATE INDEX idx_cards_stolen ON dim_cards(is_reported_stolen);

-- ============================================================
-- TABLE: fact_transactions
-- Purpose: Central fact table. One row per transaction.
--          This is the primary analytics surface — all KPI
--          queries start here.
-- ============================================================
CREATE TABLE fact_transactions (
    transaction_id          VARCHAR(20)     NOT NULL,
    card_id                 VARCHAR(16)     NOT NULL,
    customer_id             VARCHAR(12)     NOT NULL,
    merchant_id             VARCHAR(10)     NOT NULL,
    transaction_date        DATE            NOT NULL,
    transaction_time        TIME            NOT NULL,
    transaction_datetime    TIMESTAMP       NOT NULL,
    transaction_amount      DECIMAL(12,2)   NOT NULL
                            CHECK (transaction_amount != 0),   -- Amount must be non-zero
    transaction_type        VARCHAR(20)     NOT NULL DEFAULT 'PURCHASE',
    channel                 VARCHAR(20)     NOT NULL,
    currency_code           CHAR(3)         NOT NULL DEFAULT 'USD',
    merchant_country        CHAR(2)         NOT NULL DEFAULT 'US',
    merchant_state          CHAR(2)         NULL,
    device_id               VARCHAR(30)     NULL,               -- NULL for in-store
    ip_address_hash         VARCHAR(64)     NULL,               -- NULL for in-store
    is_international        BOOLEAN         NOT NULL DEFAULT FALSE,
    authorization_code      VARCHAR(10)     NULL,               -- NULL if declined
    response_code           VARCHAR(5)      NOT NULL DEFAULT '00',
    is_declined             BOOLEAN         NOT NULL DEFAULT FALSE,
    is_fraud                BOOLEAN         NULL,               -- NULL = unknown; TRUE = confirmed
    fraud_confirmed_date    DATE            NULL,
    created_at              TIMESTAMP       NOT NULL DEFAULT NOW(),

    -- Primary Key
    CONSTRAINT pk_transactions PRIMARY KEY (transaction_id),

    -- Foreign Keys
    CONSTRAINT fk_txn_card     FOREIGN KEY (card_id)     REFERENCES dim_cards(card_id),
    CONSTRAINT fk_txn_customer FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
    CONSTRAINT fk_txn_merchant FOREIGN KEY (merchant_id) REFERENCES dim_merchants(merchant_id),

    -- Business Rules
    CONSTRAINT chk_txn_type CHECK (
        transaction_type IN ('PURCHASE','REFUND','CASH_ADVANCE','BALANCE_INQUIRY')
    ),
    CONSTRAINT chk_channel CHECK (
        channel IN ('IN_STORE','ONLINE','ATM','PHONE','CONTACTLESS')
    ),
    -- If fraud is confirmed, confirmed date must exist
    CONSTRAINT chk_fraud_date CHECK (
        (is_fraud IS NULL OR is_fraud = FALSE) OR
        (is_fraud = TRUE AND fraud_confirmed_date IS NOT NULL)
    )
);

-- Performance indexes for common query patterns
CREATE INDEX idx_txn_customer   ON fact_transactions(customer_id);
CREATE INDEX idx_txn_card       ON fact_transactions(card_id);
CREATE INDEX idx_txn_merchant   ON fact_transactions(merchant_id);
CREATE INDEX idx_txn_date       ON fact_transactions(transaction_date);
CREATE INDEX idx_txn_datetime   ON fact_transactions(transaction_datetime);
CREATE INDEX idx_txn_fraud      ON fact_transactions(is_fraud);
CREATE INDEX idx_txn_amount     ON fact_transactions(transaction_amount);
CREATE INDEX idx_txn_channel    ON fact_transactions(channel);

-- ============================================================
-- TABLE: fraud_scored_transactions
-- Purpose: Model output table. One row per scored transaction.
--          Contains fraud risk score, tier, and top risk factors.
--          This is the primary input for analyst review and
--          the Power BI dashboard.
-- ============================================================
CREATE TABLE fraud_scored_transactions (
    score_id                SERIAL          NOT NULL,
    transaction_id          VARCHAR(20)     NOT NULL,
    score_date              DATE            NOT NULL DEFAULT CURRENT_DATE,
    fraud_risk_score        DECIMAL(5,2)    NOT NULL
                            CHECK (fraud_risk_score BETWEEN 0 AND 100),
    risk_tier               VARCHAR(10)     NOT NULL,
    is_auto_declined        BOOLEAN         NOT NULL DEFAULT FALSE,
    is_queued_for_review    BOOLEAN         NOT NULL DEFAULT FALSE,
    factor_1                VARCHAR(200)    NULL,
    factor_2                VARCHAR(200)    NULL,
    factor_3                VARCHAR(200)    NULL,
    model_version           VARCHAR(10)     NOT NULL DEFAULT 'v1.0',
    analyst_disposition     VARCHAR(30)     NULL,   -- CONFIRMED_FRAUD, FALSE_POSITIVE, INVESTIGATING
    disposition_date        DATE            NULL,
    created_at              TIMESTAMP       NOT NULL DEFAULT NOW(),

    CONSTRAINT pk_scores PRIMARY KEY (score_id),
    CONSTRAINT fk_scores_txn FOREIGN KEY (transaction_id) REFERENCES fact_transactions(transaction_id),
    CONSTRAINT uq_scores_txn UNIQUE (transaction_id),  -- One score per transaction
    CONSTRAINT chk_risk_tier CHECK (risk_tier IN ('LOW','MEDIUM','HIGH','CRITICAL')),
    CONSTRAINT chk_disposition CHECK (
        analyst_disposition IN ('CONFIRMED_FRAUD','FALSE_POSITIVE','INVESTIGATING') OR analyst_disposition IS NULL
    )
);

CREATE INDEX idx_scores_date    ON fraud_scored_transactions(score_date);
CREATE INDEX idx_scores_tier    ON fraud_scored_transactions(risk_tier);
CREATE INDEX idx_scores_txn     ON fraud_scored_transactions(transaction_id);

-- ============================================================
-- TABLE: audit_log
-- Purpose: Immutable event log. Every system action writes
--          a record here. 7-year retention required by OCC.
-- ============================================================
CREATE TABLE audit_log (
    log_id              SERIAL          NOT NULL,
    transaction_id      VARCHAR(20)     NOT NULL,
    event_type          VARCHAR(30)     NOT NULL,   -- INGESTED, SCORED, QUEUED, AUTO_DECLINED, ANALYST_REVIEWED
    event_timestamp     TIMESTAMP       NOT NULL DEFAULT NOW(),
    user_id             VARCHAR(20)     NOT NULL,
    model_version       VARCHAR(10)     NULL,
    threshold_applied   DECIMAL(5,2)    NULL,
    notes               TEXT            NULL,

    CONSTRAINT pk_audit PRIMARY KEY (log_id),
    CONSTRAINT fk_audit_txn FOREIGN KEY (transaction_id) REFERENCES fact_transactions(transaction_id),
    CONSTRAINT chk_event_type CHECK (
        event_type IN ('INGESTED','SCORED','QUEUED','AUTO_DECLINED','ANALYST_REVIEWED','DATA_QUALITY_FAIL')
    )
);

CREATE INDEX idx_audit_txn       ON audit_log(transaction_id);
CREATE INDEX idx_audit_timestamp ON audit_log(event_timestamp);
CREATE INDEX idx_audit_event     ON audit_log(event_type);

-- ============================================================
-- VIEWS: Pre-built views for common dashboard queries
-- ============================================================

-- View 1: Full transaction detail with all dimension lookups
-- Use this instead of writing the same JOINs over and over
CREATE VIEW vw_transaction_detail AS
SELECT
    t.transaction_id,
    t.transaction_datetime,
    t.transaction_date,
    t.transaction_amount,
    t.transaction_type,
    t.channel,
    t.is_international,
    t.is_declined,
    t.is_fraud,

    c.customer_id,
    c.first_name || ' ' || c.last_name   AS customer_name,
    c.state                               AS customer_state,
    c.account_type,
    c.credit_score,
    c.avg_monthly_spend,
    c.is_high_value,

    cd.card_type,
    cd.card_network,
    cd.is_reported_stolen,

    m.merchant_name,
    m.merchant_category,
    m.merchant_category_code,
    m.merchant_country,
    m.is_high_risk_merchant,

    s.fraud_risk_score,
    s.risk_tier,
    s.is_auto_declined,
    s.is_queued_for_review,
    s.factor_1,
    s.factor_2,
    s.factor_3,
    s.model_version,
    s.analyst_disposition

FROM fact_transactions t
LEFT JOIN dim_customers c   ON t.customer_id  = c.customer_id
LEFT JOIN dim_cards cd      ON t.card_id      = cd.card_id
LEFT JOIN dim_merchants m   ON t.merchant_id  = m.merchant_id
LEFT JOIN fraud_scored_transactions s ON t.transaction_id = s.transaction_id;

-- View 2: Daily fraud summary for executive dashboard
CREATE VIEW vw_daily_fraud_summary AS
SELECT
    t.transaction_date,
    COUNT(*)                                                    AS total_transactions,
    SUM(t.transaction_amount)                                   AS total_transaction_volume,
    SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END)         AS confirmed_fraud_count,
    SUM(CASE WHEN t.is_fraud = TRUE THEN t.transaction_amount ELSE 0 END) AS fraud_loss_amount,
    SUM(CASE WHEN s.risk_tier = 'HIGH' THEN 1 ELSE 0 END)      AS high_risk_count,
    SUM(CASE WHEN s.risk_tier = 'CRITICAL' THEN 1 ELSE 0 END)  AS critical_risk_count,
    SUM(CASE WHEN s.is_queued_for_review THEN 1 ELSE 0 END)     AS queued_for_review_count,
    SUM(CASE WHEN s.analyst_disposition = 'FALSE_POSITIVE' THEN 1 ELSE 0 END) AS false_positive_count,
    ROUND(
        100.0 * SUM(CASE WHEN s.analyst_disposition = 'FALSE_POSITIVE' THEN 1 ELSE 0 END) /
        NULLIF(SUM(CASE WHEN s.is_queued_for_review THEN 1 ELSE 0 END), 0),
    2)                                                          AS false_positive_rate_pct
FROM fact_transactions t
LEFT JOIN fraud_scored_transactions s ON t.transaction_id = s.transaction_id
GROUP BY t.transaction_date
ORDER BY t.transaction_date DESC;

-- ============================================================
-- COMMENTS: Document the schema for future maintainers
-- ============================================================
COMMENT ON TABLE fact_transactions IS 'Central fact table. One row per card transaction. All KPI queries start here.';
COMMENT ON TABLE dim_customers IS 'Customer dimension. One row per customer. Join on customer_id.';
COMMENT ON TABLE dim_merchants IS 'Merchant dimension. One row per merchant. Includes MCC and fraud rate.';
COMMENT ON TABLE dim_cards IS 'Card dimension. One row per card. A customer can have multiple cards.';
COMMENT ON TABLE fraud_scored_transactions IS 'Model output. One row per scored transaction. Contains risk score, tier, and top risk factors.';
COMMENT ON TABLE audit_log IS 'Immutable event log. 7-year OCC retention requirement. Never delete from this table.';
