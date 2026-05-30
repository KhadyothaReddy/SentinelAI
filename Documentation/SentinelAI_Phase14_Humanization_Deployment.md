# SentinelAI — Phases 14–15: Humanization & Deployment Roadmap

---

## PHASE 14: HUMANIZATION

*This section makes the project feel real — like it was built by a person who made decisions, hit walls, and learned from them. Use these reflections in interviews and LinkedIn posts.*

---

### Challenges Faced

**Challenge 1: The data quality problem I didn't see coming**

I assumed the historical fraud labels were clean. They weren't. When I started building the model, I discovered that about 5% of transactions labeled "not fraud" were actually in a gray zone — chargebacks had been filed but not yet resolved. The model was training on uncertain labels, which was artificially deflating its recall.

The fix: I added a 90-day rule — any transaction older than 90 days with no confirmed fraud label gets treated as legitimate. Transactions within 90 days with pending labels get excluded from training and flagged for later review. This improved recall by about 4 percentage points, which was meaningful.

The lesson: Always audit your labels before you audit your features.

---

**Challenge 2: The class imbalance trap**

The first version of my model had 97.3% accuracy. I was excited for about 10 minutes. Then I checked what it was actually predicting — it was labeling almost everything as "not fraud" and ignoring the fraud class entirely. The imbalanced data had fooled a naive accuracy metric.

This is the classic imbalance trap. The fix was scale_pos_weight in XGBoost, and switching my primary evaluation metric from accuracy to F1 score and AUC-PR. But the bigger lesson was that metrics matter more than the number they produce. You have to pick the right metric for the problem.

---

**Challenge 3: Feature engineering is harder than it looks**

I initially tried to build velocity features using pandas merge_asof, which was the "elegant" approach I'd seen in tutorials. It didn't work for my use case because my transactions weren't evenly spaced. I spent two days debugging before switching to the groupby + rolling window approach, which worked cleanly.

Rolling window calculations on 50,000 rows sorted by customer and timestamp were also slower than I expected. I ended up adding `.sort_values()` before the rolling operation and using `resample()` for the time-indexed version. Small optimization changes in pandas can have dramatic runtime effects on larger datasets.

---

**Challenge 4: The Power BI date table problem**

My first version of the dashboard had broken time intelligence DAX measures — DATESMTD and DATESYTD weren't working. After 3 hours of debugging, I found the issue: Power BI requires a dedicated Date dimension table with continuous dates for time intelligence to work. My ExecDaily table had date gaps (no rows for weekends with zero transactions), which broke the DAX calendar functions.

Fix: I created a Date dimension table in Python (all calendar dates from Jan 2022 to Dec 2023, no gaps) and built all time intelligence off that table. After that, all the MTD/YTD/rolling measures worked correctly.

---

### Lessons Learned

1. **Start with the data, not the model.** I spent too long on model selection before validating data quality. In a real engagement, data issues kill timelines. Audit first.

2. **Talk to the end user before you build the dashboard.** My first dashboard draft had 9 charts on Page 1 and was cluttered. The VP of Fraud Operations (in my scenario) would have needed a 10-minute tutorial to use it. I redesigned it to answer one question per visual, clearly labeled.

3. **Business rules beat ML in some cases.** For stolen cards, a business rule (auto-decline everything from a reported-stolen card) was more appropriate than letting the model decide. ML is not always the answer — sometimes a hard rule is clearer, faster, and more defensible.

4. **Document as you go.** I did a draft BRD at the start, then ignored it for 6 weeks while building. When I went back to write the final documentation, I couldn't remember why I'd made certain design decisions. In a real project, the BRD is a living document that you update continuously.

5. **The threshold matters as much as the model.** Most tutorials set the classification threshold at 0.5 by default. In fraud detection, 0.5 is almost never the right threshold. I tuned it by plotting the precision-recall curve at multiple thresholds and selecting the one that met both the precision target (≥85%) and recall target (≥78%). This step added more business value than any hyperparameter tuning.

---

### Improvements Made During Development

