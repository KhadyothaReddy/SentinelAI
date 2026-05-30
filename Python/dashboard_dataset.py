"""
SentinelAI: Dashboard Dataset Preparation
==========================================
Author: Khadyothamani Atla
Organization: FirstEdge Financial Services - Analytics Team
Description: Prepares all aggregated datasets that feed the
             Power BI dashboard. Instead of connecting Power BI
             directly to 50,000 rows, we pre-aggregate to fast,
             purpose-built tables for each dashboard page.

Why pre-aggregate?
Power BI works fastest when it queries small, clean summary tables.
Pre-aggregating in Python also means we can apply complex logic
(like velocity calculations) that DAX would struggle with.
"""

import pandas as pd
import numpy as np
import warnings
import logging
import os

warnings.filterwarnings('ignore')
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')
log = logging.getLogger(__name__)

DATA_DIR   = 'Dataset/'
OUTPUT_DIR = 'PowerBI/data/'
os.makedirs(OUTPUT_DIR, exist_ok=True)


def load_all():
    """Load all raw datasets."""
    txn   = pd.read_csv(DATA_DIR + 'fact_transactions.csv',
                        parse_dates=['transaction_date','transaction_datetime'])
    cust  = pd.read_csv(DATA_DIR + 'dim_customers.csv')
    merch = pd.read_csv(DATA_DIR + 'dim_merchants.csv')
    cards = pd.read_csv(DATA_DIR + 'dim_cards.csv')
    scores = pd.read_csv(DATA_DIR + 'fraud_scored_transactions.csv')
    return txn, cust, merch, cards, scores


def build_master(txn, cust, merch, scores):
    """Build the flat master join for all subsequent aggregations."""
    df = (txn
          .merge(cust[['customer_id','state','account_type','credit_score',
                        'avg_monthly_spend','is_high_value','kyc_status']], on='customer_id', how='left')
          .merge(merch[['merchant_id','merchant_category','merchant_category_code',
                         'merchant_country','is_high_risk_merchant','fraud_rate_12m']], on='merchant_id', how='left')
          .merge(scores[['transaction_id','fraud_risk_score','risk_tier',
                          'is_queued_for_review','analyst_disposition','factor_1']], on='transaction_id', how='left')
         )
    df['month'] = df['transaction_date'].dt.to_period('M').astype(str)
    df['hour']  = df['transaction_datetime'].dt.hour
    df['is_fraud'] = df['is_fraud'].fillna(False).astype(bool)
    return df


# ─── PAGE 1: Executive Overview ───────────────────────────────
def build_executive_summary(df):
    """Daily KPI rollup for the executive scorecard cards."""
    daily = df.groupby('transaction_date').agg(
        total_transactions   = ('transaction_id', 'count'),
        total_volume         = ('transaction_amount', 'sum'),
        fraud_cases          = ('is_fraud', 'sum'),
        fraud_loss           = ('transaction_amount', lambda x: x[df.loc[x.index,'is_fraud']].sum()),
        high_risk_count      = ('risk_tier', lambda x: (x.isin(['HIGH','CRITICAL'])).sum()),
        queued_count         = ('is_queued_for_review', 'sum'),
        false_positive_count = ('analyst_disposition', lambda x: (x=='FALSE_POSITIVE').sum()),
    ).reset_index()

    daily['fraud_rate_pct'] = (daily['fraud_cases'] / daily['total_transactions'] * 100).round(4)
    daily['false_positive_rate'] = (
        daily['false_positive_count'] /
        daily['queued_count'].replace(0, np.nan) * 100
    ).round(2)

    daily.to_csv(OUTPUT_DIR + 'pbi_executive_daily.csv', index=False)
    log.info("Executive daily summary: %d rows", len(daily))


# ─── PAGE 2: Business Performance ────────────────────────────
def build_monthly_performance(df):
    """Monthly fraud trend for bar and line charts."""
    monthly = df.groupby('month').agg(
        total_transactions = ('transaction_id', 'count'),
        total_volume       = ('transaction_amount', 'sum'),
        fraud_cases        = ('is_fraud', 'sum'),
        fraud_loss         = ('transaction_amount', lambda x: x[df.loc[x.index,'is_fraud']].sum()),
        avg_ticket         = ('transaction_amount', 'mean'),
    ).reset_index()

    monthly['fraud_rate_pct'] = (monthly['fraud_cases'] / monthly['total_transactions'] * 100).round(4)
    monthly['mom_fraud_change_pct'] = monthly['fraud_loss'].pct_change() * 100

    monthly.to_csv(OUTPUT_DIR + 'pbi_monthly_performance.csv', index=False)
    log.info("Monthly performance: %d months", len(monthly))


