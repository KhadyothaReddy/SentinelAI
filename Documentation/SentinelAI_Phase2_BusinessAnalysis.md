# SentinelAI — Phase 2: Business Analysis

---

## 1. Business Requirements Document (BRD)

**Document Version:** 1.3
**Author:** Khadyothamani Atla, Analytics Consultant
**Reviewed by:** Priya Nair, Director of Analytics
**Approved by:** Sarah Mendez, CRO
**Date:** January 15, 2024
**Status:** Approved

---

### 1.1 Purpose
This BRD defines the business requirements for SentinelAI — a fraud detection and risk intelligence platform for FirstEdge Financial Services. It serves as the authoritative reference for all project work and the basis for acceptance criteria.

### 1.2 Business Requirements

**BR-01: Fraud Scoring**
The system shall assign a real-time fraud risk score (0–100) to every card transaction processed by FirstEdge. Scores above a configurable threshold (default: 75) shall automatically route the transaction to the fraud review queue.

**BR-02: False Positive Reduction**
The system shall reduce the false positive rate from the current 88% to below 55% within 90 days of production deployment, without reducing fraud recall below 75%.

**BR-03: Executive Dashboard**
The system shall provide a Power BI dashboard accessible to the Risk VP, VP of Fraud Operations, and the analytics team. The dashboard shall refresh no less than once every 24 hours and shall display fraud trends, KPIs, customer risk profiles, and operational metrics.

**BR-04: Fraud Data Model**
All fraud-related data shall be stored in a standardized PostgreSQL schema. The schema shall support at minimum 24 months of transaction history and shall include full audit trail capabilities.

**BR-05: Analyst Workflow Integration**
The system shall produce a daily fraud review file (CSV export) that integrates with the existing case management workflow used by fraud analysts. No changes to analyst tooling are required beyond consuming this file.

**BR-06: Model Explainability**
For every high-risk transaction (score ≥ 75), the system shall provide the top 3 contributing risk factors in plain English (e.g., "Transaction velocity exceeded 5× average," "New device used," "Geography mismatch"). This is required for regulatory compliance and analyst decision-making.

**BR-07: Audit Trail**
The system shall log every scoring decision, including the model version, score, threshold applied, and disposition (auto-decline, queue, approve). Logs shall be retained for a minimum of 7 years per OCC requirements.

**BR-08: Data Quality**
The system shall include automated data validation checks. Any batch with more than 2% missing values in critical fields (transaction amount, card number hash, merchant category code) shall be flagged and held for manual data review before scoring.

---

## 2. Functional Requirements Document (FRD)

### 2.1 Data Ingestion Requirements

**FR-01:** The system shall ingest daily transaction batch files from the core banking system (CBS) in CSV format.
**FR-02:** The system shall validate file structure, field completeness, and value ranges before processing.
**FR-03:** The system shall log ingestion results (row count, validation pass/fail, processing time) to an audit table.

### 2.2 Data Processing Requirements

**FR-04:** The system shall clean and standardize transaction data according to defined business rules (see Section 10 of this document).
**FR-05:** The system shall engineer the following features for each transaction:
  - Transaction velocity (1hr, 6hr, 24hr, 7-day)
  - Merchant category deviation score
  - Geographic distance from last transaction
  - Device fingerprint match flag
  - Time-of-day risk band
  - Customer average transaction amount deviation
  - Card utilization ratio

### 2.3 Scoring Requirements

**FR-06:** The system shall apply the trained XGBoost fraud scoring model to every transaction in the daily batch.
**FR-07:** The system shall output a risk score (0–100) and a risk tier (Low / Medium / High / Critical) for each transaction.
**FR-08:** The system shall support threshold configuration without code redeployment (threshold stored in config table).

### 2.4 Output Requirements

**FR-09:** The system shall write scored transactions to the `fraud_scored_transactions` table.
**FR-10:** The system shall generate a daily review file (`fraud_review_YYYYMMDD.csv`) containing all High and Critical transactions.
**FR-11:** The system shall update the Power BI source dataset by 6:00 AM daily.

### 2.5 Reporting Requirements

**FR-12:** The Power BI dashboard shall include the following pages:
  - Page 1: Executive Overview
  - Page 2: Business Performance
  - Page 3: Risk Analytics
  - Page 4: Customer Analytics
  - Page 5: Operational Analytics
  - Page 6: Forecasting & Insights

---

## 3. User Stories

**Epic: Fraud Detection**

- **US-01** — As a fraud analyst, I want to see a ranked list of today's high-risk transactions so that I can prioritize my review queue and focus on the most likely fraud cases.
- **US-02** — As a fraud analyst, I want to see the top 3 risk factors for each flagged transaction so that I can quickly determine whether to decline, hold, or approve without reading the full account history.
- **US-03** — As a fraud analyst, I want to filter the review queue by risk score, transaction amount, and merchant category so that I can organize my workflow efficiently.

