# ============================================================
# NovaMart Analytics — Advanced Add-ons
# 1. Basic CLV Calculation
# 2. Churn Prediction (Logistic Regression)
# 3. Product Recommendation (Item-Item Collaborative Filtering)
#
# HOW TO RUN:
#   python notebooks/advanced_addons.py
#
# PREREQUISITES:
#   Run novamart_analysis.py first to generate rfm_segments.csv
# ============================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
from pathlib import Path
warnings.filterwarnings('ignore')

BASE    = Path(__file__).parent.parent
DATA    = BASE / 'data'
VISUALS = BASE / 'visuals'

BLUE  = '#1A6FBF'
CORAL = '#E05A2B'

print("="*60)
print("  NovaMart — Advanced Analytics Add-ons")
print("="*60)

# ============================================================
# ADD-ON 1 — CUSTOMER LIFETIME VALUE (CLV)
# ============================================================
print("\n[1/3] Computing Customer Lifetime Value (CLV)...")

try:
    orders    = pd.read_csv(DATA/'olist_orders_dataset.csv')
    items     = pd.read_csv(DATA/'olist_order_items_dataset.csv')
    customers = pd.read_csv(DATA/'olist_customers_dataset.csv')

    orders['order_purchase_timestamp'] = pd.to_datetime(orders['order_purchase_timestamp'])
    delivered = orders[orders['order_status'] == 'delivered']

    order_value = items.groupby('order_id')['price'].sum().reset_index()
    order_value.columns = ['order_id', 'order_revenue']

    merged = delivered.merge(order_value, on='order_id').merge(customers, on='customer_id')

    clv_df = (
        merged.groupby('customer_unique_id')
        .agg(
            total_revenue   = ('order_revenue', 'sum'),
            total_orders    = ('order_id',      'count'),
            first_purchase  = ('order_purchase_timestamp', 'min'),
            last_purchase   = ('order_purchase_timestamp', 'max'),
        )
        .reset_index()
    )

    clv_df['lifespan_days'] = (clv_df['last_purchase'] - clv_df['first_purchase']).dt.days
    clv_df['aov']           = clv_df['total_revenue'] / clv_df['total_orders']

    # Purchase frequency = orders per active day (annualized)
    # CLV = AOV × (annual_purchase_frequency) × avg_lifespan_years
    clv_df['annual_freq'] = np.where(
        clv_df['lifespan_days'] > 0,
        clv_df['total_orders'] / (clv_df['lifespan_days'] / 365),
        clv_df['total_orders']  # single-purchase customers
    ).clip(upper=50)

    # Avg lifespan assumption: 2 years for repeat, 0.5 for one-time buyers
    clv_df['est_lifespan_years'] = np.where(clv_df['total_orders'] > 1, 2.0, 0.5)

    clv_df['predicted_clv'] = clv_df['aov'] * clv_df['annual_freq'] * clv_df['est_lifespan_years']

    print(f"\n  CLV Summary:")
    print(f"  Avg CLV (all customers):      BRL {clv_df['predicted_clv'].mean():>8.2f}")
    print(f"  Avg CLV (repeat customers):   BRL {clv_df.loc[clv_df['total_orders']>1,'predicted_clv'].mean():>8.2f}")
    print(f"  Avg CLV (one-time buyers):    BRL {clv_df.loc[clv_df['total_orders']==1,'predicted_clv'].mean():>8.2f}")
    print(f"  Top 10% CLV threshold:        BRL {clv_df['predicted_clv'].quantile(0.9):>8.2f}")

    # Merge CLV with RFM if available
    rfm_path = BASE / 'rfm_segments.csv'
    if rfm_path.exists():
        rfm = pd.read_csv(rfm_path)
        clv_rfm = rfm.merge(
            clv_df[['customer_unique_id','predicted_clv','aov','total_orders']],
            on='customer_unique_id', how='left'
        )
        seg_clv = clv_rfm.groupby('Segment')['predicted_clv'].mean().sort_values(ascending=False)
        print(f"\n  Avg Predicted CLV by Segment:")
        for seg, val in seg_clv.items():
            print(f"    {seg:<25s} BRL {val:>8.2f}")

        # Chart: CLV by segment
        fig, ax = plt.subplots(figsize=(10, 5))
        colors = [BLUE if v == seg_clv.max() else (CORAL if v < 100 else '#5BA8E5')
                  for v in seg_clv.values]
        ax.barh(seg_clv.index[::-1], seg_clv.values[::-1], color=colors[::-1], height=0.6)
        ax.set_xlabel('Avg Predicted CLV (BRL)')
        ax.set_title('NovaMart — Predicted CLV by Customer Segment', fontweight='bold')
        plt.tight_layout()
        plt.savefig(VISUALS/'08_clv_by_segment.png', dpi=150, bbox_inches='tight')
        plt.close()
        print("\n  Saved: 08_clv_by_segment.png")

    clv_df.to_csv(BASE/'customer_clv.csv', index=False)
    print("  Exported: customer_clv.csv")

except FileNotFoundError as e:
    print(f"  [SKIP] {e}")

# ============================================================
# ADD-ON 2 — CHURN PREDICTION (Logistic Regression)
# ============================================================
print("\n[2/3] Building churn prediction model...")

