# NovaMart — Dashboard Design Specifications
## For Power BI / Tableau Implementation

---

## KPI Cards (Top Row)

| # | KPI | Formula | Comparison |
|---|---|---|---|
| 1 | Gross Revenue (BRL) | SUM(price) | vs Prior Period |
| 2 | Total Orders | COUNT(order_id) | vs Prior Period |
| 3 | Avg Order Value | Revenue / Orders | vs BRL 175 target |
| 4 | Repeat Purchase Rate | Customers with 2+ orders / Total | vs 10% target |
| 5 | Avg Review Score | AVG(review_score) | vs 4.0 benchmark |
| 6 | Late Delivery Rate | Late orders / Total | vs 5% SLA |

---

## Page 1 — Executive Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│  NovaMart Dashboard        [Date Range Slicer]   [State Slicer]      │
├────────┬────────┬────────┬────────┬────────┬────────────────────────┤
│Revenue │ Orders │  AOV   │Repeat% │ Review │  Late Del%             │
│BRL 13M │ 96,478 │BRL 147 │  3.1%  │  4.09  │   7.5%                │
│▼plateau│▲+5.2%  │▼−21%   │▼target │▼−0.12  │  ▲NE:18%              │
├────────┴────────┴────────┴────────┴────────┴────────────────────────┤
│                                                                      │
│  Monthly Revenue + AOV (Dual Axis)         Category TreeMap          │
│  ┌─────────────────────────────────┐   ┌──────────────────────────┐ │
│  │ Area: Revenue  Line: AOV        │   │ [Electronics]  [Computers]│ │
│  │ Annotate Nov 2017 peak          │   │ [Home Furn]  [Health]    │ │
│  │ Show MoM % as tooltip           │   │ Size=Revenue Color=Margin│ │
│  └─────────────────────────────────┘   └──────────────────────────┘ │
│                                                                      │
│  New vs Repeat Revenue (Stacked Bar)       Brazil State Map          │
│  ┌─────────────────────────────────┐   ┌──────────────────────────┐ │
│  │ Blue: New  Coral: Repeat        │   │ Choropleth: Revenue/cust │ │
│  │ Show repeat % as line overlay   │   │ Highlight SP dominance   │ │
│  │ Monthly — full date range        │   │ Circle size = customers  │ │
│  └─────────────────────────────────┘   └──────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Page 2 — Customer Intelligence

```
┌──────────────────────────────────────────────────────────────────────┐
│  Customer Segments                [Segment Slicer]                   │
├─────────────────────────────────┬────────────────────────────────────┤
│  RFM Segment Donut Chart        │  Segment Scorecard Table           │
│  (% of revenue per segment)     │  Segment | Customers | Avg Spend   │
│  Color-coded by segment type    │  Champions | 2,100 | BRL 384       │
│  Champions → dark blue          │  Loyal     | 3,800 | BRL 228       │
│  At-Risk   → coral              │  At-Risk   | 4,100 | BRL 198       │
│  Lost      → gray               │  Lost      |21,000 | BRL  72       │
├─────────────────────────────────┼────────────────────────────────────┤
│  Cohort Retention Heatmap       │  Recency vs Monetary Scatter       │
│  Rows: Cohort months            │  X: Avg Recency (days)             │
│  Cols: M+0, M+1 ... M+6         │  Y: Avg Monetary (BRL)             │
│  Color: Blue gradient 0-15%     │  Bubble: Customer count            │
│  Annotate Month 1 drop-off      │  Label each segment                │
└─────────────────────────────────┴────────────────────────────────────┘
```

---

## Page 3 — Operations & Quality

```
┌──────────────────────────────────────────────────────────────────────┐
│  Delivery & Review Analysis        [Seller Slicer] [Category Slicer] │
├─────────────────────────────────┬────────────────────────────────────┤
│  Delivery Days Distribution     │  Review Score by Delivery Status   │
│  Histogram (0-60 days)          │  Grouped bar: On-time vs Late      │
│  Annotate median delivery time  │  Stars 1-5 on X axis               │
│  Flag: % delivered > 30 days    │  % of orders on Y axis             │
├─────────────────────────────────┼────────────────────────────────────┤
│  Late Delivery Rate by State    │  Seller Quality Scorecard          │
│  Bar chart — all 26 states      │  Table: seller_id, GMV, bad review%│
│  Highlight NE states in red     │  Conditional formatting: red>15%   │
│  Benchmark line at 7.5% avg     │  Sort by: bad_review_pct DESC      │
└─────────────────────────────────┴────────────────────────────────────┘
```

---

## Dashboard Story Arc (Presentation Flow)

1. **Headline KPIs** — Immediate health check. Red/green vs targets. AOV and repeat rate both red → signals "we have a problem."
2. **Revenue Trend** — Nov 2017 peak then plateau. Ask: "Why did we plateau?" → leads to category slide.
3. **Category TreeMap** — Electronics (high margin) shrinking. Gifts/fashion (low margin) growing. This IS the AOV story.
4. **New vs Repeat** — 96.9% revenue from one-time buyers. Single most important slide for budget argument.
5. **RFM Segments** — Quantifies Champions vs. Lost. "Cannot Lose Them" = 428 customers worth BRL 114K. Actionable.
6. **Cohort Heatmap** — Month 2 retention: <4%. Shows the problem isn't acquisition, it's what happens AFTER first order.
7. **Map** — SP saturated. MG/RS high AOV, low competition. Natural next step = expansion budget request.
8. **Seller Scorecard** — 3 sellers responsible for 40% of 1-star reviews. Operational fix = immediate impact on reviews.

---

## Data Connections (Power BI)

Connect to exported CSVs from the Python script:
- `rfm_segments.csv`  → Customer Segments page
- `monthly_summary.csv` → Revenue Trend visuals
- `state_revenue.csv` → Map visual
- `category_revenue.csv` → Category TreeMap

Or connect directly to PostgreSQL using the SQL queries in `sql/novamart_queries.sql`.