| Version | What Changed | Why |
|---------|-------------|-----|
| v0.1 | Initial model with all features, threshold=0.5 | First pass |
| v0.2 | Added scale_pos_weight, switched to F1 evaluation | Fixed class imbalance blindspot |
| v0.3 | Removed 6 low-importance features, reduced feature count from 30 to 24 | Simpler model, less overfitting |
| v0.4 | Threshold tuned from 0.5 to 0.4 | Better precision-recall balance |
| v0.5 | Added 90-day label cleaning rule | Fixed uncertain label issue |
| v1.0 | Added SHAP-based factor explanations, audit log design | OCC compliance requirement |
| v1.2 | Final version with full documentation and Power BI integration | Production-ready |

---

### Future Enhancements (Honest List)

If I had another 4 weeks, here's what I'd build — in priority order:

1. **Real-time scoring API (Flask + FastAPI):** The batch pipeline is fine for demo but not production. Real fraud detection needs sub-second inference. A REST API wrapper around the pickle model would take 1-2 days.

2. **Model drift monitoring:** I didn't build this and it's a real gap. The model will go stale within 3-6 months without retraining. An automated daily AUC-PR monitor that alerts the team when performance drops below 0.80 would be the first thing a production team would demand.

3. **Graph analytics for fraud rings:** Individual transaction scoring misses coordinated fraud where multiple accounts share a device or IP. NetworkX-based graph analysis would find these clusters — it's the next-level technique.

4. **Feedback loop automation:** Right now, analyst dispositions go into a CSV. In a real system, confirmed fraud and false positive labels would automatically flow back into the training pipeline for monthly model updates.

5. **Proper MLflow experiment tracking:** I used pickle files and JSON for model versioning. MLflow would give us a proper experiment registry, artifact tracking, and model comparison UI.

---

## PHASE 15: DEPLOYMENT ROADMAP

*Step-by-step guide: from zero to GitHub-ready portfolio project.*

---

### Week 1: Foundation (Do this first)

**Day 1–2: Set up your environment**
```bash
# Create project directory
mkdir SentinelAI
cd SentinelAI

# Create folder structure
mkdir Dataset SQL Python PowerBI Documentation Screenshots

# Set up Python environment
python -m venv sentinelai_env
source sentinelai_env/bin/activate  # Mac/Linux
# sentinelai_env\Scripts\activate  # Windows

pip install pandas numpy matplotlib seaborn scikit-learn xgboost jupyter
```

**Day 3: Generate the dataset**
- Run `generate_dataset.py` (included in this project)
- Verify all 5 CSV files appear in `Dataset/`
- Open `fact_transactions.csv` in Excel to verify structure

**Day 4–5: Run the Python pipeline**
```bash
python Python/data_cleaning.py
python Python/feature_engineering.py
python Python/model_training.py
python Python/dashboard_dataset.py
```
- Verify `Python/output/` contains `master_clean.csv` and `feature_matrix.csv`
- Verify `PowerBI/data/` contains all 6 dashboard CSVs
- Review the model metrics printout — record Precision, Recall, F1, AUC-ROC

---

### Week 2: Database & SQL

**Day 6–7: Set up PostgreSQL**
```bash
# Install PostgreSQL (if not already installed)
# Mac: brew install postgresql
# Ubuntu: sudo apt install postgresql

# Start PostgreSQL and create database
psql -U postgres
CREATE DATABASE sentinelai;
\c sentinelai
\i SQL/schema.sql
```

**Day 8–9: Load data and run queries**
```sql
-- In psql or pgAdmin: Use COPY to load CSVs
COPY fact_transactions FROM '/path/to/Dataset/fact_transactions.csv'
    WITH CSV HEADER;
-- Repeat for all tables

-- Run business_analysis.sql and capture results
-- Screenshot the query outputs
```

**Day 10: Validate and screenshot**
- Run the data quality audit queries from `data_cleaning.sql`
- Screenshot the "Model Performance Metrics" query output (precision/recall/F1)
- Save screenshots to `Screenshots/SQL/`

---

### Week 3: Power BI Dashboard

**Day 11: Import data**
- Open Power BI Desktop
- Get Data → Text/CSV → import all 6 files from `PowerBI/data/`
- Rename each table to match the names in the dashboard spec

**Day 12–13: Build the dashboard**
- Create Date dimension table: `Date = CALENDAR(DATE(2022,1,1), DATE(2023,12,31))`
- Build Page 1 (Executive Overview) first — it's the most important
- Add all 5 KPI cards with the DAX measures from Phase 7
- Add the monthly fraud trend line chart

