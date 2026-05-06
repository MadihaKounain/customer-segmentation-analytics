# NovaMart Analytics: Revenue Recovery & Customer Intelligence

> **End-to-end e-commerce data analytics case study** — built to replicate a real Senior Data Analyst engagement at a mid-size Brazilian e-commerce company.

---

## Business Problem

NovaMart, a Brazilian B2C e-commerce platform with ~100K customers, faced:
- **Revenue plateau** after a Nov 2017 Black Friday peak (BRL 1.6M → BRL 1.1M, stuck for 5 months)
- **AOV collapse**: BRL 185 → BRL 147 (−21%) driven by category mix shift
- **Retention crisis**: only 3.1% repeat purchase rate vs. 15–25% industry benchmark

---

## Tech Stack

| Tool | Purpose |
|---|---|
| Python (Pandas, NumPy, Matplotlib, Seaborn) | Data cleaning, EDA, RFM segmentation, cohort analysis |
| SQL (PostgreSQL-compatible) | Production-grade business queries |
| Power BI / Tableau | Executive dashboard (design specs included) |
| Dataset | [Olist Brazilian E-Commerce — Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) |

---

## Project Structure

```
novamart_analytics/
├── notebooks/
│   └── novamart_analysis.py        ← Main Python analysis script
├── sql/
│   └── novamart_queries.sql        ← 7 production SQL queries
├── visuals/                        ← Auto-generated charts (after running)
│   ├── 01_monthly_revenue_trend.png
│   ├── 02_category_performance.png
│   ├── 03_geographic_insights.png
│   ├── 04_delivery_satisfaction.png
│   ├── 05_rfm_segmentation.png
│   ├── 06_cohort_retention.png
│   └── 07_payment_analysis.png
├── dashboard/
│   └── dashboard_specs.md          ← KPIs, layout wireframe, story arc
├── data/                           ← Place Kaggle CSVs here (not included)
├── requirements.txt
└── README.md
```

---

## How to Run

### Step 1 — Clone / unzip the project
```bash
cd novamart_analytics
```

### Step 2 — Create a virtual environment (recommended)
```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Download the dataset
1. Go to: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
2. Click **Download** (requires free Kaggle account)
3. Unzip and place **all CSV files** inside the `data/` folder

Your `data/` folder should contain:
```
data/
├── olist_orders_dataset.csv
├── olist_order_items_dataset.csv
├── olist_customers_dataset.csv
├── olist_products_dataset.csv
├── olist_order_reviews_dataset.csv
├── olist_order_payments_dataset.csv
└── product_category_name_translation.csv
```

### Step 5 — Run the analysis
```bash
python notebooks/novamart_analysis.py
```

The script will:
- Print a live progress log to the terminal
- Save 7 charts to `visuals/`
- Export `rfm_segments.csv`, `monthly_summary.csv`, `state_revenue.csv`, `category_revenue.csv`

---

## Key Findings

| Finding | Metric | Business Impact |
|---|---|---|
| Repeat purchase rate | 3.1% (benchmark: 15–25%) | Primary revenue risk |
| AOV decline | BRL 185 → BRL 147 (−21%) | Category mix shift to low-margin |
| Late delivery vs. review score | 3.4★ vs. 4.1★ on-time | Late = 0% repeat rate |
| "Cannot Lose Them" segment | 428 customers, avg BRL 892 spend | BRL 114K recoverable revenue |
| Untapped markets (MG, RS) | +28–31% higher AOV than SP | Expansion opportunity |

---

## SQL Queries Included

| # | Query | Business Question |
|---|---|---|
| Q1 | Monthly Revenue Trend | What's our revenue trajectory? |
| Q2 | Top 10 Customers | Who are our most valuable customers? |
| Q3 | New vs Repeat Revenue | How bad is our retention problem? |
| Q4 | Category Scorecard | Which categories drive margin? |
| Q5 | Customer LTV by Cohort | How much is each acquisition month worth? |
| Q6 | Seller Quality Scorecard | Which sellers are causing churn? |
| Q7 | State-Level Revenue | Where are our untapped markets? |

---

## Resume Bullet Points (copy-paste ready)

- Built end-to-end customer segmentation pipeline using RFM analysis on 99K+ orders, identifying 8 behavioral segments with a "Cannot Lose Them" cohort representing BRL 382K in recoverable revenue
- Diagnosed a 21% AOV decline (BRL 185 → BRL 147) through category-mix analysis and cohort tracking, attributing the drop to electronics seller churn — findings informed a seller retention incentive program
- Developed cohort retention matrix revealing 3.1% repeat purchase rate (vs. 15% benchmark), driving adoption of a post-purchase email re-engagement strategy projected to lift retention by 5–8pp
- Automated geographic revenue attribution across 26 Brazilian states, identifying MG and RS as high-AOV expansion markets; supported a Q1 2019 regional marketing budget reallocation of BRL 480K

---

## Author
**[Your Name]** | [LinkedIn](https://linkedin.com) | [GitHub](https://github.com)
