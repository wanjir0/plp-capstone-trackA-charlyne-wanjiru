# Data Documentation

## 1. Source

| Item | Detail |
|---|---|
| **Dataset** | Brazilian E-Commerce Public Dataset by Olist |
| **Publisher** | Olist, via Kaggle |
| **URL** | https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce |
| **Licence** | CC BY-NC-SA 4.0 (Attribution-NonCommercial-ShareAlike) |
| **Date accessed** | 8 December 2026 |
| **Coverage** | ~99,400 orders placed between September 2016 and October 2018 |

The data is real commercial data from Olist, anonymised by the publisher. Company and partner names in review text were replaced by the publisher with the names of Game of Thrones houses.

**Licence use:** This project is non-commercial academic work. Olist is credited as the source, and any shared derivative data is released under the same CC BY-NC-SA 4.0 licence.

---

## 2. Files and How to Get Them

The raw files are stored in `data/raw/`. Every file is under 50 MB, so they are committed to the repository.

| File | Uncompressed size |
|---|---|
| `olist_orders_dataset.csv` | 17.7 MB |
| `olist_order_items_dataset.csv` | 15.4 MB |
| `olist_order_reviews_dataset.csv` | 14.5 MB |
| `olist_customers_dataset.csv` | 9.0 MB |
| `olist_order_payments_dataset.csv` | 5.8 MB |
| `olist_products_dataset.csv` | 2.4 MB |
| `olist_sellers_dataset.csv` | 0.2 MB |
| `product_category_name_translation.csv` | < 0.1 MB |

**Not used:** `olist_geolocation_dataset.csv` (about 60 MB). Customer state from the customers table is enough for regional analysis, and leaving out exact coordinates reduces privacy risk.

**If the files are missing:** download the dataset from the Kaggle URL above (free account needed), unzip it, and place the eight files listed above in `data/raw/`. With the Kaggle API:

```bash
kaggle datasets download -d olistbr/brazilian-ecommerce -p data/raw --unzip
```

---

## 3. Tables, Grain and Fields Used

| Table | Rows | Grain (one row = …) | Key fields used |
|---|---|---|---|
| **orders** | 99,441 | one order | `order_id`, `customer_id`, `order_status`, `order_purchase_timestamp`, `order_delivered_customer_date`, `order_estimated_delivery_date` |
| **order_items** | 112,650 | one item line within an order | `order_id`, `order_item_id`, `product_id`, `seller_id`, `price`, `freight_value` |
| **customers** | 99,441 | one customer per order (`customer_id`) | `customer_id`, `customer_unique_id`, `customer_state` |
| **order_payments** | 103,886 | one payment method used on an order | `order_id`, `payment_type`, `payment_installments`, `payment_value` |
| **order_reviews** | 99,224 | one review (some orders have several) | `order_id`, `review_score`, `review_creation_date` |
| **products** | 32,951 | one product | `product_id`, `product_category_name` |
| **sellers** | 3,095 | one seller | `seller_id`, `seller_state` |
| **category_translation** | 71 | one category | `product_category_name`, `product_category_name_english` |

**Important note on customer IDs:** `customer_id` is created fresh for every order, so it cannot track repeat buyers. `customer_unique_id` identifies the actual person and is used for all customer-level and RFM analysis. Only about 3% of customers placed more than one delivered order.

### Relationships

```
customers ──< orders ──< order_items >── products ── category_translation
                 │              └──────> sellers
                 ├──< order_payments
                 └──< order_reviews
```

### Derived fields (created during cleaning)

- `revenue` = `price` + `freight_value` (per item line)
- `delivery_days` = delivered date − purchase date
- `is_late` = delivered date later than estimated delivery date
- `order_month` = purchase timestamp truncated to month
- `category_en` = English product category

---

## 4. Ethics and Privacy Statement

This statement applies the principles of Section 3.23: identify personal and sensitive fields, minimise what is kept, and make sure published outputs cannot identify individuals.

### 4.1 Personal or sensitive fields in the raw data

| Field | Table | Why it is sensitive |
|---|---|---|
| `customer_id`, `customer_unique_id` | customers, orders | Pseudonymous identifiers that link all purchases to one person |
| `customer_zip_code_prefix` | customers | Five-digit prefix narrows a person to a small area |
| `customer_city` | customers | Combined with purchases, can single out people in small towns |
| `review_comment_title`, `review_comment_message` | order_reviews | Free text written by customers; may contain names, addresses or other personal details |
| `seller_zip_code_prefix`, `seller_city` | sellers | Many sellers are small businesses or individuals |
| Exact timestamps | orders, reviews | Combined with location and product, could help re-identify a purchase |

No names, emails, phone numbers, street addresses or payment card details are present. Olist removed these before publication.

### 4.2 What was removed or pseudonymised

- **Removed:** review comment title and message text. Review analysis uses the numeric score only.
- **Removed:** customer and seller zip code prefixes and city names. All geographic analysis is at **state level** (27 states).
- **Not used:** the geolocation file with latitude and longitude.
- **Kept internally only:** `customer_unique_id` is needed to build RFM segments. It stays in the local SQLite database and processing notebooks and never appears in published outputs (dashboard, Excel summary, slides or reports).

### 4.3 Why published outputs cannot identify individuals

- **Aggregation:** every published figure is an aggregate by month, state, category or RFM segment, never a single customer or order.
- **Minimum group size:** any group with fewer than 10 customers is suppressed or merged into "Other" before publishing.
- **No identifiers:** no customer or seller IDs, zip codes, cities or free text appear in any shared output.
- **Coarse time:** published trends use monthly totals, not exact timestamps.

### 4.4 Remaining limitations

- The data is anonymised by Olist, but the original privacy process is not fully documented, so some re-identification risk may remain in the raw files. Those files are shared exactly as published on Kaggle under its licence.
- Customers who did not leave a review, or whose order was not delivered, are under-represented in parts of the analysis. Findings about reviews describe reviewers, not all customers.
- The data covers 2016–2018 and may not reflect Olist's current customers or market.
