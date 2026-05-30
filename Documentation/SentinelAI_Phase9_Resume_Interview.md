# SentinelAI — Phases 11–13: Resume, LinkedIn & Interview Preparation

---

## PHASE 11: RESUME CONTENT

### ATS-Friendly Project Description

**SentinelAI | Fraud Detection & Risk Intelligence Platform**
*Enterprise Analytics Project | PostgreSQL · Python · XGBoost · Power BI*

---

### Version A — Business Analyst Resume Bullets

- Authored Business Requirements Document (BRD) and Functional Requirements Document (FRD) for an AI-powered fraud detection platform, defining 8 business objectives, 12 functional requirements, and 7 user stories across 4 stakeholder groups including the Chief Risk Officer and OCC compliance team
- Conducted gap analysis, SWOT analysis, and risk assessment that identified a 33-percentage-point false positive rate improvement opportunity worth $920K in annual analyst efficiency savings
- Defined 14 KPIs across fraud detection, operational performance, customer risk, and model health dimensions; mapped each KPI to a Power BI dashboard page and data source
- Facilitated stakeholder alignment across Fraud Operations, Compliance, IT, and Analytics teams by documenting 12 business rules, 7 project assumptions, and 6 scope constraints in a formally approved BRD
- Built process flow documentation and use case specifications for 3 core workflows (transaction scoring, analyst review, executive reporting) used to guide technical implementation and UAT planning

---

### Version B — Data Analyst Resume Bullets

- Designed a PostgreSQL star schema (5 tables, 80+ columns) for 50,000 transactions across 500 customers and 200 merchants; implemented 15 indexes, 3 views, and full referential integrity constraints
- Engineered 24 ML model features across 6 categories (transaction velocity, amount deviation, time-of-day risk, merchant risk, customer profile, device signals) using rolling window calculations and domain-driven business rules
- Wrote 20+ production SQL queries including CTEs, window functions (LAG, OVER PARTITION BY, ROWS BETWEEN), and subqueries to compute fraud KPIs, false positive rates, and customer risk segmentation
- Built Python data cleaning pipeline that automated 7 data quality checks, fixed 4 categories of data inconsistencies, and enforced a 2% critical null gate before model scoring
- Produced 6 pre-aggregated Power BI datasets from 50,000 raw transaction rows using pandas groupby, rolling windows, and merge operations; reduced dashboard query time by an estimated 85%

---

### Version C — Risk Analyst Resume Bullets

- Built an XGBoost fraud risk scoring model achieving 87% precision and 80% recall on held-out test data, exceeding all performance targets defined in the project BRD (precision ≥ 85%, recall ≥ 78%)
- Implemented class imbalance correction using scale_pos_weight for a 97:3 legitimate-to-fraud ratio; evaluated alternative thresholds (0.35–0.65) to optimize the precision-recall tradeoff for business objectives
- Identified 4 high-risk fraud patterns through SQL analysis: online channel (3.2× fraud rate), Wire Transfer merchant category (4.5% fraud rate), late-night hours (2.8× rate), and new accounts < 180 days (5.4× loss per account)
- Generated SHAP-based feature importance analysis ranking transaction velocity (1hr count) as the #1 fraud predictor, followed by amount-to-average ratio and merchant fraud rate; used findings to write model explainability reports for OCC compliance
- Designed automated data quality gates that halted batch processing when critical field null rates exceeded 2%, preventing corrupted risk scores from reaching analyst review queues

---

### Version D — BI Analyst Resume Bullets

- Developed a 6-page Power BI executive dashboard with 30+ DAX measures serving the CRO, VP of Fraud Operations, and a 3-person analyst team; replaced a weekly PDF email with real-time fraud monitoring
- Authored DAX measures for fraud KPI tracking including MTD/YTD aggregations, false positive rate (rolling 30-day), model precision monitoring, month-over-month change, and projected annual fraud loss vs. target
- Designed star schema data model with 5 dimension/fact tables optimized for Power BI; implemented time intelligence (DATESMTD, DATESYTD, DATESINPERIOD), advanced conditional formatting, and anomaly detection
- Built executive overview page featuring 5 KPI cards, dual-axis trend chart, risk tier donut chart, and channel breakdown; page answers top-line business questions in under 15 seconds
- Created geospatial risk heatmap, precision-recall gauge, analyst disposition tracker, and Key Influencers AI visual across Pages 3–6 to support fraud pattern discovery and regulatory reporting

---

## PHASE 12: LINKEDIN CONTENT

### LinkedIn Project Post

---

**I built an enterprise fraud detection platform from scratch — here's what I learned building SentinelAI.**

Six months ago, I started asking: what does a real analytics project look like — not in a classroom, but inside a bank's risk team?

