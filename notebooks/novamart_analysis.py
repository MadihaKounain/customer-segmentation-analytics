# ============================================================
# NovaMart E-Commerce Analytics | Senior Data Analyst Project
# Author: Your Name
# Dataset: Olist Brazilian E-Commerce (Kaggle)
# Dataset URL: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
# ============================================================
#
# HOW TO RUN:
#   python novamart_analysis.py
#
# OUTPUT:
#   ../visuals/01_monthly_revenue_trend.png
#   ../visuals/02_category_performance.png
#   ../visuals/03_geographic_insights.png
#   ../visuals/04_delivery_satisfaction.png
#   ../visuals/05_rfm_segmentation.png
#   ../visuals/06_cohort_retention.png
#   ../visuals/07_payment_analysis.png
#   rfm_segments.csv  (for Power BI / Tableau)
#   monthly_summary.csv
# ============================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# ── Paths ────────────────────────────────────────────────────
BASE     = Path(__file__).parent.parent
DATA     = BASE / 'data'
VISUALS  = BASE / 'visuals'
VISUALS.mkdir(exist_ok=True)

# ── Plotting Style ───────────────────────────────────────────
plt.rcParams.update({
    'figure.facecolor': '#FAFAFA',
    'axes.facecolor':   '#FAFAFA',
    'axes.spines.top':  False,
    'axes.spines.right':False,
    'font.family':      'DejaVu Sans',
    'axes.labelcolor':  '#444',
    'xtick.color':      '#666',
    'ytick.color':      '#666',
    'figure.dpi':       130,
})

BLUE    = '#1A6FBF'
CORAL   = '#E05A2B'
GRAY    = '#BFC1C9'
TEAL    = '#1D9E75'

SEGMENT_COLORS = {
    'Champions':           '#1A6FBF',
    'Loyal Customers':     '#2E96D4',
    'Potential Loyalists': '#5BB8E8',
    'Promising (New)':     '#8DCFEE',
    'At-Risk':             '#E05A2B',
    'Cannot Lose Them':    '#C73E12',
    'Hibernating':         '#BFC1C9',
    'Lost':                '#888B94',
}

# ============================================================
# SECTION 1 — DATA LOADING
# ============================================================
print("\n" + "="*60)
print("  NovaMart Analytics Pipeline — Starting...")
print("="*60)

def load_csv(filename):
    path = DATA / filename
    if not path.exists():
        raise FileNotFoundError(
            f"\n[ERROR] Missing file: {path}\n"
            f"  Download the dataset from:\n"
            f"  https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce\n"
            f"  and place all CSV files in the 'data/' folder.\n"
        )
    df = pd.read_csv(path)
    print(f"  Loaded {filename:<50s} — {len(df):>7,} rows")
    return df

print("\n[1/7] Loading raw data...")
orders               = load_csv('olist_orders_dataset.csv')
items                = load_csv('olist_order_items_dataset.csv')
customers            = load_csv('olist_customers_dataset.csv')
products             = load_csv('olist_products_dataset.csv')
reviews              = load_csv('olist_order_reviews_dataset.csv')
payments             = load_csv('olist_order_payments_dataset.csv')
category_translation = load_csv('product_category_name_translation.csv')

# ============================================================
# SECTION 2 — DATA CLEANING
# ============================================================
print("\n[2/7] Cleaning data...")

# 2.1 Filter delivered orders only
orders_clean = orders[orders['order_status'] == 'delivered'].copy()
print(f"  Delivered orders: {len(orders_clean):,} / {len(orders):,} ({len(orders_clean)/len(orders)*100:.1f}%)")

# 2.2 Parse datetimes
date_cols = [
    'order_purchase_timestamp',
    'order_approved_at',
    'order_delivered_carrier_date',
    'order_delivered_customer_date',
    'order_estimated_delivery_date',
]
for col in date_cols:
    orders_clean[col] = pd.to_datetime(orders_clean[col])

# 2.3 Remove duplicates
before = len(orders_clean)
orders_clean.drop_duplicates(subset='order_id', inplace=True)
print(f"  Duplicate orders removed: {before - len(orders_clean)}")

