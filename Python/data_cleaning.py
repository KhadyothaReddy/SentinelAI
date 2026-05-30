"""
SentinelAI: Data Cleaning Pipeline
===================================
Author: Khadyothamani Atla
Organization: FirstEdge Financial Services - Analytics Team
Description: Loads raw transaction datasets, performs data quality
             checks, cleans and standardizes all fields, and outputs
             a cleaned dataset ready for feature engineering.

Why this matters: Garbage in = garbage out. A model trained on messy
data will produce unreliable fraud scores. This script is the first
gate in the pipeline.
"""

# ─────────────────────────────────────────────
# IMPORTS
# Why each library is used:
# - pandas: Core data manipulation. The workhorse of data analytics in Python.
# - numpy: Numerical operations, especially for handling NaN and statistical functions.
# - matplotlib/seaborn: Visualization for data quality reports.
# - warnings: Suppress non-critical warnings so output is clean.
# ─────────────────────────────────────────────
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
import os
import logging
from datetime import datetime

warnings.filterwarnings('ignore')

# Set up logging so we have a record of every cleaning action taken.
# In production, these logs go to a file so the team can audit what happened.
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
log = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────
DATA_DIR   = 'Dataset/'
OUTPUT_DIR = 'Python/output/'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Business rules for validation
MAX_TRANSACTION_AMOUNT = 50000.0
MIN_TRANSACTION_AMOUNT = 0.01
CRITICAL_NULL_THRESHOLD = 0.02  # 2% max null rate for critical fields before halting


# ─────────────────────────────────────────────
# STEP 1: DATA LOADING
# Why: We load all 5 tables separately and then join them.
# This mirrors how data would arrive from a real database export or ETL process.
# ─────────────────────────────────────────────
def load_data():
    """
    Load all CSV files into pandas DataFrames.
    Each DataFrame mirrors a table in our PostgreSQL schema.
    """
    log.info("Loading datasets from %s", DATA_DIR)

    try:
        transactions = pd.read_csv(DATA_DIR + 'fact_transactions.csv',
                                   parse_dates=['transaction_date', 'transaction_datetime',
                                                'fraud_confirmed_date'])
        customers    = pd.read_csv(DATA_DIR + 'dim_customers.csv',
                                   parse_dates=['date_of_birth', 'account_open_date'])
        merchants    = pd.read_csv(DATA_DIR + 'dim_merchants.csv')
        cards        = pd.read_csv(DATA_DIR + 'dim_cards.csv',
                                   parse_dates=['card_issue_date', 'card_expiry_date',
                                                'reported_stolen_date'])
        scores       = pd.read_csv(DATA_DIR + 'fraud_scored_transactions.csv',
                                   parse_dates=['score_date', 'disposition_date'])
    except FileNotFoundError as e:
        log.error("Dataset file not found: %s", e)
        raise

    log.info("Loaded: transactions=%d, customers=%d, merchants=%d, cards=%d, scores=%d",
             len(transactions), len(customers), len(merchants), len(cards), len(scores))

    return transactions, customers, merchants, cards, scores


# ─────────────────────────────────────────────
# STEP 2: DATA QUALITY AUDIT
# Why: Before cleaning anything, we need to understand WHAT is wrong.
# This function produces a quality report that we save for the BA team.
# ─────────────────────────────────────────────
def data_quality_audit(df, table_name):
    """
    Run a comprehensive data quality audit on a DataFrame.
    Produces metrics for: null rates, duplicate rates, value ranges, data types.
    """
    log.info("Running data quality audit on: %s", table_name)

    report = {
        'table': table_name,
        'total_rows': len(df),
        'total_columns': len(df.columns),
        'duplicate_rows': df.duplicated().sum(),
        'null_summary': df.isnull().sum().to_dict(),
        'null_pct': (df.isnull().sum() / len(df) * 100).round(2).to_dict(),
        'dtypes': df.dtypes.astype(str).to_dict()
    }

    # Print a readable summary
    print(f"\n{'='*60}")
    print(f"  DATA QUALITY AUDIT: {table_name.upper()}")
    print(f"{'='*60}")
    print(f"  Rows: {report['total_rows']:,}  |  Columns: {report['total_columns']}")
    print(f"  Duplicate rows: {report['duplicate_rows']:,}")
    print(f"\n  NULL VALUES (columns with any nulls):")

    for col, null_count in report['null_summary'].items():
        if null_count > 0:
            pct = report['null_pct'][col]
            flag = "⚠ CRITICAL" if pct > 5 else ""
            print(f"    {col:<35} {null_count:>6,} rows  ({pct:>5.1f}%)  {flag}")

    return report


