"""
SentinelAI: Feature Engineering Pipeline
==========================================
Author: Khadyothamani Atla
Organization: FirstEdge Financial Services - Analytics Team
Description: Engineers all features used by the XGBoost fraud scoring
             model. Each feature has a business justification.

Key principle: Every feature here represents a real fraud signal
identified by the fraud analyst team through domain expertise.
We're not just throwing columns at the model — each one has a
business reason for being there.
"""

import pandas as pd
import numpy as np
import warnings
import logging
import os

warnings.filterwarnings('ignore')
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')
log = logging.getLogger(__name__)

DATA_PATH  = 'Python/output/master_clean.csv'
OUTPUT_DIR = 'Python/output/'
os.makedirs(OUTPUT_DIR, exist_ok=True)


def load_clean_data():
    """Load the cleaned master dataset from the cleaning pipeline."""
    log.info("Loading cleaned master dataset...")
    df = pd.read_csv(DATA_PATH, parse_dates=['transaction_datetime', 'transaction_date'])
    log.info("Loaded %d rows × %d columns", len(df), len(df.columns))
    return df


# ─────────────────────────────────────────────────────────────
# FEATURE GROUP 1: TRANSACTION VELOCITY FEATURES
#
# Business Justification:
# Fraudsters often rapidly make multiple transactions once they
# have a stolen card. A customer making 8 transactions in 1 hour
# when their typical pattern is 2 per day is a strong fraud signal.
# ─────────────────────────────────────────────────────────────
def engineer_velocity_features(df):
    """
    Calculate transaction velocity for each transaction:
    - Count of transactions from same customer in last 1hr, 6hr, 24hr, 7 days
    - Sum of amounts from same customer in last 24hr

    These are rolling window aggregations sorted by time within each customer.
    """
    log.info("Engineering velocity features...")

    # Sort by customer and time — required for rolling calculations
    df = df.sort_values(['customer_id', 'transaction_datetime']).reset_index(drop=True)
    df['transaction_datetime'] = pd.to_datetime(df['transaction_datetime'])
    df = df.set_index('transaction_datetime')

    velocity_results = []

    # Group by customer and compute rolling counts
    # Why rolling? Because we want "in the last N hours before THIS transaction"
    for customer_id, group in df.groupby('customer_id'):
        # Count transactions in last 1 hour (3600 seconds)
        group['txn_count_1hr'] = group['transaction_id'].rolling(
            window='1h', min_periods=1
        ).count().astype(int) - 1  # Subtract 1 to exclude current transaction

        # Count transactions in last 6 hours
        group['txn_count_6hr'] = group['transaction_id'].rolling(
            window='6h', min_periods=1
        ).count().astype(int) - 1

        # Count transactions in last 24 hours
        group['txn_count_24hr'] = group['transaction_id'].rolling(
            window='24h', min_periods=1
        ).count().astype(int) - 1

        # Count transactions in last 7 days
        group['txn_count_7d'] = group['transaction_id'].rolling(
            window='7D', min_periods=1
        ).count().astype(int) - 1

        # Sum of amounts in last 24 hours (including current)
        group['amount_sum_24hr'] = group['transaction_amount'].rolling(
            window='24h', min_periods=1
        ).sum()

        velocity_results.append(group)

    df = pd.concat(velocity_results).reset_index()

    # Clip to 0 minimum (rolling can sometimes produce -1 for first record)
    for col in ['txn_count_1hr', 'txn_count_6hr', 'txn_count_24hr', 'txn_count_7d']:
        df[col] = df[col].clip(lower=0)

    log.info("Velocity features engineered.")
    return df


# ─────────────────────────────────────────────────────────────
# FEATURE GROUP 2: AMOUNT DEVIATION FEATURES
#
# Business Justification:
# Fraudsters often test a card with a small amount, then make a
# large purchase. A $3,800 transaction from a customer whose
# average is $140 is suspicious. We measure HOW FAR each
# transaction is from the customer's normal pattern.
# ─────────────────────────────────────────────────────────────
def engineer_amount_features(df):
    """
    Calculate how much each transaction deviates from the customer's
    average spending patterns.
    """
    log.info("Engineering amount deviation features...")

    # Deviation ratio: how many times larger is this transaction vs. average?
    # Example: avg = $200, amount = $1,000 → ratio = 5.0 (5× the average)
    df['amount_to_avg_ratio'] = (
        df['transaction_amount'] / df['avg_monthly_spend'].replace(0, np.nan)
    ).fillna(1.0).clip(upper=50)  # Cap at 50× to limit outlier influence

    # Log-transform of amount — helps the model handle the wide range of amounts
    # Why log? Transaction amounts span $0.01 to $50,000. Log compression
    # prevents large amounts from dominating the model.
    df['log_transaction_amount'] = np.log1p(df['transaction_amount'])

    # Flag: is this transaction more than 3x the customer's average?
    # This is a simple binary fraud indicator (1 = yes, 0 = no)
    df['is_high_amount_vs_avg'] = (df['amount_to_avg_ratio'] > 3.0).astype(int)

    log.info("Amount features engineered.")
    return df


