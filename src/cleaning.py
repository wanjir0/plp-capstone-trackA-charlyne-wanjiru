"""
cleaning.py - Reusable cleaning pipeline for the Olist e-commerce dataset.

Main entry point:
    tables, log = clean_olist("data/raw")

Returns
    tables : dict of clean pandas DataFrames, keyed by table name
    log    : DataFrame recording every cleaning step (table, step,
             quality dimension, rows before/after, rows affected, reason)

Also provides:
    save_to_sqlite(tables, "data/processed/olist.db")

Works the same locally and in Google Colab, as long as raw_dir points at
the folder holding the Olist files (.zip or .csv).
"""

from pathlib import Path
import sqlite3

import pandas as pd

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

# Analysis window: months outside this range have too few orders to be reliable.
WINDOW_START = "2017-01-01"
WINDOW_END = "2018-09-01"  # exclusive -> keeps Jan 2017 to Aug 2018

# Two categories present in products but missing from the translation file.
MANUAL_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_and_food_preparers",
}

# File name prefix for each table (matches both .zip and .csv versions).
FILES = {
    "orders": "olist_orders_dataset",
    "order_items": "olist_order_items_dataset",
    "customers": "olist_customers_dataset",
    "payments": "olist_order_payments_dataset",
    "reviews": "olist_order_reviews_dataset",
    "products": "olist_products_dataset",
    "sellers": "olist_sellers_dataset",
    "translation": "product_category_name_translation",
}


# ---------------------------------------------------------------------------
# Cleaning log helper
# ---------------------------------------------------------------------------

class CleaningLog:
    """Collects one record per cleaning step."""

    def __init__(self):
        self.records = []

    def add(self, table, step, dimension, before, after, affected, reason):
        self.records.append({
            "table": table,
            "step": step,
            "dimension": dimension,
            "rows_before": before,
            "rows_after": after,
            "rows_affected": int(affected),
            "reason": reason,
        })

    def to_frame(self):
        return pd.DataFrame(self.records)


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def load_raw(raw_dir):
    """Load every Olist table from raw_dir. Accepts .zip or .csv files."""
    raw_dir = Path(raw_dir)
    raw = {}
    for name, prefix in FILES.items():
        matches = sorted(raw_dir.glob(f"{prefix}*.zip")) + sorted(raw_dir.glob(f"{prefix}*.csv"))
        if not matches:
            raise FileNotFoundError(f"No file starting with '{prefix}' found in {raw_dir}")
        raw[name] = pd.read_csv(matches[0])  # pandas unzips single-file zips automatically
    return raw


# ---------------------------------------------------------------------------
# Main cleaning function
# ---------------------------------------------------------------------------