**Epic: Risk Leadership**

- **US-04** — As the VP of Fraud Operations, I want to see daily fraud KPIs on a live dashboard so that I do not have to wait until Monday morning for a PDF report.
- **US-05** — As the CRO, I want to see fraud loss trends by month, product, and geography so that I can identify where risk is growing and allocate resources accordingly.
- **US-06** — As the CRO, I want to see the model's performance metrics (precision, recall, F1) so that I can assess whether the system is performing as expected.

**Epic: Compliance**

- **US-07** — As the Compliance Director, I want every model scoring decision to be logged with a timestamp, model version, and rationale so that I can produce a complete audit trail for the OCC.
- **US-08** — As the Compliance Director, I want to be alerted when the model's false positive rate exceeds the defined threshold so that we can investigate before it becomes a regulatory issue.

**Epic: Data Engineering**

- **US-09** — As a data engineer, I want the ingestion pipeline to validate data quality automatically so that bad data does not corrupt the fraud scores.
- **US-10** — As a data engineer, I want all schema changes to be versioned and documented so that the system is maintainable long-term.

---

## 4. Use Cases

### UC-01: Daily Transaction Scoring

**Actor:** Automated System (batch job)
**Precondition:** Daily transaction file received from CBS
**Main Flow:**
1. System receives transaction batch file
2. System validates file structure and data quality
3. System applies data cleaning and feature engineering
4. System applies XGBoost scoring model
5. System writes scored transactions to database
6. System generates review file for analysts
7. System updates Power BI data source

**Alternate Flow — Data Quality Failure:**
- If validation fails, system logs error and sends alert email to data engineering team. Batch is held. Manual review required before reprocessing.

### UC-02: Analyst Fraud Review

**Actor:** Fraud Analyst
**Precondition:** Daily review file generated
**Main Flow:**
1. Analyst opens daily review CSV in case management system
2. Analyst reviews flagged transactions sorted by risk score (highest first)
3. Analyst reviews risk factor explanations for each transaction
4. Analyst marks transaction as: Confirmed Fraud / False Positive / Needs Investigation
5. Analyst decision is logged and fed back to model retraining pipeline (monthly)

### UC-03: Executive Dashboard Review

**Actor:** VP Fraud Operations, CRO
**Precondition:** Dashboard refreshed (daily at 6 AM)
**Main Flow:**
1. Executive opens Power BI dashboard
2. Reviews Page 1 (Executive Overview) for top-line KPIs
3. Drills into specific pages based on business questions
4. Exports relevant charts for weekly risk committee meeting

---

## 5. Stakeholder Analysis

| Stakeholder | Power | Interest | Strategy | Key Concern |
|-------------|-------|----------|----------|-------------|
| CRO | High | High | Manage Closely | ROI, regulatory risk |
| VP Fraud Ops | High | High | Manage Closely | Analyst workflow impact |
| Director of Analytics | High | High | Manage Closely | Technical quality |
| Fraud Analysts (3) | Low | High | Keep Informed | Ease of use, workload |
| IT / Data Eng | Medium | Medium | Keep Satisfied | Integration complexity |
| Compliance | High | Medium | Keep Satisfied | Audit trail, model explainability |
| OCC | High | Low | Monitor | Regulatory letter response |
| Customer Experience | Medium | Low | Monitor | False decline rate |

---

## 6. Gap Analysis

| Area | Current State | Desired State | Gap | Priority |
|------|--------------|---------------|-----|----------|
| Fraud Detection | 47 static rules, no ML | ML-scored + rules hybrid | No scoring model exists | Critical |
| False Positive Rate | 88% | <55% | 33pp reduction needed | Critical |
| Fraud Dashboard | Weekly PDF email | Real-time Power BI dashboard | No BI infrastructure for fraud | High |
| Data Model | Ad hoc tables, no standards | Normalized PostgreSQL schema | Schema and dictionary missing | High |
| Model Explainability | None | Top-3 factors per transaction | Zero explainability today | High |
| Audit Trail | Manual spreadsheet | Automated log table | Incomplete, non-reproducible | Medium |
| Feature Engineering | None | 7 engineered features | No feature pipeline exists | High |
| Analyst Tools | Excel-based | Integrated review file | No systematic integration | Medium |

---

## 7. SWOT Analysis

### Strengths
- Strong historical transaction data (2 years, 50M+ records)
- Experienced fraud analyst team with domain knowledge
- CRO sponsorship ensures budget and access
- Analytics team has SQL and Python capability (building)
- Clear ROI case makes stakeholder buy-in easier

### Weaknesses
- First ML project for the analytics team — learning curve exists
- No existing data engineering pipeline; everything being built from scratch
- Legacy SAS environment creates integration friction
- Fraud label quality in historical data is imperfect (~5% labeling uncertainty)