# ─────────────────────────────────────────────────────────────
# FEATURE GROUP 3: TIME-BASED FEATURES
#
# Business Justification:
# Fraud has a strong time-of-day pattern. Account takeover fraud
# often happens at 2 AM when the customer is unlikely to notice.
# Weekend fraud rates also differ from weekday rates.
# ─────────────────────────────────────────────────────────────
def engineer_time_features(df):
    """
    Extract temporal features from transaction datetime.
    """
    log.info("Engineering time features...")

    df['transaction_datetime'] = pd.to_datetime(df['transaction_datetime'])

    # Hour of day (0-23)
    df['hour_of_day'] = df['transaction_datetime'].dt.hour

    # Day of week (0=Monday, 6=Sunday)
    df['day_of_week'] = df['transaction_datetime'].dt.dayofweek

    # Is weekend? (Saturday=5, Sunday=6)
    df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)

    # Time band — categorizes the hour into risk bands
    # Based on historical fraud analysis: late night has 2.8× higher fraud rate
    def time_band(hour):
        if 0 <= hour <= 5:   return 3   # Late night — highest risk
        elif 6 <= hour <= 11: return 1  # Morning — lowest risk
        elif 12 <= hour <= 17: return 2  # Afternoon — medium risk
        else: return 2                  # Evening — medium risk

    df['time_risk_band'] = df['hour_of_day'].apply(time_band)

    # Is late night? Binary flag for the highest-risk hours
    df['is_late_night'] = ((df['hour_of_day'] >= 0) & (df['hour_of_day'] <= 5)).astype(int)

    log.info("Time features engineered.")
    return df


# ─────────────────────────────────────────────────────────────
# FEATURE GROUP 4: CHANNEL & MERCHANT RISK FEATURES
#
# Business Justification:
# Online transactions have a 1.5× higher fraud rate than in-store.
# Certain merchant categories (wire transfers, jewelry, electronics)
# are consistently targeted by fraudsters.
# ─────────────────────────────────────────────────────────────
def engineer_channel_merchant_features(df):
    """
    Encode channel and merchant category risk.
    """
    log.info("Engineering channel and merchant features...")

    # Encode channel as numeric risk level
    # These weights are derived from historical fraud rate analysis
    channel_risk_map = {
        'IN_STORE': 1,
        'CONTACTLESS': 2,
        'ATM': 3,
        'PHONE': 3,
        'ONLINE': 4,
    }
    df['channel_risk_score'] = df['channel'].map(channel_risk_map).fillna(2)

    # High-risk merchant category flag
    # Already computed in cleaning, just ensure it's binary integer
    df['is_high_risk_merchant'] = df['is_high_risk_merchant'].fillna(False).astype(int)

    # International transaction flag (integer for model)
    df['is_international_int'] = df['is_international'].astype(int)

    # Merchant fraud rate — direct signal
    # Fill nulls with category average, not zero
    df['fraud_rate_12m'] = df['fraud_rate_12m'].fillna(df['fraud_rate_12m'].median())

    log.info("Channel/merchant features engineered.")
    return df


