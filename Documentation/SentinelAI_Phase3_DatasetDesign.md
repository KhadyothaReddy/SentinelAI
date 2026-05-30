# SentinelAI — Phase 3: Dataset Design & Data Dictionary

---

## 1. Dataset Architecture Overview

SentinelAI uses a star schema with 5 core tables. The schema is designed to be simple enough to maintain with a small analytics team, and normalized enough to avoid data redundancy and support reliable joins.

```
                    ┌─────────────────┐
                    │   dim_customers │
                    │   (Customer     │
                    │    profiles)    │
                    └────────┬────────┘
                             │
                    ┌────────▼────────────────────┐
                    │    fact_transactions         │
                    │    (Central fact table,      │
                    │     one row per transaction) │
                    └──┬──────────┬───────────┬───┘
                       │          │           │
          ┌────────────▼──┐  ┌───▼──────┐  ┌─▼────────────────┐
          │ dim_merchants  │  │dim_cards │  │fraud_scored_trans │
          │ (Merchant      │  │(Card     │  │(Model output,     │
          │  details)      │  │ details) │  │ scores & flags)   │
          └───────────────┘  └──────────┘  └──────────────────┘
                                                     │
                                           ┌─────────▼─────────┐
                                           │   audit_log        │
                                           │   (Every scoring   │
                                           │    decision)       │
                                           └───────────────────┘
```

**Why star schema?**
In a star schema, all dimension tables connect directly to the fact table. This makes queries fast and simple — you never need more than one JOIN to get from a customer name to a transaction. Power BI also performs best with star schemas.

---

## 2. Table Definitions

### Table 1: fact_transactions
**Business Meaning:** This is the central table. Every single card transaction that passes through FirstEdge's systems gets one row here. Think of it as the bank's transaction ledger translated into an analytics-friendly format.

| Column | Data Type | Nullable | Description |
|--------|-----------|----------|-------------|
| transaction_id | VARCHAR(20) | NOT NULL | Unique identifier for each transaction. Format: TXN + 12 digits. Primary Key. |
| card_id | VARCHAR(16) | NOT NULL | Foreign key to dim_cards. Hashed card number (not the real card number — for security). |
| customer_id | VARCHAR(12) | NOT NULL | Foreign key to dim_customers. |
| merchant_id | VARCHAR(10) | NOT NULL | Foreign key to dim_merchants. |
| transaction_date | DATE | NOT NULL | Calendar date of transaction. |
| transaction_time | TIME | NOT NULL | Exact time the transaction was initiated (bank local time). |
| transaction_datetime | TIMESTAMP | NOT NULL | Combined date + time. Used for velocity calculations. |
| transaction_amount | DECIMAL(12,2) | NOT NULL | Dollar amount of the transaction. Always positive for purchases, negative for refunds. |
| transaction_type | VARCHAR(20) | NOT NULL | Values: PURCHASE, REFUND, CASH_ADVANCE, BALANCE_INQUIRY |
| channel | VARCHAR(20) | NOT NULL | How the transaction occurred: IN_STORE, ONLINE, ATM, PHONE, CONTACTLESS |
| currency_code | CHAR(3) | NOT NULL | ISO 4217 currency code. Mostly USD; foreign currency = higher risk signal. |
| merchant_country | CHAR(2) | NOT NULL | ISO country code of merchant. |
| merchant_state | CHAR(2) | NULL | U.S. state only (null for international). |
| device_id | VARCHAR(30) | NULL | Hashed device fingerprint. NULL for in-store transactions. Used for online fraud detection. |
| ip_address_hash | VARCHAR(64) | NULL | Hashed IP address for online transactions. Null for in-store. |
| is_international | BOOLEAN | NOT NULL | TRUE if merchant country ≠ US. Higher international activity = elevated risk. |
| authorization_code | VARCHAR(10) | NULL | Code returned by card network on approval. NULL if declined. |
| response_code | VARCHAR(5) | NOT NULL | Card network response code. '00' = approved. Other codes = decline reasons. |
| is_declined | BOOLEAN | NOT NULL | TRUE if transaction was declined by network or bank. |
| is_fraud | BOOLEAN | NULL | Ground truth fraud label. TRUE = confirmed fraud. NULL = unknown/under review. |
| fraud_confirmed_date | DATE | NULL | Date fraud was confirmed (via chargeback or investigation). |
| created_at | TIMESTAMP | NOT NULL | When this record was inserted into the database. |

---

### Table 2: dim_customers
**Business Meaning:** One row per customer. Contains demographic and account-level information that helps establish baseline behavior. When a transaction deviates from a customer's normal pattern, that's a fraud signal.