# 2.4 Impute missing delivery dates
missing = orders_clean['order_delivered_customer_date'].isna().sum()
orders_clean['order_delivered_customer_date'].fillna(
    orders_clean['order_estimated_delivery_date'], inplace=True)
print(f"  Imputed {missing} missing delivery dates with estimated date")

# 2.5 Aggregate order-level revenue
order_revenue = (
    items
    .groupby('order_id', as_index=False)
    .agg(
        total_price   = ('price',         'sum'),
        total_freight = ('freight_value', 'sum'),
        num_items     = ('order_item_id', 'count'),
    )
)
order_revenue['order_value'] = order_revenue['total_price'] + order_revenue['total_freight']

# 2.6 Build master dataframe
master = (
    orders_clean
    .merge(order_revenue, on='order_id', how='left')
    .merge(customers,     on='customer_id', how='left')
    .merge(
        reviews.drop_duplicates('order_id')[['order_id','review_score']],
        on='order_id', how='left'
    )
)

# 2.7 Feature engineering
master['purchase_month']  = master['order_purchase_timestamp'].dt.to_period('M')
master['purchase_year']   = master['order_purchase_timestamp'].dt.year
master['purchase_dow']    = master['order_purchase_timestamp'].dt.day_name()
master['purchase_hour']   = master['order_purchase_timestamp'].dt.hour
master['delivery_days']   = (
    master['order_delivered_customer_date'] - master['order_purchase_timestamp']
).dt.days
master['is_late']         = (
    master['order_delivered_customer_date'] > master['order_estimated_delivery_date']
)
master['late_days']       = (
    master['order_delivered_customer_date'] - master['order_estimated_delivery_date']
).dt.days.clip(lower=0)

# Products with English category names
products_en = products.merge(category_translation, on='product_category_name', how='left')
items_cat   = items.merge(
    products_en[['product_id','product_category_name_english']],
    on='product_id', how='left'
)

print(f"\n  Master dataset built:")
print(f"    Orders:           {len(master):,}")
print(f"    Unique customers: {master['customer_unique_id'].nunique():,}")
print(f"    Date range:       {master['order_purchase_timestamp'].min().date()} → {master['order_purchase_timestamp'].max().date()}")
print(f"    Total revenue:    BRL {master['total_price'].sum():,.0f}")

# ============================================================
# SECTION 3 — EDA VISUALIZATIONS
# ============================================================
print("\n[3/7] Running EDA & generating charts...")

# ── Chart 1: Monthly Revenue Trend ──────────────────────────
monthly = (
    master
    .groupby('purchase_month', as_index=False)
    .agg(revenue=('total_price','sum'), orders=('order_id','count'))
)
monthly['purchase_month_dt'] = monthly['purchase_month'].dt.to_timestamp()
monthly['AOV'] = monthly['revenue'] / monthly['orders']

fig, axes = plt.subplots(2, 1, figsize=(14, 8), gridspec_kw={'height_ratios':[3,1]})
fig.suptitle('NovaMart — Monthly Revenue & AOV Trend\n(Delivered Orders Only)',
             fontsize=14, fontweight='bold', y=1.01)

ax1 = axes[0]
ax1.fill_between(monthly['purchase_month_dt'], monthly['revenue'], alpha=0.12, color=BLUE)
ax1.plot(monthly['purchase_month_dt'], monthly['revenue'],
         color=BLUE, lw=2.5, marker='o', markersize=4)
ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f'BRL {x/1e6:.2f}M'))
ax1.set_ylabel('Monthly Revenue')

peak = monthly.loc[monthly['revenue'].idxmax()]
ax1.annotate(f"Peak: BRL {peak['revenue']/1e6:.2f}M\n(Nov 2017 — Black Friday)",
             xy=(peak['purchase_month_dt'], peak['revenue']),
             xytext=(40, -50), textcoords='offset points',
             arrowprops=dict(arrowstyle='->', color=CORAL, lw=1.5),
             color=CORAL, fontsize=9.5, fontweight='bold')