try:
    from sklearn.linear_model    import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing   import StandardScaler
    from sklearn.metrics         import (classification_report,
                                         roc_auc_score, roc_curve)

    rfm_path = BASE / 'rfm_segments.csv'
    if not rfm_path.exists():
        raise FileNotFoundError("rfm_segments.csv not found. Run novamart_analysis.py first.")

    rfm = pd.read_csv(rfm_path)

    # Define churn: recency > 120 days = churned
    CHURN_THRESHOLD = 120
    rfm['churned'] = (rfm['recency'] > CHURN_THRESHOLD).astype(int)

    features = ['frequency', 'monetary', 'R', 'F', 'M']
    X = rfm[features].fillna(0)
    y = rfm['churned']

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler  = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)

    model = LogisticRegression(max_iter=1000, random_state=42)
    model.fit(X_train_s, y_train)

    y_prob = model.predict_proba(X_test_s)[:, 1]
    y_pred = model.predict(X_test_s)
    auc    = roc_auc_score(y_test, y_prob)

    print(f"\n  Churn Model Results (Logistic Regression):")
    print(f"  ROC-AUC Score: {auc:.3f}")
    print(f"\n  Classification Report:")
    print(classification_report(y_test, y_pred, target_names=['Active','Churned']))

    # Feature importance
    coef_df = pd.DataFrame({
        'feature': features,
        'coefficient': model.coef_[0]
    }).sort_values('coefficient', key=abs, ascending=False)
    print("  Top churn predictors:")
    print(coef_df.to_string(index=False))

    # Score all customers & flag top churn risks
    rfm['churn_probability'] = model.predict_proba(scaler.transform(X))[:, 1]
    high_risk = rfm[rfm['churn_probability'] > 0.7].sort_values('churn_probability', ascending=False)
    print(f"\n  High-risk customers (p>0.70): {len(high_risk):,}")
    print(f"  Avg monetary value of high-risk: BRL {high_risk['monetary'].mean():.2f}")

    # ROC Curve chart
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot(fpr, tpr, color=BLUE, lw=2, label=f'ROC Curve (AUC = {auc:.3f})')
    ax.plot([0,1],[0,1], ls='--', color=CORAL, lw=1, label='Random Classifier')
    ax.set_xlabel('False Positive Rate')
    ax.set_ylabel('True Positive Rate')
    ax.set_title('NovaMart — Churn Prediction ROC Curve', fontweight='bold')
    ax.legend()
    plt.tight_layout()
    plt.savefig(VISUALS/'09_churn_roc_curve.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("  Saved: 09_churn_roc_curve.png")

    rfm[['customer_unique_id','churn_probability','Segment','recency','frequency','monetary']]\
        .to_csv(BASE/'churn_scores.csv', index=False)
    print("  Exported: churn_scores.csv")

except FileNotFoundError as e:
    print(f"  [SKIP] {e}")
except Exception as e:
    print(f"  [ERROR] {e}")

# ============================================================
# ADD-ON 3 — PRODUCT RECOMMENDATION (Item-Item Collab Filtering)
# ============================================================
print("\n[3/3] Building product recommendation system...")

try:
    from sklearn.metrics.pairwise import cosine_similarity

    orders    = pd.read_csv(DATA/'olist_orders_dataset.csv')
    items     = pd.read_csv(DATA/'olist_order_items_dataset.csv')
    customers = pd.read_csv(DATA/'olist_customers_dataset.csv')
    products  = pd.read_csv(DATA/'olist_products_dataset.csv')
    category_translation = pd.read_csv(DATA/'product_category_name_translation.csv')

    delivered = orders[orders['order_status']=='delivered'][['order_id','customer_id']]
    data = (
        delivered
        .merge(items[['order_id','product_id']], on='order_id')
        .merge(customers[['customer_id','customer_unique_id']], on='customer_id')
    )

    # Use categories for recommendation (less sparse than product_id)
    products_en = products.merge(category_translation, on='product_category_name', how='left')
    data = data.merge(products_en[['product_id','product_category_name_english']], on='product_id', how='left')
    data.dropna(subset=['product_category_name_english'], inplace=True)

    # Build customer × category matrix (binary: bought or not)
    top_cats = data['product_category_name_english'].value_counts().head(30).index
    data_top  = data[data['product_category_name_english'].isin(top_cats)]

    customer_cat = (
        data_top
        .groupby(['customer_unique_id','product_category_name_english'])
        .size()
        .unstack(fill_value=0)
        .clip(upper=1)  # binary
    )

    # Item-item similarity
    item_sim = pd.DataFrame(
        cosine_similarity(customer_cat.T),
        index=customer_cat.columns,
        columns=customer_cat.columns
    )

    def get_recommendations(category, top_n=5):
        """Return top N categories most similar to input category."""
        if category not in item_sim.index:
            return []
        similar = item_sim[category].drop(index=category).sort_values(ascending=False).head(top_n)
        return list(zip(similar.index, similar.values.round(3)))

    # Sample recommendations
    test_cats = ['health_beauty', 'computers_accessories', 'sports_leisure', 'bed_bath_table']
    print(f"\n  Sample Cross-Sell Recommendations:")
    print(f"  {'Category':<30} → {'Top Recommendations'}")
    print(f"  {'-'*70}")
    for cat in test_cats:
        recs = get_recommendations(cat, top_n=3)
        if recs:
            rec_str = ', '.join([f"{r[0]} ({r[1]:.2f})" for r in recs])
            print(f"  {cat:<30} → {rec_str}")

    # Export similarity matrix
    item_sim.to_csv(BASE/'category_similarity_matrix.csv')
    print("\n  Exported: category_similarity_matrix.csv")
    print("  (Load into Power BI to build 'Customers also bought' widget)")

except FileNotFoundError as e:
    print(f"  [SKIP] {e}")
except Exception as e:
    print(f"  [ERROR] {e}")

print("\n" + "="*60)
print("  Advanced Add-ons Complete")
print("  Outputs: visuals/08_*, visuals/09_*, customer_clv.csv,")
print("           churn_scores.csv, category_similarity_matrix.csv")
print("="*60 + "\n")