# ─────────────────────────────────────────────
# STEP 3: TRANSACTION CLEANING
# Why: The transactions table is the core dataset. Every cleaning
# decision here is documented so it can be explained to auditors.
# ─────────────────────────────────────────────
def clean_transactions(df):
    """
    Clean the fact_transactions table.
    Returns cleaned DataFrame and a change log.
    """
    log.info("Cleaning fact_transactions (%d rows)", len(df))
    original_count = len(df)
    change_log = []

    # 3.1 Remove exact duplicates
    # Why: A transaction appearing twice would double-count fraud losses.
    dupes = df.duplicated(subset=['transaction_id']).sum()
    if dupes > 0:
        df = df.drop_duplicates(subset=['transaction_id'])
        change_log.append(f"Removed {dupes} duplicate transaction_ids")
        log.warning("Removed %d duplicate transaction_ids", dupes)

    # 3.2 Standardize text fields to uppercase and strip whitespace
    # Why: CBS sometimes sends 'online' or 'Online' instead of 'ONLINE'.
    # Inconsistent casing would split one category into multiple in analysis.
    text_cols = ['channel', 'transaction_type', 'currency_code', 'merchant_country']
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].str.upper().str.strip()
    change_log.append("Standardized text columns to UPPERCASE")

    # 3.3 Fix is_international flag
    # Why: If merchant_country is not 'US', is_international MUST be True.
    # This check catches cases where the CBS flag is wrong.
    wrong_intl = (df['merchant_country'] != 'US') & (df['is_international'] == False)
    count_fixed = wrong_intl.sum()
    df.loc[wrong_intl, 'is_international'] = True
    if count_fixed > 0:
        change_log.append(f"Fixed is_international flag: {count_fixed} rows corrected")

    # 3.4 Fix is_declined flag
    # Why: Response code '00' = approved. Anything else = declined.
    # CBS occasionally sends is_declined = False with a non-00 response code.
    wrong_declined = (df['response_code'] != '00') & (df['is_declined'] == False)
    count_fixed = wrong_declined.sum()
    df.loc[wrong_declined, 'is_declined'] = True
    if count_fixed > 0:
        change_log.append(f"Fixed is_declined flag: {count_fixed} rows corrected")

    # 3.5 Null out device_id and ip_address_hash for in-store transactions
    # Why: In-store transactions don't have a device. These being populated
    # for in-store would falsely indicate online activity.
    in_store_mask = df['channel'] == 'IN_STORE'
    df.loc[in_store_mask, 'device_id'] = np.nan
    df.loc[in_store_mask, 'ip_address_hash'] = np.nan
    change_log.append("Set device_id/ip_address_hash to NULL for IN_STORE transactions")

    # 3.6 Cap extreme transaction amounts
    # Why: Transactions > $50,000 are likely data entry errors or test records.
    # We cap them and flag for manual review rather than dropping them.
    extreme_high = df['transaction_amount'] > MAX_TRANSACTION_AMOUNT
    count_extreme = extreme_high.sum()
    if count_extreme > 0:
        df.loc[extreme_high, 'transaction_amount'] = MAX_TRANSACTION_AMOUNT
        change_log.append(f"Capped {count_extreme} transactions at ${MAX_TRANSACTION_AMOUNT:,.0f}")
        log.warning("Capped %d extreme transaction amounts", count_extreme)

    # 3.7 Remove zero-amount transactions
    # Why: Zero-amount transactions are balance inquiries or system tests.
    # They carry no fraud signal and would distort average amount calculations.
    zero_amount = df['transaction_amount'] == 0
    count_zero = zero_amount.sum()
    df = df[~zero_amount]
    if count_zero > 0:
        change_log.append(f"Removed {count_zero} zero-amount transactions")

    # 3.8 Fill is_fraud = False where it's NULL and transaction is very old (>90 days, no chargeback)
    # Business logic: If a transaction is >90 days old with no fraud confirmation, treat as legitimate.
    cutoff = df['transaction_date'].max() - pd.Timedelta(days=90)
    old_unknown = (df['is_fraud'].isna()) & (df['transaction_date'] < cutoff)
    df.loc[old_unknown, 'is_fraud'] = False
    change_log.append(f"Labeled {old_unknown.sum()} old unlabeled transactions as non-fraud")

    log.info("Transaction cleaning complete. Rows: %d -> %d", original_count, len(df))
    print(f"\n  Transaction Cleaning Summary:")
    for item in change_log:
        print(f"    ✓ {item}")

    return df, change_log


# ─────────────────────────────────────────────
# STEP 4: CUSTOMER DATA CLEANING
# ─────────────────────────────────────────────
def clean_customers(df):
    """Clean dim_customers. Focus on credit score range enforcement and KYC status."""
    log.info("Cleaning dim_customers (%d rows)", len(df))

    # 4.1 Clamp credit scores to valid FICO range
    # Why: A credit score of 900 or 100 is not a valid FICO score.
    # These are data entry errors.
    df['credit_score'] = df['credit_score'].clip(lower=300, upper=850)

    # 4.2 Ensure avg_monthly_spend is non-negative
    df['avg_monthly_spend'] = df['avg_monthly_spend'].clip(lower=0)

    # 4.3 Standardize KYC status
    df['kyc_status'] = df['kyc_status'].str.upper().str.strip()

    # 4.4 Add derived field: customer tenure in days
    # Why: Newer customers have higher fraud risk. This feature goes into ML model.
    reference_date = pd.Timestamp('2024-01-01')
    df['account_tenure_days'] = (reference_date - df['account_open_date']).dt.days

    # 4.5 Add age at analysis date
    df['customer_age'] = (reference_date - df['date_of_birth']).dt.days // 365

    log.info("Customer cleaning complete")
    return df