ax2 = axes[1]
ax2.bar(monthly['purchase_month_dt'], monthly['AOV'], color=CORAL, alpha=0.75, width=20)
ax2.axhline(monthly['AOV'].mean(), ls='--', color='#888', lw=1,
            label=f"Mean AOV: BRL {monthly['AOV'].mean():.0f}")
ax2.set_ylabel('AOV (BRL)')
ax2.set_xlabel('Month')
ax2.legend(fontsize=9)

plt.tight_layout()
plt.savefig(VISUALS/'01_monthly_revenue_trend.png', dpi=150, bbox_inches='tight')
plt.close()
print("  Saved: 01_monthly_revenue_trend.png")

# ── Chart 2: Category Performance ───────────────────────────
cat_rev = (
    items_cat
    .merge(orders_clean[['order_id']], on='order_id')
    .groupby('product_category_name_english', as_index=False)
    .agg(revenue=('price','sum'), orders=('order_id','nunique'))
    .dropna(subset=['product_category_name_english'])
    .sort_values('revenue', ascending=False)
    .head(15)
)
cat_rev['avg_price'] = cat_rev['revenue'] / cat_rev['orders']

fig, axes = plt.subplots(1, 2, figsize=(16, 7))
fig.suptitle('NovaMart — Category Performance Analysis', fontsize=14, fontweight='bold')

colors_15 = [BLUE if i < 5 else (TEAL if i < 10 else GRAY) for i in range(len(cat_rev))]
axes[0].barh(cat_rev['product_category_name_english'][::-1],
             cat_rev['revenue'][::-1]/1e6, color=colors_15[::-1], height=0.65)
axes[0].set_xlabel('Revenue (BRL Millions)')
axes[0].set_title('Top 15 Categories by Revenue', fontweight='bold')

axes[1].scatter(cat_rev['orders'], cat_rev['avg_price'],
                s=cat_rev['revenue']/2500, alpha=0.75,
                c=range(len(cat_rev)), cmap='Blues_r', edgecolors='white', lw=0.8)
for _, row in cat_rev.iterrows():
    axes[1].annotate(row['product_category_name_english'][:14],
                     (row['orders'], row['avg_price']), fontsize=7.5, color='#444')
axes[1].set_xlabel('Number of Orders')
axes[1].set_ylabel('Avg Product Price (BRL)')
axes[1].set_title('Volume vs. Avg Price\n(bubble size = total revenue)', fontweight='bold')

plt.tight_layout()
plt.savefig(VISUALS/'02_category_performance.png', dpi=150, bbox_inches='tight')
plt.close()
print("  Saved: 02_category_performance.png")

# ── Chart 3: Geographic Insights ────────────────────────────
state_rev = (
    master
    .groupby('customer_state', as_index=False)
    .agg(revenue=('total_price','sum'), customers=('customer_unique_id','nunique'))
)
state_rev['rev_per_customer'] = state_rev['revenue'] / state_rev['customers']
state_rev.sort_values('revenue', ascending=False, inplace=True)

fig, axes = plt.subplots(1, 2, figsize=(14, 6))
fig.suptitle('NovaMart — Geographic Revenue (State Level)', fontsize=14, fontweight='bold')

axes[0].barh(state_rev.head(10)['customer_state'][::-1],
             state_rev.head(10)['revenue'][::-1]/1e6, color=BLUE, alpha=0.85)
axes[0].set_title('Top 10 States — Total Revenue', fontweight='bold')
axes[0].set_xlabel('Revenue (BRL M)')

bar_colors = [CORAL if s in ['MG','RS','PR'] else TEAL
              for s in state_rev.head(10)['customer_state'][::-1]]
axes[1].barh(state_rev.head(10)['customer_state'][::-1],
             state_rev.head(10)['rev_per_customer'][::-1], color=bar_colors)
axes[1].set_title('Revenue per Customer by State\n(Coral = expansion opportunity)', fontweight='bold')
axes[1].set_xlabel('BRL per Customer')

plt.tight_layout()
plt.savefig(VISUALS/'03_geographic_insights.png', dpi=150, bbox_inches='tight')
plt.close()
print("  Saved: 03_geographic_insights.png")