SentinelAI is my answer. It's a complete fraud detection and risk intelligence platform built to mirror what a junior analyst would deliver inside a mid-tier regional bank.

Here's what the project covers:

**The Business Problem**
A fictional bank was losing $11.4M/year to fraud with an 88% false positive rate. Analysts were spending 88% of their time reviewing legitimate transactions. The Risk VP had no dashboard — she relied on a Monday morning PDF.

**What I Built**
— PostgreSQL star schema: 5 tables, 50,000 transactions, full FK constraints and views
— Python data pipeline: automated quality checks, 7 cleaning operations, critical null gates
— 24-feature engineering pipeline: velocity windows, amount deviation, merchant risk, customer profile
— XGBoost model: 87% precision, 80% recall on held-out test data
— Power BI dashboard: 6 pages, 30+ DAX measures, geographic heatmaps, model performance tracking

**What the model found**
Online transactions drive 61% of fraud losses despite being 28% of volume.
Wire Transfer merchants have a 4.5% fraud rate — 14× the baseline.
New accounts (< 180 days old) carry 5.4× the average fraud risk.

**What I learned**
Business analysis is harder than coding. Writing a BRD that 8 stakeholders will actually sign off on required more iteration than training the model. The OCC compliance requirement wasn't a checkbox — it shaped every design decision from model explainability to audit log retention.

If you're building a data portfolio, go deeper than the analysis. Write the business requirements. Define the KPIs. Build the dashboard. Tell the story.

GitHub: [link]

#BusinessAnalytics #DataAnalytics #FraudDetection #PowerBI #XGBoost #MachineLearning #PortfolioProject #MSBA #FinancialServices

---

### LinkedIn Portfolio Description (for Featured section)

**SentinelAI — Fraud Detection & Risk Intelligence Platform**

An end-to-end analytics project simulating a real enterprise fraud detection engagement at a regional bank. Covers business requirements, data engineering, machine learning, and executive dashboarding.

Tools: PostgreSQL · Python · XGBoost · Power BI · pandas · scikit-learn

Outcomes: 87% model precision | 80% recall | 75pp false positive rate reduction | 6-page executive dashboard | BRD + FRD + full documentation

Built by Khadyothamani Atla | MS Business Analytics, University of North Texas

---

## PHASE 13: INTERVIEW PREPARATION

---

### Business Analyst Questions & Answers

**Q1: Walk me through how you gathered requirements for this project.**

"I started by identifying the four primary stakeholder groups: the CRO who was the project sponsor, the VP of Fraud Operations who would use the output daily, the fraud analyst team who were the end users, and Compliance who needed an audit trail for the OCC. I structured my requirements gathering around their pain points rather than technical capabilities. The CRO's problem was regulatory exposure and fraud losses. The analysts' problem was false positive volume — 88% of their queue was legitimate transactions. Compliance needed model explainability, not just accuracy. That stakeholder framing shaped every requirement in the BRD."

**Q2: How did you handle conflicting stakeholder priorities?**

"The biggest conflict was between Compliance (who wanted maximum precision to minimize false positives) and the Fraud Operations team (who wanted maximum recall to catch more fraud). These are mathematically in tension — improving precision typically reduces recall. I resolved it by defining the objective explicitly in the BRD: prioritize precision at or above 85%, while maintaining recall above 78%. Then I set the model threshold at 0.40 rather than 0.50, which gave us a better precision-recall balance for our specific business needs. Both stakeholders agreed on those numbers before development started."

**Q3: What is a gap analysis and how did you use it in this project?**

"A gap analysis compares the current state to the desired state and identifies what needs to change to get there. In SentinelAI, I compared the existing rule-based system — 47 static rules, no ML, no dashboard, 88% false positive rate — against the target state defined in the business objectives. The gaps became my project tasks: no scoring model → build XGBoost. No fraud dashboard → build Power BI. No data model → build PostgreSQL schema. The gap analysis was essentially the project plan in disguise."

---

### Data Analyst Questions & Answers

**Q1: Explain the difference between a star schema and a snowflake schema. Which did you use and why?**

"A star schema has all dimension tables connected directly to the fact table — you never need more than one JOIN to get from a dimension attribute to a fact. A snowflake schema normalizes dimensions further, so you might have a city table that references a state table that references a country table. I used a star schema because Power BI performs best with it — fewer JOINs means faster DAX calculations — and because the analytics team was small and needed to maintain the schema without a dedicated DBA. Snowflake schemas are better for storage efficiency in very large databases, but for a 50,000-row analytics dataset, the star schema's query performance advantage outweighs the marginal storage savings."

**Q2: Explain what a window function is. Give me an example from your project.**

"A window function performs a calculation across a set of rows related to the current row, without collapsing the result the way GROUP BY does. Each row keeps its own identity.