def clean_olist(raw_dir="data/raw"):
    """Clean all Olist tables. Returns (tables, log_dataframe)."""
    raw = load_raw(raw_dir)
    log = CleaningLog()
    t = {k: v.copy() for k, v in raw.items()}

    # ---- Uniqueness: exact duplicate rows in every table -----------------
    for name, df in t.items():
        n = len(df)
        t[name] = df.drop_duplicates()
        log.add(name, "Drop exact duplicate rows", "Uniqueness", n, len(t[name]),
                n - len(t[name]), "Identical rows add no information and double-count values")

    # ---- Consistency: fix misspelt column names --------------------------
    t["products"] = t["products"].rename(columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    })
    log.add("products", "Rename misspelt columns (lenght -> length)", "Consistency",
            len(t["products"]), len(t["products"]), 0,
            "Source column names contain typos; corrected for readable code")

    # ---- Validity: parse dates -------------------------------------------
    o = t["orders"]
    date_cols = ["order_purchase_timestamp", "order_approved_at",
                 "order_delivered_carrier_date", "order_delivered_customer_date",
                 "order_estimated_delivery_date"]
    for c in date_cols:
        o[c] = pd.to_datetime(o[c], errors="coerce")
    log.add("orders", "Convert date columns to datetime", "Validity", len(o), len(o), 0,
            "Dates stored as text; datetime needed for time-series and delivery calculations")

    # ---- Timeliness: restrict to analysis window --------------------------
    n = len(o)
    o = o[(o["order_purchase_timestamp"] >= WINDOW_START) &
          (o["order_purchase_timestamp"] < WINDOW_END)].copy()
    log.add("orders", f"Keep orders from {WINDOW_START} to before {WINDOW_END}", "Timeliness",
            n, len(o), n - len(o),
            "Sep-Dec 2016 and Sep-Oct 2018 have very few orders and would distort trends")

    # ---- Accuracy: delivered date before purchase date -------------------
    bad = o["order_delivered_customer_date"] < o["order_purchase_timestamp"]
    o.loc[bad, "order_delivered_customer_date"] = pd.NaT
    log.add("orders", "Blank delivery dates earlier than purchase date", "Accuracy",
            len(o), len(o), bad.sum(), "A delivery cannot happen before the order was placed")

    # ---- Completeness: delivered orders with no delivery date -------------
    o["is_delivered"] = o["order_status"].eq("delivered")
    missing = o["is_delivered"] & o["order_delivered_customer_date"].isna()
    log.add("orders", "Flag delivered orders missing a delivery date", "Completeness",
            len(o), len(o), missing.sum(),
            "Kept for revenue; excluded from delivery-time analysis (delivery_days is blank)")
    non_deliv_missing = (~o["is_delivered"]) & o["order_delivered_customer_date"].isna()
    log.add("orders", "Note non-delivered orders without delivery date", "Completeness",
            len(o), len(o), non_deliv_missing.sum(),
            "Expected: cancelled/unavailable/in-transit orders were never delivered; not an error")

    # Derived fields
    o["order_month"] = o["order_purchase_timestamp"].dt.to_period("M").astype(str)
    o["delivery_days"] = (o["order_delivered_customer_date"] - o["order_purchase_timestamp"]).dt.days
    o["is_late"] = (o["order_delivered_customer_date"] > o["order_estimated_delivery_date"]).astype("boolean")
    o.loc[o["order_delivered_customer_date"].isna(), "is_late"] = pd.NA  # unknown if never delivered
    log.add("orders", "Add order_month, delivery_days, is_late", "Consistency",
            len(o), len(o), 0, "Derived fields needed for trend and delivery analysis")
    t["orders"] = o
    valid_orders = set(o["order_id"])

    # ---- Integrity: keep child rows that belong to orders in the window ---
    for name in ["order_items", "payments", "reviews"]:
        df = t[name]
        n = len(df)
        t[name] = df[df["order_id"].isin(valid_orders)].copy()
        log.add(name, "Keep rows linked to orders in analysis window", "Consistency",
                n, len(t[name]), n - len(t[name]),
                "Referential integrity: every row must match a kept order")

    # ---- Order items: validity of price and revenue ------------------------
    oi = t["order_items"]
    n = len(oi)
    oi = oi[(oi["price"] > 0) & (oi["freight_value"] >= 0)].copy()
    log.add("order_items", "Drop non-positive prices / negative freight", "Validity",
            n, len(oi), n - len(oi), "Prices must be positive and freight cannot be negative")
    oi["revenue"] = oi["price"] + oi["freight_value"]
    oi["shipping_limit_date"] = pd.to_datetime(oi["shipping_limit_date"], errors="coerce")
    t["order_items"] = oi

    # ---- Payments: invalid payment type ------------------------------------
    p = t["payments"]
    n = len(p)
    p = p[p["payment_type"] != "not_defined"].copy()
    log.add("payments", "Drop payment_type 'not_defined'", "Validity", n, len(p), n - len(p),
            "Not a real payment method; cannot be analysed")
    t["payments"] = p

    # ---- Reviews: privacy, validity, one review per order -------------------
    r = t["reviews"]
    r = r.drop(columns=["review_comment_title", "review_comment_message"])
    log.add("reviews", "Drop review comment title and message", "Privacy",
            len(r), len(r), 0, "Free text may contain personal details; only the score is analysed")
    n = len(r)
    r = r[r["review_score"].between(1, 5)].copy()
    log.add("reviews", "Keep review scores between 1 and 5", "Validity", n, len(r), n - len(r),
            "Scores outside 1-5 are impossible")
    r["review_creation_date"] = pd.to_datetime(r["review_creation_date"], errors="coerce")
    r["review_answer_timestamp"] = pd.to_datetime(r["review_answer_timestamp"], errors="coerce")
    n = len(r)
    r = (r.sort_values("review_answer_timestamp")
          .drop_duplicates(subset="order_id", keep="last"))
    log.add("reviews", "Keep latest review per order", "Uniqueness", n, len(r), n - len(r),
            "Some orders have several reviews; one score per order avoids double counting")
    t["reviews"] = r

    # ---- Products: missing categories and translation ----------------------
    pr = t["products"]
    miss = pr["product_category_name"].isna()
    pr["product_category_name"] = pr["product_category_name"].fillna("unknown")
    log.add("products", "Fill missing category with 'unknown'", "Completeness",
            len(pr), len(pr), miss.sum(), "Sales for these products are real, so rows are kept")
    tr = t["translation"]
    extra = pd.DataFrame({"product_category_name": list(MANUAL_TRANSLATIONS) + ["unknown"],
                          "product_category_name_english": list(MANUAL_TRANSLATIONS.values()) + ["unknown"]})
    tr = pd.concat([tr, extra], ignore_index=True).drop_duplicates("product_category_name")
    log.add("translation", "Add missing category translations", "Completeness",
            len(t["translation"]), len(tr), len(tr) - len(t["translation"]),
            "Two categories plus 'unknown' had no English name")
    t["translation"] = tr
    pr = pr.merge(tr, on="product_category_name", how="left")
    pr = pr.rename(columns={"product_category_name_english": "category_en"})
    pr["category_en"] = pr["category_en"].str.replace("_", " ").str.title()
    miss_dims = pr["product_weight_g"].isna().sum()
    log.add("products", "Note products missing weight/dimensions", "Completeness",
            len(pr), len(pr), miss_dims, "Left blank; size fields are not used in the analysis")
    t["products"] = pr

    # ---- Customers and sellers: privacy and consistency --------------------
    for name, prefix in [("customers", "customer"), ("sellers", "seller")]:
        df = t[name]
        df = df.drop(columns=[f"{prefix}_zip_code_prefix", f"{prefix}_city"])
        log.add(name, "Drop zip code prefix and city", "Privacy", len(df), len(df), 0,
                "Location analysed at state level only to avoid identifying individuals")
        df[f"{prefix}_state"] = df[f"{prefix}_state"].str.strip().str.upper()
        bad = df[f"{prefix}_state"].str.len() != 2
        log.add(name, "Standardise state codes (2 letters, upper case)", "Consistency",
                len(df), len(df), bad.sum(), "State codes must match the 27 Brazilian state codes")
        t[name] = df

    # Customers linked to kept orders only
    c = t["customers"]
    n = len(c)
    c = c[c["customer_id"].isin(o["customer_id"])].copy()
    log.add("customers", "Keep customers linked to orders in window", "Consistency",
            n, len(c), n - len(c), "Referential integrity with the orders table")
    t["customers"] = c

    # ---- Uniqueness: primary key checks ------------------------------------
    keys = {"orders": ["order_id"], "order_items": ["order_id", "order_item_id"],
            "customers": ["customer_id"], "products": ["product_id"],
            "sellers": ["seller_id"], "reviews": ["order_id"]}
    for name, k in keys.items():
        dups = t[name].duplicated(subset=k).sum()
        log.add(name, f"Check primary key {k} is unique", "Uniqueness",
                len(t[name]), len(t[name]), dups, "Each record must be identified once")

    return t, log.to_frame()


# ---------------------------------------------------------------------------
# SQLite export
# ---------------------------------------------------------------------------

def save_to_sqlite(tables, db_path="data/processed/olist.db"):
    """Write every clean table to a SQLite database (replaces existing tables)."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        for name, df in tables.items():
            out = df.copy()
            for col in out.select_dtypes(include=["datetime64[ns]"]).columns:
                out[col] = out[col].dt.strftime("%Y-%m-%d %H:%M:%S")
            out.to_sql(name, conn, if_exists="replace", index=False)
    return db_path


if __name__ == "__main__":
    tables, log = clean_olist("data/raw")
    print(log.to_string())
    print("Saved to", save_to_sqlite(tables))