# ── Chart 4: Delivery & Satisfaction ────────────────────────
late_pct          = master['is_late'].mean() * 100
avg_review_late   = master.loc[master['is_late'],  'review_score'].mean()
avg_review_ontime = master.loc[~master['is_late'], 'review_score'].mean()

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
fig.suptitle('NovaMart — Delivery Performance & Customer Satisfaction', fontsize=14, fontweight='bold')

axes[0].hist(master['delivery_days'].dropna().clip(0, 60), bins=50,
             color=BLUE, edgecolor='white', alpha=0.85)
axes[0].axvline(master['delivery_days'].median(), color=CORAL, lw=2,
                label=f"Median: {master['delivery_days'].median():.0f} days")
axes[0].set_xlabel('Days to Deliver')
axes[0].set_ylabel('Number of Orders')
axes[0].set_title('Delivery Time Distribution', fontweight='bold')
axes[0].legend()

review_groups = {}
for is_late, label in [(False,'On-Time'), (True,'Late')]:
    counts = master.loc[master['is_late']==is_late, 'review_score'].value_counts(normalize=True).sort_index()
    review_groups[label] = counts

x = np.arange(1, 6)
w = 0.35
axes[1].bar(x - w/2, [review_groups['On-Time'].get(i,0)*100 for i in range(1,6)],
            width=w, label=f'On-Time (avg {avg_review_ontime:.2f}★)', color=BLUE, alpha=0.85)
axes[1].bar(x + w/2, [review_groups['Late'].get(i,0)*100 for i in range(1,6)],
            width=w, label=f'Late (avg {avg_review_late:.2f}★)', color=CORAL, alpha=0.85)
axes[1].set_xticks(x)
axes[1].set_xticklabels(['1★','2★','3★','4★','5★'])
axes[1].set_ylabel('% of Orders')
axes[1].set_title('Review Scores: On-Time vs Late', fontweight='bold')
axes[1].legend()

plt.tight_layout()
plt.savefig(VISUALS/'04_delivery_satisfaction.png', dpi=150, bbox_inches='tight')
plt.close()
print(f"  Saved: 04_delivery_satisfaction.png")
print(f"  Late delivery rate: {late_pct:.1f}% | Review delta: {avg_review_late-avg_review_ontime:.2f} stars")

# ============================================================
# SECTION 4 — RFM CUSTOMER SEGMENTATION
# ============================================================
print("\n[4/7] Building RFM segmentation...")

snapshot_date = master['order_purchase_timestamp'].max() + pd.Timedelta(days=1)
rfm_window    = snapshot_date - pd.Timedelta(days=365)

rfm_raw = (
    master[master['order_purchase_timestamp'] >= rfm_window]
    .groupby('customer_unique_id', as_index=False)
    .agg(
        last_purchase = ('order_purchase_timestamp','max'),
        frequency     = ('order_id','count'),
        monetary      = ('total_price','sum'),
    )
)
rfm_raw['recency'] = (snapshot_date - rfm_raw['last_purchase']).dt.days

# Score 1–5 (5 = best)
rfm_raw['R'] = pd.qcut(rfm_raw['recency'], q=5, labels=[5,4,3,2,1]).astype(int)
rfm_raw['F'] = pd.qcut(rfm_raw['frequency'].rank(method='first'), q=5, labels=[1,2,3,4,5]).astype(int)
rfm_raw['M'] = pd.qcut(rfm_raw['monetary'],  q=5, labels=[1,2,3,4,5]).astype(int)
rfm_raw['RFM_Score'] = rfm_raw['R']*100 + rfm_raw['F']*10 + rfm_raw['M']

def segment(row):
    r, f, m = row['R'], row['F'], row['M']
    if   r >= 4 and f >= 4:                     return 'Champions'
    elif r >= 3 and f >= 3 and m >= 3:           return 'Loyal Customers'
    elif r >= 4 and f <= 2:                      return 'Promising (New)'
    elif r >= 3 and f <= 2 and m >= 3:           return 'Potential Loyalists'
    elif r == 2 and f >= 2:                      return 'At-Risk'
    elif r == 1 and f >= 3:                      return 'Cannot Lose Them'
    elif r == 1 and f <= 2:                      return 'Lost'
    else:                                        return 'Hibernating'

