#!/usr/bin/env python3
"""
NovaMart Analytics — Setup Checker
Run this first to verify your environment is ready.
Usage: python setup_check.py
"""

import sys
import subprocess
from pathlib import Path

BASE = Path(__file__).parent

REQUIRED_PACKAGES = [
    'pandas', 'numpy', 'matplotlib', 'seaborn', 'sklearn'
]

REQUIRED_CSV_FILES = [
    'olist_orders_dataset.csv',
    'olist_order_items_dataset.csv',
    'olist_customers_dataset.csv',
    'olist_products_dataset.csv',
    'olist_order_reviews_dataset.csv',
    'olist_order_payments_dataset.csv',
    'product_category_name_translation.csv',
]

def check(label, ok, fix=''):
    status = '✓' if ok else '✗'
    print(f"  [{status}] {label}")
    if not ok and fix:
        print(f"       → FIX: {fix}")
    return ok

print("\n" + "="*55)
print("  NovaMart Analytics — Environment Check")
print("="*55)

all_ok = True

print("\n[1] Python Version")
py_ok = sys.version_info >= (3, 8)
all_ok &= check(f"Python {sys.version.split()[0]}", py_ok,
                "Upgrade to Python 3.8+: https://python.org")

print("\n[2] Required Packages")
for pkg in REQUIRED_PACKAGES:
    try:
        __import__(pkg)
        check(pkg, True)
    except ImportError:
        all_ok &= check(pkg, False, f"pip install {pkg}")

print("\n[3] Data Files (in data/ folder)")
data_dir = BASE / 'data'
data_dir.mkdir(exist_ok=True)
for fname in REQUIRED_CSV_FILES:
    found = (data_dir / fname).exists()
    all_ok &= check(fname, found,
                    "Download from https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce")

print("\n[4] Output Directories")
for d in ['visuals', 'notebooks', 'sql', 'dashboard']:
    (BASE / d).mkdir(exist_ok=True)
    check(f"{d}/ folder exists", True)

print("\n" + "="*55)
if all_ok:
    print("  ✓ All checks passed! Ready to run:")
    print("    python notebooks/novamart_analysis.py")
    print("    python notebooks/advanced_addons.py")
else:
    print("  ✗ Fix the issues above, then re-run this checker.")
print("="*55 + "\n")
