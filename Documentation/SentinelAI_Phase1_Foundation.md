# SentinelAI — Phase 1: Project Foundation

---

## Project Name
**SentinelAI: AI-Powered Fraud Detection & Risk Intelligence Platform**

**Organization:** FirstEdge Financial Services (fictional mid-tier U.S. bank, $18B AUM)
**Project Type:** Enterprise Analytics — Fraud Risk & Transaction Intelligence
**Analyst:** Khadyothamani Atla, Junior Analytics Consultant
**Project Duration:** Q1–Q2 FY2024 (16 weeks)
**Tools:** SQL (PostgreSQL), Python, Power BI, Excel

---

## 1. Executive Summary

FirstEdge Financial Services processes approximately 4.2 million debit and credit card transactions per month across 380,000 active customer accounts. Over the past 18 months, the bank's fraud losses climbed from $6.1M to $11.4M annually — an 87% increase driven by a surge in card-not-present (CNP) fraud, account takeover (ATO) attacks, and synthetic identity fraud.

The existing rule-based fraud monitoring system flags roughly 1,800 transactions per day for manual review. Of those, fewer than 12% are confirmed fraud — meaning analysts spend 88% of their time on false positives. This inefficiency costs the bank approximately $2.3M per year in analyst labor, in addition to customer friction from legitimate transactions being declined.

SentinelAI replaces this reactive, rules-only approach with a hybrid intelligence system: a machine learning risk-scoring engine layered on top of enhanced business rules, fed into a real-time Power BI executive dashboard. The goal is to catch more fraud with fewer false positives, reduce manual review volume by 40%, and give the risk leadership team a unified view of fraud trends, customer exposure, and operational performance.

This is not a research experiment. It is a business system designed to generate measurable ROI from day one.

---

## 2. Business Problem Statement

**Current situation:**
FirstEdge's fraud detection is built on 47 static business rules written between 2018 and 2021. These rules were designed for a different fraud landscape and have not been retrained or updated since their initial deployment.

**What is breaking down:**
- Rules are binary — a transaction either passes or fails. There is no risk gradient or confidence score.
- High false positive rate (88%) burns analyst capacity and frustrates customers whose legitimate transactions are declined.
- Fraud patterns evolve faster than rules can be manually updated.
- There is no consolidated view of fraud exposure by geography, product, channel, or customer segment.
- The Risk VP has no real-time dashboard — she reviews a PDF report emailed every Monday morning.

**What this costs the business:**
- $11.4M in annual fraud losses (and growing)
- $2.3M in wasted analyst hours on false positives
- Estimated $1.8M in lost revenue from declined-but-legitimate transactions that result in customer churn
- Regulatory pressure from OCC and CFPB on inadequate fraud monitoring controls

**The core problem:** FirstEdge is fighting a dynamic, intelligent fraud ecosystem with a static, rule-based system designed for 2018.

---

## 3. Project Background

In Q4 FY2023, FirstEdge's Chief Risk Officer (CRO) commissioned a fraud diagnostic study after the bank received a supervisory letter from the OCC flagging "inadequate real-time monitoring controls." The diagnostic, conducted by the internal analytics team, revealed:

- The fraud detection system had not been updated in 26 months
- Fraud velocity (fraud attempts per 1,000 transactions) had increased by 34% year-over-year
- The bank had no ML capability for fraud scoring
- The existing BI environment had no fraud-specific dashboards

The CRO approved a 16-week analytics project to design, build, and deploy SentinelAI. The project was scoped to cover transaction fraud only (not loan fraud or AML) in its first phase, with a planned Phase 2 expansion.

---

## 4. Enterprise Scenario

FirstEdge Financial Services is a regional bank headquartered in Dallas, TX, with branches across Texas, Oklahoma, and New Mexico. It operates under a dual charter — state-chartered bank supervised by both state regulators and the OCC.

The fraud analytics team sits within the Enterprise Risk Management (ERM) division and reports to the Chief Risk Officer. The analytics team currently consists of three analysts using Excel and a legacy SAS environment. SentinelAI is the team's first Python and Power BI project.

The SentinelAI project is being driven by three forces simultaneously:
1. **Business pressure**: Fraud losses threatening profitability
2. **Regulatory pressure**: OCC supervisory letter requiring improvements within 12 months
3. **Competitive pressure**: Fintech competitors like Chime and SoFi use real-time ML fraud scoring; legacy banks that cannot match this will lose customers

---

## 5. Business Objectives

| # | Objective | Target |
|---|-----------|--------|
| BO-01 | Reduce annual fraud losses | From $11.4M to under $8M (30% reduction) |
| BO-02 | Reduce false positive rate | From 88% to under 55% |
| BO-03 | Reduce manual review queue | By 40% within 90 days of deployment |
| BO-04 | Deliver real-time fraud intelligence dashboard | Live within 60 days |
| BO-05 | Build ML fraud risk scoring model | Precision ≥ 0.85, Recall ≥ 0.78 |
| BO-06 | Create standardized fraud data model | Documented, reproducible, audit-ready |
| BO-07 | Improve analyst productivity | Each analyst reviews 30% fewer false positives |
| BO-08 | Achieve regulatory compliance | Pass next OCC review cycle |

---

## 6. Stakeholders