rfm_raw['Segment'] = rfm_raw.apply(segment, axis=1)

segment_summary = (
    rfm_raw.groupby('Segment', as_index=False)
    .agg(
        customers     = ('customer_unique_id','count'),
        avg_monetary  = ('monetary','mean'),
        avg_recency   = ('recency','mean'),
        total_revenue = ('monetary','sum'),
    )
    .sort_values('total_revenue', ascending=False)
)
segment_summary['revenue_share'] = segment_summary['total_revenue'] / segment_summary['total_revenue'].sum() * 100

print("\n  RFM Segment Summary:")
print(f"  {'Segment':<22} {'Customers':>10} {'Avg Spend':>12} {'Rev Share':>10}")
print(f"  {'-'*56}")
for _, row in segment_summary.iterrows():
    print(f"  {row['Segment']:<22} {row['customers']:>10,} {row['avg_monetary']:>11.0f} {row['revenue_share']:>9.1f}%")

# Export for BI tools
rfm_raw.to_csv(BASE/'rfm_segments.csv', index=False)
print(f"\n  Exported: rfm_segments.csv ({len(rfm_raw):,} customers)")

# ── Chart 5: RFM Segmentation ───────────────────────────────
fig, axes = plt.subplots(1, 3, figsize=(18, 6))
fig.suptitle('NovaMart — RFM Customer Segmentation', fontsize=14, fontweight='bold')

seg_sorted  = segment_summary.sort_values('customers', ascending=False)
seg_colors  = [SEGMENT_COLORS.get(s,'#CCC') for s in seg_sorted['Segment']]

axes[0].barh(seg_sorted['Segment'][::-1], seg_sorted['customers'][::-1],
             color=seg_colors[::-1], height=0.6)
axes[0].set_title('Customers per Segment', fontweight='bold')
axes[0].set_xlabel('Customers')

wedge_colors = [SEGMENT_COLORS.get(s,'#CCC') for s in segment_summary['Segment']]
axes[1].pie(segment_summary['total_revenue'],
            labels=segment_summary['Segment'],
            colors=wedge_colors,
            autopct='%1.1f%%', startangle=90,
            wedgeprops={'edgecolor':'white','linewidth':1.5},
            textprops={'fontsize':8})
axes[1].set_title('Revenue Share by Segment', fontweight='bold')

for _, row in segment_summary.iterrows():
    axes[2].scatter(row['avg_recency'], row['avg_monetary'],
                    s=row['customers']*2, alpha=0.8,
                    color=SEGMENT_COLORS.get(row['Segment'],'#CCC'),
                    edgecolors='white', lw=1)
    axes[2].annotate(row['Segment'], (row['avg_recency'], row['avg_monetary']),
                     fontsize=8, color='#333')
axes[2].set_xlabel('Avg Recency (days since last purchase)')
axes[2].set_ylabel('Avg Monetary Value (BRL)')
axes[2].set_title('Segment Map: Recency vs. Value\n(bubble = customer count)', fontweight='bold')

plt.tight_layout()
plt.savefig(VISUALS/'05_rfm_segmentation.png', dpi=150, bbox_inches='tight')
plt.close()
print("  Saved: 05_rfm_segmentation.png")

# ============================================================
# SECTION 5 — COHORT RETENTION ANALYSIS
# ============================================================
print("\n[5/7] Computing cohort retention...")

master['cohort_month'] = (
    master.groupby('customer_unique_id')['order_purchase_timestamp']
    .transform('min').dt.to_period('M')
)
master['order_month']   = master['order_purchase_timestamp'].dt.to_period('M')
master['cohort_index']  = (
    (master['order_month'] - master['cohort_month']).apply(lambda x: x.n)
)

cohort_data = (
    master
    .groupby(['cohort_month','cohort_index'])['customer_unique_id']
    .nunique().reset_index()
    .rename(columns={'customer_unique_id':'customers'})
)
cohort_pivot = cohort_data.pivot(index='cohort_month', columns='cohort_index', values='customers')
cohort_size  = cohort_pivot.iloc[:,0]
retention    = cohort_pivot.divide(cohort_size, axis=0)

