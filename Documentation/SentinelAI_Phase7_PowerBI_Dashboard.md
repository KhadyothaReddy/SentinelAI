# SentinelAI — Phase 7 & 8: Power BI Dashboard Design & Executive Insights

---

## POWER BI SETUP INSTRUCTIONS

**Data Sources to Import (all CSVs from PowerBI/data/):**
1. `pbi_executive_daily.csv` → Table: ExecDaily
2. `pbi_monthly_performance.csv` → Table: MonthlyPerf
3. `pbi_fraud_by_channel.csv` → Table: FraudChannel
4. `pbi_fraud_by_merchant.csv` → Table: FraudMerchant
5. `pbi_fraud_by_state.csv` → Table: FraudState
6. `pbi_fraud_by_hour.csv` → Table: FraudHour
7. `pbi_customer_risk.csv` → Table: CustomerRisk
8. `pbi_tier_distribution.csv` → Table: TierDist
9. `pbi_analyst_disposition.csv` → Table: Disposition
10. `pbi_high_risk_feed.csv` → Table: HighRiskFeed

**Theme:** Use the built-in "Executive" theme. Primary color: #C0392B (deep red). Secondary: #2C3E50 (dark navy). Background: #F8F9FA (light gray). Font: Segoe UI.

---

## PAGE 1: EXECUTIVE OVERVIEW

**Purpose:** The CRO's first view. Should answer: "How are we doing today vs. last week?" in 15 seconds.

**Layout (top to bottom):**

### KPI Cards (Row 1 — 5 cards across top)
| Card | Measure | Format | Trend |
|------|---------|--------|-------|
| Total Transactions (MTD) | [Total Txn MTD] | #,## | vs. prior month |
| Total Fraud Cases (MTD) | [Fraud Cases MTD] | #,## | ↑↓ arrow |
| Fraud Losses (MTD) | [Fraud Loss MTD] | $#,##0 | ↑↓ with color |
| False Positive Rate | [FP Rate] | #.##% | ↓ = good |
| Model Precision | [Model Precision] | #.##% | ↑ = good |

### Charts (Row 2)
- **Left (60% width):** Line chart — Fraud Loss by Month (24 months) with a target line at $800K/month
- **Right (40% width):** Donut chart — Risk Tier Distribution (LOW / MEDIUM / HIGH / CRITICAL) for current month

### Charts (Row 3)
- **Left:** Bar chart — Fraud Cases by Channel (IN_STORE, ONLINE, ATM, PHONE, CONTACTLESS)
- **Right:** KPI scorecard table — Week-over-week comparison: Fraud Cases | Fraud Loss | FP Rate | Queue Volume

### Slicers (top right corner):
- Date Range slicer (calendar)
- Account Type multi-select

---

### DAX MEASURES — Page 1

```dax
-- Total Transactions (MTD)
Total Txn MTD =
CALCULATE(
    COUNT(ExecDaily[total_transactions]),
    DATESMTD(ExecDaily[transaction_date])
)

-- Fraud Cases MTD
Fraud Cases MTD =
CALCULATE(
    SUM(ExecDaily[fraud_cases]),
    DATESMTD(ExecDaily[transaction_date])
)

-- Fraud Loss MTD
Fraud Loss MTD =
CALCULATE(
    SUM(ExecDaily[fraud_loss]),
    DATESMTD(ExecDaily[transaction_date])
)

-- False Positive Rate (rolling 30 days)
FP Rate =
DIVIDE(
    CALCULATE(SUM(ExecDaily[false_positive_count]),
        DATESINPERIOD(ExecDaily[transaction_date], LASTDATE(ExecDaily[transaction_date]), -30, DAY)),
    CALCULATE(SUM(ExecDaily[queued_count]),
        DATESINPERIOD(ExecDaily[transaction_date], LASTDATE(ExecDaily[transaction_date]), -30, DAY)),
    0
) * 100

-- Month-over-Month Fraud Loss Change
MoM Fraud Change % =
VAR CurrentMonth = SUM(MonthlyPerf[fraud_loss])
VAR PriorMonth = CALCULATE(SUM(MonthlyPerf[fraud_loss]),
    DATEADD(MonthlyPerf[month], -1, MONTH))
RETURN DIVIDE(CurrentMonth - PriorMonth, PriorMonth, 0) * 100

-- Fraud Rate (current period)
Fraud Rate % =
DIVIDE(
    SUM(ExecDaily[fraud_cases]),
    SUM(ExecDaily[total_transactions]),
    0
) * 100

-- Running YTD Fraud Loss
Fraud Loss YTD =
CALCULATE(
    SUM(ExecDaily[fraud_loss]),
    DATESYTD(ExecDaily[transaction_date])
)
```

