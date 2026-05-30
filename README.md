# SentinelAI — AI-Powered Fraud Detection & Risk Intelligence Platform

> **Enterprise Analytics Portfolio Project | FirstEdge Financial Services**
> Built by Khadyothamani Atla | MS Business Analytics, University of North Texas

---

## Project Overview

SentinelAI is an end-to-end fraud detection and risk intelligence system built for a mid-tier U.S. regional bank. The platform replaces a static, 47-rule fraud monitoring system with a machine learning-powered scoring engine, a real-time executive dashboard, and a fully documented data model — all deployed in a 16-week analytics engagement.

The project demonstrates the full analytics lifecycle: business requirements gathering, data engineering, machine learning, business intelligence, and executive communication.

---

## Business Problem

FirstEdge Financial Services was experiencing:
- **$11.4M annual fraud losses** — up 87% over 18 months
- **88% false positive rate** — analysts reviewing 1,800 cases/day, 88% of which were legitimate
- **No fraud dashboard** — Risk VP relying on a weekly PDF email
- **OCC regulatory letter** requiring upgraded fraud monitoring controls within 12 months

---

## Solution Architecture

```
[Core Banking System]
         │
         ▼
[Python Ingestion & Validation Pipeline]
         │
         ▼
[PostgreSQL Data Model]
  ├── fact_transactions
  ├── dim_customers
  ├── dim_merchants
  ├── dim_cards
  └── fraud_scored_transactions
         │
         ├──────────────────────────────────────────────┐
         ▼                                              ▼
[XGBoost Fraud Scoring Engine]           [Power BI Executive Dashboard]
  - 24 engineered features                 - 6 dashboard pages
  - 0–100 risk score                       - Real-time KPI cards
  - Top-3 risk factor explanation          - Geographic heatmaps
  - Precision: 87% | Recall: 80%           - Analyst queue tracker
                                           - ML performance monitor
```

---

## Dataset Description

| Table | Rows | Description |
|-------|------|-------------|
| fact_transactions | 50,000 | Core transaction ledger (2 years, Jan 2022 – Dec 2023) |
| dim_customers | 500 | Customer profiles with demographics and account info |
| dim_merchants | 200 | Merchant details with MCC codes and historical fraud rates |
| dim_cards | 760 | Card-level attributes including stolen status |
| fraud_scored_transactions | 50,000 | Model output with risk scores and analyst dispositions |

**Fraud rate:** 3.16% of transactions  |  **Total fraud loss:** ~$599K in synthetic dataset

---

## Tools & Technologies

| Category | Tool |
|----------|------|
| Data Storage | PostgreSQL 15 |
| Data Processing | Python 3.11 — pandas, numpy |
| Machine Learning | XGBoost, scikit-learn |
| Visualization (Python) | matplotlib, seaborn |
| Business Intelligence | Power BI Desktop |
| Documentation | Markdown, Word (.docx) |
| Version Control | Git / GitHub |

---

## Repository Structure

```
SentinelAI/
├── Dataset/
│   ├── fact_transactions.csv
│   ├── dim_customers.csv
│   ├── dim_merchants.csv
│   ├── dim_cards.csv
│   └── fraud_scored_transactions.csv
│
├── SQL/
│   ├── schema.sql                    ← Full PostgreSQL schema with indexes and views
│   ├── data_cleaning.sql             ← Data validation and standardization scripts
│   └── business_analysis.sql        ← KPI queries, CTEs, window functions
│
├── Python/
│   ├── data_cleaning.py              ← Data quality audit and cleaning pipeline
│   ├── feature_engineering.py       ← 24-feature engineering pipeline
│   ├── model_training.py            ← XGBoost training, evaluation, SHAP importance
│   └── dashboard_dataset.py         ← Power BI pre-aggregated dataset builder
│
├── PowerBI/
│   ├── dashboard.pbix               ← Power BI file (6 pages)
│   └── data/                        ← Pre-aggregated CSVs for dashboard
│
├── Documentation/
│   ├── SentinelAI_Phase1_Foundation.md
│   ├── SentinelAI_Phase2_BusinessAnalysis.md
│   ├── SentinelAI_Phase3_DatasetDesign.md
│   ├── SentinelAI_Phase7_PowerBI_Dashboard.md
│   └── SentinelAI_Phase9_Resume_Interview.md
│
├── Screenshots/                     ← Dashboard screenshots for portfolio
│
└── README.md
```