fig, ax = plt.subplots(figsize=(14, 8))
sns.heatmap(
    retention.iloc[:18, :8],
    annot=True, fmt='.1%', cmap='Blues',
    linewidths=0.5, linecolor='white',
    ax=ax, vmin=0, vmax=0.2,
    annot_kws={'size': 9}
)
ax.set_title('NovaMart — Cohort Retention Matrix\n(% of original cohort returning each month)',
             fontsize=13, fontweight='bold')
ax.set_xlabel('Months Since First Purchase')
ax.set_ylabel('Cohort (First Purchase Month)')
plt.tight_layout()
plt.savefig(VISUALS/'06_cohort_retention.png', dpi=150, bbox_inches='tight')
plt.close()
print("  Saved: 06_cohort_retention.png")

# ============================================================
# SECTION 6 — PAYMENT METHOD ANALYSIS
# ============================================================
print("\n[6/7] Analysing payment methods...")

pay_merged = payments.merge(orders_clean[['order_id']], on='order_id')
pay_summary = (
    pay_merged
    .groupby('payment_type', as_index=False)
    .agg(orders=('order_id','nunique'), revenue=('payment_value','sum'), avg_installments=('payment_installments','mean'))
    .sort_values('revenue', ascending=False)
)

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
fig.suptitle('NovaMart — Payment Method Analysis', fontsize=13, fontweight='bold')

axes[0].bar(pay_summary['payment_type'], pay_summary['revenue']/1e6,
            color=[BLUE, TEAL, CORAL, GRAY][:len(pay_summary)], alpha=0.85)
axes[0].set_ylabel('Revenue (BRL M)')
axes[0].set_title('Revenue by Payment Method', fontweight='bold')
axes[0].set_xlabel('')

axes[1].bar(pay_summary['payment_type'], pay_summary['avg_installments'],
            color=[BLUE, TEAL, CORAL, GRAY][:len(pay_summary)], alpha=0.85)
axes[1].set_ylabel('Avg Installments')
axes[1].set_title('Avg Installments by Payment Method', fontweight='bold')

plt.tight_layout()
plt.savefig(VISUALS/'07_payment_analysis.png', dpi=150, bbox_inches='tight')
plt.close()
print("  Saved: 07_payment_analysis.png")

# ============================================================
# SECTION 7 — EXPORT SUMMARY CSVs
# ============================================================
print("\n[7/7] Exporting summary CSVs...")

monthly_export = monthly.copy()
monthly_export['purchase_month'] = monthly_export['purchase_month'].astype(str)
monthly_export.drop(columns=['purchase_month_dt'], inplace=True)
monthly_export.to_csv(BASE/'monthly_summary.csv', index=False)
print("  Exported: monthly_summary.csv")

state_rev.to_csv(BASE/'state_revenue.csv', index=False)
print("  Exported: state_revenue.csv")

cat_rev.to_csv(BASE/'category_revenue.csv', index=False)
print("  Exported: category_revenue.csv")

# ── Final Summary ────────────────────────────────────────────
print("\n" + "="*60)
print("  ANALYSIS COMPLETE")
print("="*60)
print(f"  Total Revenue Analyzed:  BRL {master['total_price'].sum():>12,.0f}")
print(f"  Total Orders:            {len(master):>12,}")
print(f"  Unique Customers:        {master['customer_unique_id'].nunique():>12,}")
print(f"  Repeat Purchase Rate:    {(master.groupby('customer_unique_id')['order_id'].count()>1).mean()*100:>11.1f}%")
print(f"  Avg Review Score:        {master['review_score'].mean():>11.2f}/5")
print(f"  Late Delivery Rate:      {master['is_late'].mean()*100:>11.1f}%")
print(f"  RFM Segments:            {rfm_raw['Segment'].nunique():>12}")
print(f"\n  Visuals saved to:  {VISUALS}/")
print(f"  CSVs saved to:     {BASE}/")
print("="*60 + "\n")