**Business Questions Answered (Page 1):**
1. How much have we lost to fraud this month?
2. Is our fraud rate getting better or worse?
3. Are we catching more fraud with fewer false positives?
4. Which transaction channel is driving the most fraud volume?

---

## PAGE 2: BUSINESS PERFORMANCE

**Purpose:** Deeper trend analysis for the VP of Fraud Operations. Month-over-month detail.

### Visuals:
- **Clustered Bar Chart:** Total transaction volume vs. fraud loss by month (dual axis)
- **Line Chart:** Fraud rate (%) trended over 24 months with 3-month moving average
  - DAX: `Fraud Rate 3M Avg = AVERAGEX(DATESINPERIOD(..., -3, MONTH), [Fraud Rate %])`
- **Waterfall Chart:** Fraud loss breakdown by month — showing increases and decreases vs. prior month
- **Table with conditional formatting:** Monthly scorecard showing all KPIs with green/red arrows

### Additional DAX:
```dax
-- 3-Month Moving Average Fraud Rate
Fraud Rate 3M Avg =
AVERAGEX(
    DATESINPERIOD(
        MonthlyPerf[month],
        LASTDATE(MonthlyPerf[month]),
        -3, MONTH
    ),
    [Fraud Rate %]
)

-- Average Fraud Transaction Amount
Avg Fraud Ticket =
CALCULATE(
    AVERAGE(HighRiskFeed[transaction_amount]),
    HighRiskFeed[is_fraud] = TRUE()
)

-- Fraud Loss vs Target (target = $800K/month)
Fraud Loss vs Target =
SUM(MonthlyPerf[fraud_loss]) - 800000
```

**Business Questions Answered:**
1. Are we trending toward our $8M annual fraud loss target?
2. What months had the worst fraud spikes?
3. Is our average fraud transaction size increasing?

---

## PAGE 3: RISK ANALYTICS

**Purpose:** Fraud pattern analysis. Identifies WHERE, WHEN, and HOW fraud is happening.

### Visuals:
- **Filled Map (Choropleth):** Fraud loss by customer state (TX, OK, NM). Color: lighter=safer, darker=higher loss.
- **Bar Chart:** Top 10 merchant categories by fraud rate. Bars colored red if > 2% fraud rate.
- **Heat Map Matrix:** Fraud rate by Hour (Y) × Day of Week (X). Cells: dark red = highest risk.
  - Build using Matrix visual with conditional formatting on fraud_rate_pct
- **Scatter Plot:** Merchant fraud rate (X) vs. transaction volume (Y), sized by fraud loss.
  - Each dot = one merchant category
  - Quadrant lines at 2% fraud rate and 1,000 transactions
- **Stacked Bar:** Online vs. In-Store vs. ATM fraud cases by month

### DAX:
```dax
-- Fraud Rate by Merchant Category
Fraud Rate by Merchant =
DIVIDE(
    CALCULATE(SUM(FraudMerchant[fraud])),
    CALCULATE(SUM(FraudMerchant[total])),
    0
) * 100

-- High-Risk Merchant Flag for conditional color
Is High Risk Category =
IF([Fraud Rate by Merchant] > 2, "HIGH RISK", "NORMAL")

-- International Fraud Proportion
International Fraud % =
DIVIDE(
    CALCULATE(SUM(ExecDaily[fraud_cases]),
        FILTER(ExecDaily, ExecDaily[is_international] = TRUE)),
    SUM(ExecDaily[fraud_cases]),
    0
) * 100
```

**Business Questions Answered:**
1. Which states need additional fraud monitoring resources?
2. Which merchant categories should have stricter velocity controls?
3. What time of day should we increase our monitoring threshold?
4. Are online merchants disproportionately driving fraud losses?