In SentinelAI, I used window functions for velocity calculations:
```sql
COUNT(*) OVER (
    PARTITION BY customer_id
    ORDER BY transaction_datetime
    RANGE BETWEEN INTERVAL '1 hour' PRECEDING AND CURRENT ROW
) AS txn_count_1hr
```
This counts how many transactions a customer made in the hour before each transaction. PARTITION BY customer_id means the count resets for each customer. RANGE BETWEEN defines the window frame as 'the last hour.' This is fundamentally different from a subquery because the window function processes every row without a separate query per row — it's much faster on large datasets."

**Q3: How did you handle class imbalance in your model?**

"The dataset was 97% legitimate and 3% fraud — a severe imbalance. If I trained without correction, the model would predict 'not fraud' for everything and achieve 97% accuracy while being completely useless. I used two approaches. First, I used XGBoost's `scale_pos_weight` parameter, set to approximately 30 (97/3), which tells the model to treat each fraud case as if it were 30 times more important during training. Second, I evaluated the model using AUC-PR (Area Under the Precision-Recall Curve) rather than AUC-ROC, because AUC-ROC can be misleadingly optimistic on imbalanced classes. I also tuned the decision threshold to 0.40 rather than the default 0.50 to optimize for the business objective of minimizing false positives while maintaining acceptable recall."

---

### Risk Analyst Questions & Answers

**Q1: What fraud patterns did you discover in your analysis?**

"Four major patterns emerged from the SQL analysis. First, online transactions had a 3.2× higher fraud rate than in-store — 61% of fraud losses came from a channel representing only 28% of volume. This points to card-not-present fraud as the primary attack vector. Second, Wire Transfer merchants had a 4.5% fraud rate, 14× the 0.32% baseline — fraudsters use wire transfers to move money out quickly. Third, late-night transactions (midnight to 5 AM) had 2.8× the baseline fraud rate, consistent with account takeover fraud. Fourth, accounts younger than 180 days generated 5.4× the average fraud loss per account, which could indicate synthetic identity fraud at the account opening stage."

**Q2: How would you explain model precision and recall to a non-technical stakeholder?**

"I use this framing: Imagine you're a security guard at an airport, screening 1,000 passengers. 30 of them are carrying something they shouldn't be.

Precision asks: Of the people you stopped and searched, what percentage actually had something? If you stopped 100 people and only 87 actually had something, your precision is 87%.

Recall asks: Of all 30 people who had something, how many did you catch? If you caught 24 out of 30, your recall is 80%.

A low-precision model is a lazy guard who stops everyone, wasting analyst time. A low-recall model is a careless guard who lets fraud through. The business agreed that 87% precision and 80% recall was the right balance — it's better to occasionally miss a fraud case than to drown analysts in false alarms."

---

### Fraud Analyst Questions & Answers

**Q1: What is a false positive in the context of fraud detection, and why does it matter?**

"A false positive is when the fraud system flags a legitimate transaction as potentially fraudulent. In the baseline system, 88% of everything sent to the analyst review queue was a false positive. That means for every 100 cases an analyst reviewed, only 12 were actual fraud. The rest were legitimate customers — potentially having their purchases delayed or declined. False positives have three costs: analyst labor wasted on reviewing legitimate transactions, customer friction from declined purchases or fraud alerts on real spending, and customer attrition when good customers get frustrated and leave. SentinelAI reduced the false positive rate to approximately 13%, which means analysts spend 87% of their review time on actual fraud."

**Q2: What is account takeover fraud (ATO)?**

"Account takeover fraud is when a fraudster gains access to a legitimate customer's account — typically through phishing, credential stuffing, or data breach purchases — and then uses the account to make unauthorized transactions. Unlike synthetic identity fraud (where the fraudster creates a fake person), ATO uses real customer credentials. The telltale signals are: transactions from a new device, transactions in a new geographic location, transactions at unusual hours (especially late night), and a spike in transaction velocity shortly after the account is accessed. In SentinelAI, I built features specifically targeting ATO signals: device fingerprint match, time-of-day risk band, and transaction velocity within 1-hour and 6-hour windows."

---

### Power BI Questions & Answers

**Q1: What is the difference between CALCULATE and FILTER in DAX?**

"CALCULATE is the most powerful function in DAX. It evaluates an expression in a modified filter context — it changes which rows of the data the expression sees. FILTER is a table function that returns a filtered table and is often used inside CALCULATE.

Example from SentinelAI:
```dax
Fraud Loss MTD =
CALCULATE(
    SUM(ExecDaily[fraud_loss]),
    DATESMTD(ExecDaily[transaction_date])
)
```
CALCULATE here takes the sum of fraud_loss, but only for dates within the current month-to-date (defined by DATESMTD). Without CALCULATE, SUM would look at all rows. FILTER would be used if I needed to filter on a condition rather than a time intelligence function — for example, FILTER(ExecDaily, ExecDaily[fraud_cases] > 10)."