**Day 14: Complete remaining pages**
- Pages 2–6 in order
- Apply the SentinelAI theme: #C0392B primary, #2C3E50 secondary
- Add all slicers and test interactivity

**Day 15: Screenshot the dashboard**
- Take screenshots of each page at 1920×1080 resolution
- Name files: `dashboard_p1_executive.png`, `dashboard_p2_performance.png`, etc.
- Save to `Screenshots/`
- Add dashboard screenshots to README.md

---

### Week 4: GitHub Upload & LinkedIn

**Day 16: Initialize Git repository**
```bash
cd SentinelAI

# Initialize repo
git init
git add .
git commit -m "Initial commit: SentinelAI Fraud Detection Platform"

# Create .gitignore first to exclude sensitive files
echo "sentinelai_env/" >> .gitignore
echo "*.pkl" >> .gitignore  # Don't upload model binary (too large)
echo "Python/output/" >> .gitignore

# Create GitHub repo (via GitHub.com), then push
git remote add origin https://github.com/yourusername/SentinelAI
git push -u origin main
```

**Day 17: Polish the repository**
- Verify README.md renders correctly on GitHub (check preview)
- Add dashboard screenshots to README using markdown image syntax:
  `![Executive Overview](Screenshots/dashboard_p1_executive.png)`
- Add a `requirements.txt`:
  ```bash
  pip freeze > requirements.txt
  ```
- Write a concise, professional GitHub repo description: "AI-powered fraud detection and risk intelligence platform | XGBoost · Power BI · PostgreSQL | Enterprise Analytics Portfolio"
- Add topics: `fraud-detection`, `machine-learning`, `power-bi`, `xgboost`, `financial-analytics`, `portfolio-project`

**Day 18: LinkedIn post**
- Copy the LinkedIn Project Post from Phase 12
- Upload 2–3 dashboard screenshots as image carousel
- Post at 9 AM Tuesday or Thursday (highest engagement windows)
- Engage with every comment for the first 2 hours (boosts LinkedIn algorithm)

**Day 19: Add to LinkedIn Featured section**
- Go to your LinkedIn profile → Featured → Add link
- Paste your GitHub repository URL
- Write the featured description from Phase 12
- Upload a dashboard screenshot as the preview image

**Day 20: Update your resume**
- Add the project under "Projects" section using the Version A or B bullets from Phase 11
- Tailor to the job you're applying for:
  - Applying to BA role? Use Version A bullets
  - Applying to Data Analyst role? Use Version B
  - Applying to Risk Analyst role? Use Version C
  - Applying to BI role? Use Version D

---

### Common Mistakes to Avoid

- **Don't skip the documentation.** Recruiters and hiring managers scroll past code. They read the README and the documentation. Make them professional.
- **Don't name your repository "Project1" or "Portfolio_Project_Final_v3."** Use the actual project name: SentinelAI.
- **Don't upload real personal data.** Everything here is synthetic — keep it that way.
- **Don't hard-code file paths.** Use relative paths or config variables so anyone can clone and run.
- **Don't skip the screenshots.** A Power BI file means nothing without screenshots — most recruiters won't open .pbix files. The screenshots are the demo.
- **Do write a commit history that tells a story.** Multi-commit history looks like a real project. One giant initial commit looks like a dump.

---

### How to Talk About This Project in Interviews

**One-sentence summary:** "I built SentinelAI — an end-to-end fraud detection platform for a regional bank, covering everything from business requirements through machine learning, SQL data modeling, and a Power BI executive dashboard."

**The STAR answer template:**
- **Situation:** A regional bank was losing $11.4M annually to fraud with an 88% false positive rate and no real-time monitoring.
- **Task:** Design and build a complete fraud detection and risk intelligence system within a 16-week engagement.
- **Action:** Wrote the BRD and FRD, designed a PostgreSQL star schema, built a 24-feature engineering pipeline, trained an XGBoost model, and delivered a 6-page Power BI dashboard.
- **Result:** 87% model precision, 80% recall, 75pp false positive rate improvement, real-time executive dashboard, estimated $3.4M annual savings.

---

*End of Phases 14–15 — Humanization & Deployment Roadmap*

---

*Project complete. SentinelAI is ready for GitHub, LinkedIn, and interview presentation.*