| Stakeholder | Role | Interest | Influence |
|-------------|------|----------|-----------|
| Sarah Mendez | Chief Risk Officer (CRO) | Project sponsor; regulatory accountability | High |
| James Okafor | VP of Fraud Operations | Day-to-day owner of fraud review | High |
| Priya Nair | Director of Analytics | Technical oversight | High |
| Fraud Analyst Team (×3) | End users of fraud queue | Reduced false positives | Medium |
| IT / Data Engineering | Data pipeline, infrastructure | System integration | Medium |
| Compliance & Legal | Regulatory reporting | Audit trail, model explainability | High |
| Customer Experience | Customer impact of declines | False positive reduction | Medium |
| OCC Examiner | External regulator | Monitoring controls adequacy | High |

---

## 7. Project Scope

**In Scope:**
- Card-present and card-not-present transaction fraud detection
- Debit and credit card transactions (Jan 2022 – Dec 2023 historical data)
- Customer-level risk profiling
- Real-time Power BI fraud monitoring dashboard (6 pages)
- ML fraud risk scoring model (XGBoost)
- SQL data model (PostgreSQL)
- Python data pipeline and EDA
- BRD, FRD, and Final Report documentation

**Out of Scope (Phase 2):**
- ACH/wire transfer fraud
- Loan origination fraud
- Anti-Money Laundering (AML) analytics
- Real-time API integration (batch scoring only in Phase 1)
- Mobile app fraud

---

## 8. Success Metrics

| Metric | Baseline | Target | Measurement Method |
|--------|----------|--------|--------------------|
| Fraud Loss ($) | $11.4M/year | <$8M/year | Monthly P&L report |
| False Positive Rate | 88% | <55% | Fraud queue audit |
| Model Precision | N/A | ≥0.85 | ML evaluation |
| Model Recall | N/A | ≥0.78 | ML evaluation |
| F1 Score | N/A | ≥0.81 | ML evaluation |
| Manual Review Volume | ~1,800/day | <1,100/day | Queue system log |
| Dashboard Adoption | 0% | 100% risk team | Access log |
| Time-to-Insight | 7 days (weekly PDF) | Real-time | Dashboard availability |

---

## 9. Key Performance Indicators (KPIs)

**Fraud Detection KPIs**
- Fraud Detection Rate (FDR): % of actual fraud cases caught
- False Positive Rate (FPR): % of legitimate transactions flagged
- Fraud Loss Rate: Fraud losses as % of total transaction volume
- Chargeback Ratio: Chargebacks per 1,000 transactions

**Operational KPIs**
- Review Queue Volume: Daily count of transactions sent to manual review
- Average Review Time: Minutes per case
- Analyst Throughput: Cases resolved per analyst per day
- Escalation Rate: % of cases escalated to senior review

**Customer KPIs**
- Decline Rate (Legitimate): % of good transactions declined
- Customer Complaint Rate (Fraud-Related): Per 10,000 accounts
- Account Takeover Rate: ATO incidents per 1,000 accounts

**Model Performance KPIs**
- Model Precision, Recall, F1, AUC-ROC
- Score Distribution Drift (model health monitoring)
- Feature Stability Index (FSI)

---

## 10. Expected Business Value

| Value Driver | Estimated Annual Impact |
|--------------|------------------------|
| Fraud loss reduction (30%) | +$3.4M saved |
| Analyst efficiency gain (40% fewer FPs) | +$920K saved |
| Recovered revenue from fewer false declines | +$720K |
| Regulatory fine avoidance | +$500K–$5M (avoided) |
| **Total Year 1 Value** | **~$5–10M** |

Project investment: ~$280K (analyst time + infrastructure + tooling)
Estimated ROI: 18–35× first-year return

---

## 11. Why This Project Matters

Fraud is not a technology problem — it's a business risk problem. Every dollar lost to fraud is a dollar that cannot be deployed into lending, customer acquisition, or shareholder value. Beyond the direct losses, fraud erodes customer trust in ways that are difficult to quantify but easy to observe: customers who experience fraud or whose legitimate transactions are declined often leave and don't come back.

SentinelAI matters because it shifts the bank's posture from reactive to proactive. Instead of reviewing fraud after it happens, the system scores every transaction in real time and surfaces the riskiest ones — letting analysts focus their attention where it matters most.

For the analytics team, this project is also a capability milestone. SentinelAI is the first ML-powered system ever built by the FirstEdge analytics team. It proves that the team can deliver enterprise-grade data science, not just Excel reports.

---

## 12. Why Companies Would Invest in This Solution

**The business case is straightforward:**

1. **Fraud losses are compounding.** The 87% increase over 18 months is not noise — it's a trend. Without intervention, losses will cross $15M in FY2025.

2. **The regulatory risk is real.** An OCC enforcement action can result in consent orders, fines, and reputational damage that far exceed the cost of building this system.

3. **The technology is proven.** Gradient boosting models for fraud detection are industry standard at JPMorgan, Capital One, and PayPal. FirstEdge is not taking a technology risk — it's catching up.

4. **The ROI math works.** Spending $280K to protect $11.4M in annual losses is a 40:1 leverage ratio before you count regulatory and reputational benefits.

5. **Talent and capability development.** Building this system develops internal analytics capability that reduces dependence on expensive external consultants.

---

*End of Phase 1 — Project Foundation*