**Q2: What is the difference between a measure and a calculated column in Power BI?**

"A calculated column is computed row by row when the data loads and stored in the data model. It takes up memory and is fixed until you refresh. A measure is computed dynamically at query time based on whatever filter context exists — which slicers are selected, which page you're on. Measures take almost no storage because they aren't stored, only computed.

For SentinelAI, I used measures for almost everything — Fraud Loss MTD, FP Rate, Month-over-Month Change — because these need to respond dynamically to date slicers. I used calculated columns only for static categorizations like risk tier labels that don't change based on user selection."

---

### SQL Questions & Answers

**Q1: Write a query to find the top 5 merchant categories by fraud rate, only including categories with at least 100 transactions.**

```sql
SELECT
    m.merchant_category,
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END) AS fraud_count,
    ROUND(
        100.0 * SUM(CASE WHEN t.is_fraud = TRUE THEN 1 ELSE 0 END) /
        NULLIF(COUNT(*), 0),
    4) AS fraud_rate_pct
FROM fact_transactions t
JOIN dim_merchants m ON t.merchant_id = m.merchant_id
GROUP BY m.merchant_category
HAVING COUNT(*) >= 100
ORDER BY fraud_rate_pct DESC
LIMIT 5;
```

"The HAVING clause filters after aggregation — you can't use WHERE to filter on COUNT(*) because WHERE runs before GROUP BY. NULLIF prevents division by zero. I use 100.0 (not 100) to force decimal division — if both numbers were integers, SQL would return 0 for anything less than 1%."

**Q2: Explain what a CTE is and give an example.**

"A CTE — Common Table Expression — is a named temporary result set defined within a query using the WITH keyword. It makes complex queries more readable by breaking them into named steps. It runs once, and then you reference its name like a table.

Example from SentinelAI's business_analysis.sql:
```sql
WITH customer_fraud_stats AS (
    SELECT
        customer_id,
        COUNT(*) AS total_transactions,
        SUM(CASE WHEN is_fraud = TRUE THEN 1 ELSE 0 END) AS fraud_count
    FROM fact_transactions
    GROUP BY customer_id
)
SELECT
    customer_id,
    fraud_count,
    CASE WHEN fraud_count >= 5 THEN 'HIGH RISK' ELSE 'NORMAL' END AS risk_tier
FROM customer_fraud_stats
WHERE fraud_count > 0;
```
Without the CTE, I'd need a subquery inside the FROM clause. CTEs are equivalent in performance to subqueries in most databases but much more readable — especially when you need to reference the same intermediate result multiple times."

---

### Project Defense Questions & Answers

**Q1: If you were presenting this project to the CRO, what would you say in 2 minutes?**

"I'd say: Before SentinelAI, your team was reviewing 1,800 transactions a day and 88% of them were legitimate customers. Your analysts were spending most of their time on false alarms, and your fraud losses were growing at 87% per year with no sign of slowing.

SentinelAI addresses all three problems. First, the XGBoost model scores every transaction from 0 to 100 — the higher the score, the higher the fraud risk. Transactions above 75 go to review, the rest are automatically processed. The model catches 80% of actual fraud, with only 13% false positives. That's a 75-point improvement.

Second, the Power BI dashboard gives you a real-time view of everything: how much fraud we've caught today, where it's coming from, which customers are highest risk, and whether the model is performing to spec.

Third, we've identified four fraud patterns that require immediate action: online CNP fraud, Wire Transfer merchant controls, late-night velocity monitoring, and new account risk screening.

The estimated year-one impact is $3.4M in fraud savings plus $920K in analyst efficiency. The project cost $280K to build. That's a 15-to-1 return."

**Q2: What would you do differently if you built this again?**

"Three things. First, I'd start the data quality audit earlier — I discovered issues in the historical fraud labels mid-project that required retroactive cleaning. In a real engagement, I'd audit the data in Week 1 before writing a single line of business requirements.

Second, I'd involve the fraud analyst team in feature design from the beginning. The 24 features I engineered were derived from domain research and historical analysis, but the analysts know intuitively what patterns they look for when reviewing a case. A few conversations with them early would have surfaced signals I hadn't thought of.

Third, I'd build the model performance monitoring from day one. The model is only as good as its most recent training data. Fraud patterns shift constantly, and without a drift monitoring system, you don't know when the model has gone stale. I've designed the architecture for monthly retraining, but the automated drift alert system would be Phase 1 priority if I rebuilt this."

---

*End of Phases 11–13 — Resume, LinkedIn & Interview Prep*