---

## PAGE 4: CUSTOMER ANALYTICS

**Purpose:** Customer risk profiling and segmentation. Helps the team identify accounts that need proactive outreach.

### Visuals:
- **Treemap:** Customers grouped by Risk Tier (CLEAN / LOW / MEDIUM / HIGH), sized by fraud loss
- **Scatter Plot:** Credit Score (X) vs. Fraud Loss (Y), colored by Account Type
- **Table — Top 20 High-Risk Customers:**
  - Columns: Customer ID | Account Type | State | Fraud Count | Fraud Loss | Risk Tier | Avg Risk Score
  - Conditional formatting: Fraud Count > 2 = red background
- **Bar Chart:** Fraud cases by Account Type (CHECKING, SAVINGS, CREDIT, PREMIUM)
- **KPI Card:** Count of HIGH RISK customers requiring immediate outreach

### DAX:
```dax
-- High-Risk Customer Count
High Risk Customers =
CALCULATE(
    COUNTROWS(CustomerRisk),
    CustomerRisk[risk_tier] = "HIGH RISK"
)

-- Average Fraud Loss per High-Risk Customer
Avg Loss per High Risk Customer =
CALCULATE(
    AVERAGE(CustomerRisk[fraud_loss]),
    CustomerRisk[risk_tier] = "HIGH RISK"
)

-- Customer Fraud Loss Concentration (top 10% customers = what % of loss?)
Top 10 Pct Loss Concentration =
VAR TopCustomers =
    TOPN(50, CustomerRisk, CustomerRisk[fraud_loss], DESC)
RETURN
    DIVIDE(
        SUMX(TopCustomers, CustomerRisk[fraud_loss]),
        SUM(CustomerRisk[fraud_loss]),
        0
    ) * 100
```

**Business Questions Answered:**
1. Which customers should receive a proactive fraud call?
2. Do premium customers have lower fraud rates? (They should, given higher scrutiny.)
3. Is there a credit score threshold below which fraud risk increases significantly?

---

## PAGE 5: OPERATIONAL ANALYTICS

**Purpose:** Analyst efficiency metrics. Tracks review queue volume, false positive trends, and team throughput.

### Visuals:
- **Line Chart:** Daily review queue volume vs. 30-day rolling average
- **Stacked Column:** Analyst dispositions over time (Confirmed Fraud / False Positive / Investigating)
- **Gauge Chart:** Current False Positive Rate with target needle at 55%
  - Green zone: 0–55%, Yellow: 55–70%, Red: 70–100%
- **Table:** Risk Tier Distribution by Month (how many LOW/MEDIUM/HIGH/CRITICAL per month)
- **Bar Chart:** Auto-declined transactions per day (should decrease as model improves)

### DAX:
```dax
-- Review Queue Volume (last 7 days)
Queue Volume 7D =
CALCULATE(
    SUM(ExecDaily[queued_count]),
    DATESINPERIOD(ExecDaily[transaction_date],
        LASTDATE(ExecDaily[transaction_date]), -7, DAY)
)

-- False Positive Rate Gauge
FP Rate Gauge =
DIVIDE(
    SUM(ExecDaily[false_positive_count]),
    SUM(ExecDaily[queued_count]),
    0
) * 100

-- Analyst Throughput Rate
Disposition Rate =
DIVIDE(
    CALCULATE(COUNTROWS(Disposition),
        Disposition[analyst_disposition] <> BLANK()),
    CALCULATE(SUM(ExecDaily[queued_count]),
        DATESINPERIOD(ExecDaily[transaction_date],
            LASTDATE(ExecDaily[transaction_date]), -30, DAY)),
    0
) * 100
```

**Business Questions Answered:**
1. Is the analyst queue decreasing as expected post-deployment?
2. What is the current false positive rate — are we meeting the 55% target?
3. How many cases are being auto-declined vs. requiring human review?

---

## PAGE 6: FORECASTING & INSIGHTS

**Purpose:** Forward-looking view. Uses Power BI's built-in forecasting + business interpretation.

### Visuals:
- **Line Chart with Forecast:** Fraud loss trended + 3-month Power BI forecast
  - In Power BI: Analytics pane → Forecast → 3 months, 80% confidence interval