# ─────────────────────────────────────────────────────────────
# FEATURE GROUP 5: CUSTOMER PROFILE FEATURES
#
# Business Justification:
# A customer's credit score, account age, and KYC status all
# correlate with fraud risk. Newer accounts and flagged KYC
# status are elevated risk signals.
# ─────────────────────────────────────────────────────────────
def engineer_customer_features(df):
    """
    Encode customer-level risk signals.
    """
    log.info("Engineering customer profile features...")

    # Credit score — normalize to 0-1 range
    # Impute with median for non-credit customers where score is null
    median_score = df['credit_score'].median()
    df['credit_score_norm'] = (
        df['credit_score'].fillna(median_score) - 300
    ) / (850 - 300)  # Scale to [0, 1]

    # KYC risk: Flagged = 3 (high risk), Pending = 2, Verified = 1
    kyc_risk_map = {'VERIFIED': 1, 'PENDING': 2, 'FLAGGED': 3}
    df['kyc_risk_score'] = df['kyc_status'].map(kyc_risk_map).fillna(2)

    # Account tenure risk: newer accounts = higher risk
    # Tenure < 180 days = very new (high risk)
    df['account_tenure_days'] = df['account_tenure_days'].fillna(365)
    df['is_new_account'] = (df['account_tenure_days'] < 180).astype(int)

    # Card stolen flag
    df['is_reported_stolen_int'] = df['is_reported_stolen'].fillna(False).astype(int)

    # PIN failure flag (any failed PIN = elevated risk)
    df['has_pin_failures'] = (df['pin_failed_attempts'].fillna(0) > 0).astype(int)

    # High-value customer (lower fraud tolerance, needs extra protection)
    df['is_high_value_int'] = df['is_high_value'].fillna(False).astype(int)

    log.info("Customer features engineered.")
    return df


# ─────────────────────────────────────────────────────────────
# FEATURE GROUP 6: CARD & DEVICE FEATURES
# ─────────────────────────────────────────────────────────────
def engineer_card_device_features(df):
    """Encode card type and device signals."""

    # Is this an online transaction without a device fingerprint?
    # This is anomalous and could indicate a scripted/automated attack.
    df['online_no_device'] = (
        (df['channel'] == 'ONLINE') & (df['device_id'].isna())
    ).astype(int)

    # Card type encoding
    card_type_risk = {'DEBIT': 1, 'CREDIT': 2, 'PREPAID': 3}
    df['card_type_risk'] = df['card_type'].map(card_type_risk).fillna(2)

    return df


# ─────────────────────────────────────────────────────────────
# FINAL FEATURE SELECTION
# Choose only the features that go into the model.
# Keeping the feature list focused prevents overfitting.
# ─────────────────────────────────────────────────────────────
MODEL_FEATURES = [
    # Velocity
    'txn_count_1hr', 'txn_count_6hr', 'txn_count_24hr', 'txn_count_7d',
    'amount_sum_24hr',
    # Amount
    'log_transaction_amount', 'amount_to_avg_ratio', 'is_high_amount_vs_avg',
    # Time
    'hour_of_day', 'is_weekend', 'time_risk_band', 'is_late_night',
    # Channel/Merchant
    'channel_risk_score', 'is_high_risk_merchant', 'is_international_int',
    'fraud_rate_12m',
    # Customer
    'credit_score_norm', 'kyc_risk_score', 'is_new_account',
    'is_reported_stolen_int', 'has_pin_failures', 'is_high_value_int',
    # Card/Device
    'online_no_device', 'card_type_risk',
]

TARGET = 'is_fraud'


def main():
    print("\n" + "="*60)
    print("  SENTINELAI — FEATURE ENGINEERING PIPELINE")
    print("="*60)

    df = load_clean_data()

    # Run each feature group
    df = engineer_velocity_features(df)
    df = engineer_amount_features(df)
    df = engineer_time_features(df)
    df = engineer_channel_merchant_features(df)
    df = engineer_customer_features(df)
    df = engineer_card_device_features(df)

    # Verify all features exist
    missing = [f for f in MODEL_FEATURES if f not in df.columns]
    if missing:
        raise ValueError(f"Missing features after engineering: {missing}")

    # Save feature matrix
    feature_df = df[['transaction_id'] + MODEL_FEATURES + [TARGET]].copy()
    # Ensure target is binary integer
    feature_df[TARGET] = feature_df[TARGET].fillna(False).astype(int)

    out_path = OUTPUT_DIR + 'feature_matrix.csv'
    feature_df.to_csv(out_path, index=False)

    print(f"\n  Feature matrix saved: {out_path}")
    print(f"  Shape: {feature_df.shape}")
    print(f"  Features: {len(MODEL_FEATURES)}")
    print(f"  Fraud cases: {feature_df[TARGET].sum():,} ({feature_df[TARGET].mean()*100:.2f}%)")
    print(f"\n  Feature summary:")
    for feat in MODEL_FEATURES:
        print(f"    {feat:<35} null={feature_df[feat].isnull().sum():>4}  "
              f"mean={feature_df[feat].mean():.3f}")

    return feature_df


if __name__ == '__main__':
    feature_df = main()