# ─── PAGE 3: Risk Analytics ─────────────────────────────────
def build_risk_analytics(df):
    """Fraud by channel, merchant, geography, and time."""

    # By channel
    channel = df.groupby('channel').agg(
        total = ('transaction_id','count'),
        fraud = ('is_fraud','sum'),
        loss  = ('transaction_amount', lambda x: x[df.loc[x.index,'is_fraud']].sum()),
    ).reset_index()
    channel['fraud_rate_pct'] = (channel['fraud']/channel['total']*100).round(4)
    channel.to_csv(OUTPUT_DIR + 'pbi_fraud_by_channel.csv', index=False)

    # By merchant category
    merch_cat = df.groupby('merchant_category').agg(
        total = ('transaction_id','count'),
        fraud = ('is_fraud','sum'),
        loss  = ('transaction_amount', lambda x: x[df.loc[x.index,'is_fraud']].sum()),
    ).reset_index()
    merch_cat['fraud_rate_pct'] = (merch_cat['fraud']/merch_cat['total']*100).round(4)
    merch_cat = merch_cat.sort_values('fraud_rate_pct', ascending=False)
    merch_cat.to_csv(OUTPUT_DIR + 'pbi_fraud_by_merchant.csv', index=False)

    # By state (geographic heatmap)
    state = df.groupby('state').agg(
        total = ('transaction_id','count'),
        fraud = ('is_fraud','sum'),
        loss  = ('transaction_amount', lambda x: x[df.loc[x.index,'is_fraud']].sum()),
    ).reset_index()
    state['fraud_rate_pct'] = (state['fraud']/state['total']*100).round(4)
    state.to_csv(OUTPUT_DIR + 'pbi_fraud_by_state.csv', index=False)

    # By hour of day
    hourly = df.groupby('hour').agg(
        total = ('transaction_id','count'),
        fraud = ('is_fraud','sum'),
    ).reset_index()
    hourly['fraud_rate_pct'] = (hourly['fraud']/hourly['total']*100).round(4)
    hourly.to_csv(OUTPUT_DIR + 'pbi_fraud_by_hour.csv', index=False)

    log.info("Risk analytics datasets saved.")


# ─── PAGE 4: Customer Analytics ─────────────────────────────
def build_customer_analytics(df):
    """Customer-level fraud profile for the top-N risky customers table."""
    cust_agg = df.groupby('customer_id').agg(
        total_txn    = ('transaction_id','count'),
        total_spend  = ('transaction_amount','sum'),
        fraud_count  = ('is_fraud','sum'),
        fraud_loss   = ('transaction_amount', lambda x: x[df.loc[x.index,'is_fraud']].sum()),
        state        = ('state','first'),
        account_type = ('account_type','first'),
        credit_score = ('credit_score','first'),
        is_high_value= ('is_high_value','first'),
        avg_score    = ('fraud_risk_score','mean'),
    ).reset_index()

    cust_agg['fraud_rate_pct'] = (cust_agg['fraud_count']/cust_agg['total_txn']*100).round(2)
    cust_agg['risk_tier'] = pd.cut(
        cust_agg['fraud_count'],
        bins=[-1,0,1,4,999],
        labels=['CLEAN','LOW RISK','MEDIUM RISK','HIGH RISK']
    )
    cust_agg.to_csv(OUTPUT_DIR + 'pbi_customer_risk.csv', index=False)
    log.info("Customer analytics: %d customers", len(cust_agg))


# ─── PAGE 5: Operational Analytics ──────────────────────────
def build_operational_analytics(df):
    """Analyst queue metrics and model tier distribution."""
    tier_dist = df.groupby(['month','risk_tier']).agg(
        count = ('transaction_id','count'),
    ).reset_index().dropna()
    tier_dist.to_csv(OUTPUT_DIR + 'pbi_tier_distribution.csv', index=False)

    disposition = df[df['analyst_disposition'].notna()].groupby('analyst_disposition').agg(
        count = ('transaction_id','count'),
    ).reset_index()
    disposition.to_csv(OUTPUT_DIR + 'pbi_analyst_disposition.csv', index=False)

    log.info("Operational analytics datasets saved.")


# ─── PAGE 6: Top High-Risk Transactions (Review Feed) ────────
def build_high_risk_feed(df):
    """Top 500 highest-risk transactions for the analyst review feed."""
    feed = (df[df['risk_tier'].isin(['HIGH','CRITICAL'])]
            [['transaction_id','transaction_date','transaction_amount',
              'channel','merchant_category','state','fraud_risk_score',
              'risk_tier','analyst_disposition','factor_1','is_fraud']]
            .sort_values('fraud_risk_score', ascending=False)
            .head(500))
    feed.to_csv(OUTPUT_DIR + 'pbi_high_risk_feed.csv', index=False)
    log.info("High-risk feed: %d transactions", len(feed))


def main():
    print("\n" + "="*60)
    print("  SENTINELAI — POWER BI DATASET PREPARATION")
    print("="*60)

    txn, cust, merch, cards, scores = load_all()
    df = build_master(txn, cust, merch, scores)

    log.info("Master dataset: %d rows", len(df))

    build_executive_summary(df)
    build_monthly_performance(df)
    build_risk_analytics(df)
    build_customer_analytics(df)
    build_operational_analytics(df)
    build_high_risk_feed(df)

    print(f"\n  All Power BI datasets saved to: {OUTPUT_DIR}")
    print("  Files created:")
    for f in os.listdir(OUTPUT_DIR):
        size = os.path.getsize(OUTPUT_DIR+f)
        print(f"    {f:<45} {size/1024:.1f} KB")
    print("\n  Import these CSVs into Power BI Desktop as data sources.\n")


if __name__ == '__main__':
    main()