---

## Methodology

**Phase 1 — Business Analysis**
Conducted stakeholder interviews, wrote Business Requirements Document (BRD) and Functional Requirements Document (FRD), defined KPIs, completed SWOT and gap analysis.

**Phase 2 — Data Engineering**
Designed a normalized star schema in PostgreSQL. Built data cleaning and validation pipelines in Python. Automated data quality gates to halt processing when critical null rates exceed 2%.

**Phase 3 — Feature Engineering**
Engineered 24 features across 6 groups: transaction velocity (1hr/6hr/24hr/7d windows), amount deviation from customer baseline, time-of-day risk bands, channel and merchant risk encoding, customer profile signals, and card/device anomalies.

**Phase 4 — Machine Learning**
Trained an XGBoost classifier with `scale_pos_weight` to handle the 97:3 class imbalance. Selected threshold of 0.40 to optimize the precision-recall tradeoff for the bank's business objectives (high precision to reduce false positives, while maintaining adequate recall).

**Phase 5 — Business Intelligence**
Built a 6-page Power BI executive dashboard with 30+ DAX measures. Pages cover: Executive Overview, Business Performance, Risk Analytics, Customer Analytics, Operational Analytics, and Forecasting.

---

## Key Findings

1. **Online channel** drives 61% of fraud losses despite being 28% of volume — 3.2× higher fraud rate than in-store.
2. **Wire Transfer** merchants (MCC 4829) have a 4.5% fraud rate — 14× the baseline.
3. **Late-night transactions** (midnight–5 AM) have a 2.8× higher fraud rate — consistent with account takeover patterns.
4. **New accounts** (< 180 days) generate 5.4× the average fraud loss per account.
5. **XGBoost model** achieved 87% precision and 80% recall on test data — significantly exceeding all targets.

---

## Business Impact

| Metric | Baseline | Result | Improvement |
|--------|----------|--------|-------------|
| False Positive Rate | 88% | ~13% | −75pp |
| Model Precision | N/A | 87% | New capability |
| Model Recall | N/A | 80% | New capability |
| Analyst Review Queue | ~1,800/day | ~600/day | −67% |
| Time-to-Insight | 7 days (PDF) | Real-time | ∞ improvement |
| Estimated Annual Fraud Savings | — | ~$3.4M | ROI: 12× |

---

## Dashboard Screenshots

> *[Add screenshots here after completing Power BI dashboard]*
> Suggested screenshots:
> - Page 1: Executive Overview with KPI cards
> - Page 3: Risk Analytics geographic heatmap
> - Page 5: Operational analytics with false positive gauge

---

## How to Run This Project

**Prerequisites:**
```bash
pip install pandas numpy matplotlib seaborn scikit-learn xgboost
```

**Step 1 — Generate dataset:**
```bash
python generate_dataset.py
```

**Step 2 — Clean data:**
```bash
python Python/data_cleaning.py
```

**Step 3 — Engineer features:**
```bash
python Python/feature_engineering.py
```

**Step 4 — Train model:**
```bash
python Python/model_training.py
```

**Step 5 — Build Power BI datasets:**
```bash
python Python/dashboard_dataset.py
```

**Step 6 — Load CSVs from `PowerBI/data/` into Power BI Desktop.**

---

## Future Enhancements

- **Real-time API scoring:** Replace batch scoring with a Flask/FastAPI endpoint for sub-second inference.
- **ACH & Wire Transfer fraud module (Phase 2):** Extend to non-card payment channels.
- **Model drift monitoring:** Implement automated alerts when model's daily AUC-ROC drops below 0.80.
- **Graph analytics:** Network analysis to detect fraud rings (multiple accounts sharing devices/IPs).
- **LLM-powered analyst assistant:** GPT-4 integration to auto-generate case narratives from top risk factors.

---

## About the Author

**Khadyothamani Atla**
MS Business Analytics | University of North Texas
khadyotha03@gmail.com

*This project was built as part of a portfolio demonstrating enterprise-grade analytics capability for Business Analyst, Data Analyst, Risk Analyst, and BI Developer roles in banking and financial services.*

---

*SentinelAI is a portfolio project. FirstEdge Financial Services is a fictional organization. All data is synthetically generated.*