| Column | Data Type | Nullable | Description |
|--------|-----------|----------|-------------|
| customer_id | VARCHAR(12) | NOT NULL | Primary Key. Format: CUST + 8 digits. |
| first_name | VARCHAR(50) | NOT NULL | Customer first name. |
| last_name | VARCHAR(50) | NOT NULL | Customer last name. |
| date_of_birth | DATE | NOT NULL | Used to calculate age. Younger customers have different fraud risk profiles. |
| gender | CHAR(1) | NULL | M/F/N (not disclosed). Included for demographic analysis only. |
| state | CHAR(2) | NOT NULL | Customer's home state (billing address). |
| zip_code | CHAR(5) | NOT NULL | Customer billing ZIP code. |
| email | VARCHAR(100) | NOT NULL | Primary email. Hashed in production; shown as example in dataset. |
| phone | VARCHAR(15) | NOT NULL | Primary phone. |
| account_open_date | DATE | NOT NULL | When the customer's primary account was opened. Newer customers = higher risk. |
| account_type | VARCHAR(20) | NOT NULL | CHECKING, SAVINGS, CREDIT, PREMIUM |
| credit_score | INTEGER | NULL | FICO score at last pull. Range 300–850. Only for credit card customers. |
| annual_income | DECIMAL(12,2) | NULL | Self-reported annual income. |
| credit_limit | DECIMAL(12,2) | NULL | Credit limit (credit card customers only). |
| avg_monthly_spend | DECIMAL(10,2) | NOT NULL | Rolling 12-month average monthly spend. Updated monthly. |
| is_high_value | BOOLEAN | NOT NULL | TRUE if customer is in top 10% by lifetime value. |
| kyc_status | VARCHAR(20) | NOT NULL | Know Your Customer status: VERIFIED, PENDING, FLAGGED |
| is_active | BOOLEAN | NOT NULL | FALSE if account is closed or suspended. |
| created_at | TIMESTAMP | NOT NULL | Record creation timestamp. |

---

### Table 3: dim_cards
**Business Meaning:** A customer can have multiple cards (debit + credit, or multiple credit cards). This table tracks card-level attributes. Card age matters for fraud: new cards used aggressively are a red flag.

| Column | Data Type | Nullable | Description |
|--------|-----------|----------|-------------|
| card_id | VARCHAR(16) | NOT NULL | Primary Key. Hashed card identifier. |
| customer_id | VARCHAR(12) | NOT NULL | Foreign key to dim_customers. |
| card_type | VARCHAR(20) | NOT NULL | DEBIT, CREDIT, PREPAID |
| card_network | VARCHAR(20) | NOT NULL | VISA, MASTERCARD, AMEX, DISCOVER |
| card_issue_date | DATE | NOT NULL | Date card was issued. |
| card_expiry_date | DATE | NOT NULL | Card expiration date. |
| is_active | BOOLEAN | NOT NULL | FALSE if card is cancelled, expired, or reported stolen. |
| is_reported_stolen | BOOLEAN | NOT NULL | TRUE if customer reported card lost/stolen. |
| reported_stolen_date | DATE | NULL | Date card was reported stolen. |
| pin_failed_attempts | INTEGER | NOT NULL | Count of incorrect PIN attempts in last 30 days. Default 0. |
| card_status | VARCHAR(20) | NOT NULL | ACTIVE, SUSPENDED, CANCELLED, EXPIRED |
| created_at | TIMESTAMP | NOT NULL | Record creation. |

---

### Table 4: dim_merchants
**Business Meaning:** Every merchant where a FirstEdge card is used. The Merchant Category Code (MCC) is particularly important — certain merchant categories have historically higher fraud rates (e.g., electronics, jewelry, wire transfers).

| Column | Data Type | Nullable | Description |
|--------|-----------|----------|-------------|
| merchant_id | VARCHAR(10) | NOT NULL | Primary Key. Format: MER + 7 digits. |
| merchant_name | VARCHAR(100) | NOT NULL | Business name. |
| merchant_category_code | CHAR(4) | NOT NULL | Standard MCC code (Visa/MC standard). |
| merchant_category | VARCHAR(50) | NOT NULL | Human-readable category (e.g., GROCERY, ELECTRONICS, JEWELRY). |
| merchant_city | VARCHAR(50) | NULL | City of merchant location. |
| merchant_state | CHAR(2) | NULL | State of merchant (US only). |
| merchant_country | CHAR(2) | NOT NULL | ISO country code. |
| is_online_merchant | BOOLEAN | NOT NULL | TRUE if merchant is primarily online (no physical location). |
| fraud_rate_12m | DECIMAL(5,4) | NULL | Historical fraud rate at this merchant over last 12 months. Updated monthly. |
| is_high_risk_merchant | BOOLEAN | NOT NULL | TRUE if fraud_rate_12m > 0.02 (2%). |
| created_at | TIMESTAMP | NOT NULL | Record creation. |

---

### Table 5: fraud_scored_transactions
**Business Meaning:** This is the output table. After the model runs, every transaction gets a row here with its fraud score, risk tier, and the top contributing factors. This is what analysts and the dashboard consume.