### Opportunities
- OCC requirement creates urgency that clears bureaucratic delays
- ML model can be extended to ACH, wire, and loan fraud (Phase 2+)
- Dashboard infrastructure, once built, can serve other risk domains
- Success here positions the analytics team for a larger mandate

### Threats
- Fraud patterns shift continuously — model can go stale quickly without retraining
- False positive reduction may temporarily reduce fraud catch rate (precision-recall tradeoff)
- IT infrastructure changes (CBS upgrade planned for Q3 2024) may disrupt data pipeline
- Vendor risk: if the data engineering team is pulled onto another project, timeline slips

---

## 8. Risk Assessment

| Risk | Probability | Impact | Severity | Mitigation |
|------|-------------|--------|----------|------------|
| Model underperforms (precision < 0.75) | Medium | High | High | Use ensemble approach; tune aggressively; set conservative threshold |
| Data quality issues in historical labels | High | Medium | High | Manual audit of 5% label uncertainty; use semi-supervised techniques |
| IT delays in data pipeline | Medium | High | High | Build batch file fallback; use manual CSV ingestion as interim |
| Analyst resistance to new workflow | Low | Medium | Low | Involve analysts in UAT; conduct training sessions |
| CBS upgrade disrupts data feed | Low | High | Medium | Document current schema; plan migration testing |
| OCC review before project completion | Low | High | Medium | Prepare interim progress report for CRO |
| Model explainability not accepted by compliance | Low | Medium | Low | Use SHAP values; validate format with compliance early |

---

## 9. Process Flow

```
[Core Banking System]
       |
       v
[Daily Transaction Batch File (CSV)]
       |
       v
[Data Ingestion & Validation Layer]
  - File structure check
  - Null/missing value check
  - Value range validation
       |
       v (pass)           --> (fail) --> [Alert: Data Engineering Team]
       v
[Data Cleaning & Standardization]
  - Dedup, format standardize
  - Merchant category normalization
       |
       v
[Feature Engineering]
  - Velocity features (1hr, 6hr, 24hr, 7d)
  - Geographic risk
  - Device match
  - Amount deviation
  - Time-of-day band
       |
       v
[XGBoost Fraud Scoring Model]
  - Output: Risk Score (0-100)
  - Output: Risk Tier (Low/Med/High/Critical)
  - Output: Top-3 Contributing Factors
       |
       v
[Fraud Scored Transactions Table (PostgreSQL)]
       |
       +----> [Daily Review CSV] --> [Analyst Queue]
       |
       +----> [Power BI Dataset] --> [Executive Dashboard]
       |
       +----> [Audit Log Table]
```

---

## 10. Business Rules

**BR-RULE-01:** Any transaction > $5,000 from a new merchant (first appearance in 12 months) automatically receives a minimum risk score of 40, regardless of model output.

**BR-RULE-02:** Any transaction from a card reported lost/stolen within the last 72 hours is automatically classified as Critical (score = 100) and declined without human review.

**BR-RULE-03:** Transactions in the Low tier (score 0–30) are auto-approved without analyst review.

**BR-RULE-04:** Transactions in the Medium tier (score 31–60) are approved with a flag in the system for batch review.

**BR-RULE-05:** Transactions in the High tier (score 61–75) are routed to analyst review queue.

**BR-RULE-06:** Transactions in the Critical tier (score 76–100) are auto-held pending analyst or automated decision.

**BR-RULE-07:** A single card that generates more than 5 High/Critical scores within 24 hours triggers an account-level review alert.

**BR-RULE-08:** If the model's daily false positive rate exceeds 65%, an automated alert is sent to the Director of Analytics for model health investigation.

---

## 11. Assumptions

- A-01: Historical transaction data from Jan 2022–Dec 2023 is available and contains fraud labels (confirmed/not confirmed).
- A-02: The core banking system will continue to generate daily transaction files in the existing CSV format until CBS upgrade in Q3 2024.
- A-03: Power BI Pro licenses are available for all dashboard users (estimated 8 users).
- A-04: The fraud analyst team will complete UAT within 2 weeks of delivery.
- A-05: Model retraining will occur monthly using analyst feedback (confirmed fraud / false positive dispositions).
- A-06: The PostgreSQL database will be provisioned on the bank's existing cloud infrastructure (Azure).
- A-07: The existing fraud labels in historical data are at least 95% accurate.

---

## 12. Constraints

- C-01: Project must be completed within 16 weeks (Q1–Q2 FY2024).
- C-02: Budget is capped at $280,000 (includes analyst time, infrastructure, and tooling).
- C-03: No real-time API integration in Phase 1 — batch scoring only.
- C-04: All data must remain on-premise or within the bank's Azure tenant; no third-party cloud storage.
- C-05: Model must be explainable — black-box models without interpretability will not be approved by Compliance.
- C-06: The solution must be documented to a standard that allows another analyst to maintain it without the original author.

---

*End of Phase 2 — Business Analysis*