# ─────────────────────────────────────────────
# STEP 5: MERCHANT DATA CLEANING
# ─────────────────────────────────────────────
def clean_merchants(df):
    """Clean dim_merchants. Enforce fraud rate range and high-risk flag consistency."""

    # 5.1 Clamp fraud rate to [0, 1]
    df['fraud_rate_12m'] = df['fraud_rate_12m'].clip(0, 1)

    # 5.2 Recalculate high-risk flag from actual fraud rate
    # Why: Ensure the flag is always consistent with the rate, not stale.
    df['is_high_risk_merchant'] = df['fraud_rate_12m'] > 0.02

    # 5.3 Standardize category names
    df['merchant_category'] = df['merchant_category'].str.upper().str.strip()

    log.info("Merchant cleaning complete")
    return df


# ─────────────────────────────────────────────
# STEP 6: BUILD MASTER DATASET (JOIN ALL TABLES)
# Why: The ML model and EDA need all features in one flat table.
# We join dimensions onto the fact table — this is the star schema in action.
# ─────────────────────────────────────────────
def build_master_dataset(transactions, customers, merchants, cards):
    """
    Join all dimension tables onto fact_transactions to create
    a single flat master dataset for modeling and analysis.
    """
    log.info("Building master dataset via joins...")

    master = transactions.merge(
        customers[['customer_id','state','account_type','credit_score',
                   'avg_monthly_spend','is_high_value','kyc_status',
                   'account_tenure_days','customer_age']],
        on='customer_id', how='left'
    ).merge(
        merchants[['merchant_id','merchant_category','merchant_category_code',
                   'merchant_country','is_online_merchant','fraud_rate_12m',
                   'is_high_risk_merchant']],
        on='merchant_id', how='left'
    ).merge(
        cards[['card_id','card_type','card_network','is_reported_stolen','pin_failed_attempts']],
        on='card_id', how='left'
    )

    log.info("Master dataset built: %d rows × %d columns", len(master), len(master.columns))
    return master


# ─────────────────────────────────────────────
# STEP 7: CRITICAL NULL CHECK (GATE)
# Why: Before the pipeline proceeds, we verify that critical
# columns are clean. If they aren't, we STOP and raise an alert.
# This prevents bad data from reaching the scoring model.
# ─────────────────────────────────────────────
def critical_null_check(df):
    """
    Gate function: checks that critical fields meet null rate threshold.
    Raises ValueError if critical nulls exceed 2% (configurable).
    """
    critical_cols = ['transaction_id', 'customer_id', 'card_id', 'merchant_id',
                     'transaction_amount', 'transaction_datetime', 'channel']

    print(f"\n  Critical Null Gate Check:")
    all_pass = True
    for col in critical_cols:
        null_rate = df[col].isnull().mean()
        status = "PASS" if null_rate <= CRITICAL_NULL_THRESHOLD else "FAIL"
        if status == "FAIL":
            all_pass = False
        print(f"    {col:<35} {null_rate*100:>5.2f}%  [{status}]")

    if not all_pass:
        raise ValueError(
            f"Critical null threshold ({CRITICAL_NULL_THRESHOLD*100}%) exceeded. "
            "Halt processing and investigate data source."
        )
    print(f"\n  All critical null checks PASSED. Proceeding to feature engineering.")


# ─────────────────────────────────────────────
# MAIN EXECUTION
# ─────────────────────────────────────────────
def main():
    print("\n" + "="*60)
    print("  SENTINELAI — DATA CLEANING PIPELINE")
    print(f"  Run: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)

    # Load
    transactions, customers, merchants, cards, scores = load_data()

    # Audit
    for df, name in [(transactions, 'fact_transactions'),
                     (customers, 'dim_customers'),
                     (merchants, 'dim_merchants')]:
        data_quality_audit(df, name)

    # Clean
    transactions, txn_log = clean_transactions(transactions)
    customers  = clean_customers(customers)
    merchants  = clean_merchants(merchants)

    # Build master
    master = build_master_dataset(transactions, customers, merchants, cards)

    # Gate check
    critical_null_check(master)

    # Save
    out_path = OUTPUT_DIR + 'master_clean.csv'
    master.to_csv(out_path, index=False)
    log.info("Saved cleaned master dataset: %s (%d rows)", out_path, len(master))

    print(f"\n  Output saved: {out_path}")
    print(f"  Final dataset: {len(master):,} rows × {len(master.columns)} columns")
    print(f"  Fraud rate: {master['is_fraud'].mean()*100:.2f}%")
    print(f"  Fraud cases: {master['is_fraud'].sum():,}")
    print("\n  Pipeline complete. Ready for feature engineering.\n")

    return master


if __name__ == '__main__':
    master = main()