| Column | Data Type | Nullable | Description |
|--------|-----------|----------|-------------|
| score_id | SERIAL | NOT NULL | Primary Key. Auto-increment. |
| transaction_id | VARCHAR(20) | NOT NULL | Foreign key to fact_transactions. |
| score_date | DATE | NOT NULL | Date the score was generated. |
| fraud_risk_score | DECIMAL(5,2) | NOT NULL | Score 0.00–100.00. Higher = higher fraud risk. |
| risk_tier | VARCHAR(10) | NOT NULL | LOW, MEDIUM, HIGH, CRITICAL |
| is_auto_declined | BOOLEAN | NOT NULL | TRUE if transaction was auto-declined based on score. |
| is_queued_for_review | BOOLEAN | NOT NULL | TRUE if sent to analyst review queue. |
| factor_1 | VARCHAR(200) | NULL | Top contributing risk factor (plain English). |
| factor_2 | VARCHAR(200) | NULL | Second contributing risk factor. |
| factor_3 | VARCHAR(200) | NULL | Third contributing risk factor. |
| model_version | VARCHAR(10) | NOT NULL | Which model version was used (e.g., v1.2). |
| analyst_disposition | VARCHAR(30) | NULL | Analyst outcome: CONFIRMED_FRAUD, FALSE_POSITIVE, INVESTIGATING |
| disposition_date | DATE | NULL | When analyst made the disposition. |
| created_at | TIMESTAMP | NOT NULL | Score generation timestamp. |

---

### Table 6: audit_log
**Business Meaning:** Every system action is logged here. Required by OCC for 7-year retention. If a regulator asks "why was transaction X declined on March 3rd?", this table answers the question.

| Column | Data Type | Nullable | Description |
|--------|-----------|----------|-------------|
| log_id | SERIAL | NOT NULL | Primary Key. |
| transaction_id | VARCHAR(20) | NOT NULL | Transaction being logged. |
| event_type | VARCHAR(30) | NOT NULL | INGESTED, SCORED, QUEUED, AUTO_DECLINED, ANALYST_REVIEWED |
| event_timestamp | TIMESTAMP | NOT NULL | When the event occurred. |
| user_id | VARCHAR(20) | NOT NULL | System user or analyst ID who triggered the event. |
| model_version | VARCHAR(10) | NULL | Model version at time of scoring. |
| threshold_applied | DECIMAL(5,2) | NULL | Score threshold used for routing decision. |
| notes | TEXT | NULL | Any free-text notes. |

---

## 3. Key Relationships

| Relationship | Type | Description |
|-------------|------|-------------|
| fact_transactions → dim_customers | Many-to-One | Many transactions per customer |
| fact_transactions → dim_cards | Many-to-One | Many transactions per card |
| fact_transactions → dim_merchants | Many-to-One | Many transactions per merchant |
| fact_transactions → fraud_scored_transactions | One-to-One | One score per transaction |
| fact_transactions → audit_log | One-to-Many | Multiple audit events per transaction |

---

## 4. Sample Data (5 rows per table shown)

### fact_transactions (sample)
```
transaction_id  | customer_id  | card_id          | merchant_id | transaction_date | amount  | channel | is_fraud
TXN000000000001 | CUST00000001 | 4532xxxx1234xxxx | MER0001234  | 2023-11-15       | 142.50  | ONLINE  | FALSE
TXN000000000002 | CUST00000001 | 4532xxxx1234xxxx | MER0005678  | 2023-11-15       | 3,800.00| ONLINE  | TRUE
TXN000000000003 | CUST00000002 | 5412xxxx8765xxxx | MER0009012  | 2023-11-15       | 22.00   | IN_STORE| FALSE
TXN000000000004 | CUST00000003 | 4111xxxx5555xxxx | MER0003456  | 2023-11-16       | 899.99  | ONLINE  | TRUE
TXN000000000005 | CUST00000004 | 3782xxxx0005xxxx | MER0007890  | 2023-11-16       | 45.00   | IN_STORE| FALSE
```

### dim_customers (sample)
```
customer_id  | first_name | last_name | state | account_type | credit_score | avg_monthly_spend | is_high_value
CUST00000001 | Maria      | Rodriguez | TX    | CREDIT       | 742          | 2,340.00          | FALSE
CUST00000002 | James      | Patel     | OK    | CHECKING     | NULL         | 890.00            | FALSE
CUST00000003 | Linda      | Chen      | TX    | PREMIUM      | 805          | 8,120.00          | TRUE
CUST00000004 | Marcus     | Thompson  | NM    | CREDIT       | 618          | 1,200.00          | FALSE
CUST00000005 | Sarah      | Williams  | TX    | SAVINGS      | NULL         | 450.00            | FALSE
```

---

*End of Phase 3 — Dataset Design*