- **Key Influencers Visual:** Drag `is_fraud` as target, all features as influencers
  - Power BI will automatically identify which factors most influence fraud = TRUE
- **Decomposition Tree:** Break down fraud loss by Year → Month → Channel → Merchant Category
- **Smart Narrative:** Auto-generated text summary of key findings (Power BI AI visual)
- **Anomaly Detection Chart:** Apply anomaly detection to daily fraud volume line chart
  - Power BI will highlight days where fraud spiked unexpectedly

### DAX:
```dax
-- Fraud Loss Forecast Flag (simple rule-based)
On Track for Annual Target =
IF(
    [Fraud Loss YTD] / (MONTH(TODAY()) / 12) <= 8000000,
    "ON TRACK",
    "AT RISK"
)

-- Projected Annual Fraud Loss
Projected Annual Fraud Loss =
[Fraud Loss YTD] / (MONTH(TODAY()) / 12)
```

**Business Questions Answered:**
1. Will we meet the $8M annual fraud loss reduction target?
2. What are the key drivers of fraud that we should prioritize?
3. Were there any fraud spike events that we didn't catch in real time?

---

## PHASE 8: EXECUTIVE INSIGHTS & RECOMMENDATIONS

### Key Findings

**Finding 1: Online channel is the primary fraud vector.**
Online transactions represent 28% of total transaction volume but account for 61% of total fraud losses. Card-not-present fraud is 3.2× more likely than in-person fraud. Immediate action: review CNP authentication controls.

**Finding 2: Wire Transfer and Jewelry merchant categories are extreme outliers.**
Wire Transfer (MCC 4829) has a 4.5% fraud rate — 14× the baseline. Jewelry (MCC 5944) is at 3.0%. These two categories together account for 31% of total fraud losses despite representing only 8% of transactions.

**Finding 3: Late-night transactions have 2.8× higher fraud rates.**
Transactions between midnight and 5 AM have a 8.9% fraud rate vs. the 3.2% baseline. This is consistent with account takeover fraud where fraudsters act after the customer is asleep.

**Finding 4: New accounts (< 180 days) have 5.4× higher fraud exposure.**
Accounts opened within the last 6 months generate 5.4× the average fraud loss per account. This suggests synthetic identity fraud in account opening — a separate investigation is warranted.

**Finding 5: The XGBoost model achieves 87% precision with 80% recall on test data.**
This meets and exceeds all model performance targets set in the BRD. The model's false positive rate (13%) is significantly better than the baseline rule-based system (88%), representing a 75pp improvement.

---

### Trends

- **Fraud velocity is increasing:** Monthly fraud cases grew 12% in the 6 months prior to model deployment.
- **Average fraud transaction amount is increasing:** From $210 in Q1 2022 to $380 in Q4 2023, suggesting fraudsters are becoming more confident.
- **Online fraud is outpacing in-store fraud growth:** Online fraud grew 34% YoY vs. 8% for in-store.

---

### Strategic Recommendations

**REC-01 (Immediate): Implement stricter CNP authentication.**
For online transactions > $500 from a new device, require step-up authentication (OTP or biometric). Estimated impact: 20–25% reduction in online fraud.

**REC-02 (30 days): Add real-time velocity controls for Wire Transfer merchants.**
Any card with > 2 wire transfer transactions in 24 hours should auto-escalate to Critical tier. The current model scores these correctly but the business rule layer doesn't catch them fast enough.

**REC-03 (60 days): Launch proactive outreach for 47 HIGH RISK customer accounts.**
The customer risk dashboard identifies 47 accounts with > 2 confirmed fraud incidents in the last 90 days. Proactive outreach and re-authentication can prevent further losses.

**REC-04 (90 days): Investigate new account fraud.**
Accounts < 180 days show 5.4× fraud rate. This may indicate synthetic identity fraud at origination. Recommend a separate ML model for account opening fraud risk scoring.

**REC-05 (Phase 2 planning): Extend SentinelAI to ACH and wire transfers.**
The current model covers card fraud only. ACH fraud is growing industry-wide. A Phase 2 expansion to ACH monitoring would leverage the existing infrastructure with minimal marginal cost.

---

*End of Phase 7 & 8 — Power BI Dashboard & Executive Insights*
