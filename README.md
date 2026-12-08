# -plp-capstone-trackA-charlyne-wanjiru
# project brief
# Olist E-Commerce Growth & Customer Value Analysis

**PLP Data Analytics Capstone, Track A: Retail and E-commerce Performance**

---

## 1. Business Problem

**Stakeholder:** Head of Marketplace Growth, Olist (Brazilian e-commerce marketplace connecting small sellers to major online stores).

**Problem:** Olist grew strongly between 2017 and 2018, but the growth team does not know which products, regions and customers are actually driving that growth. Promotion spend is spread broadly, and with only about 3% of customers buying more than once, Olist depends heavily on acquiring new buyers rather than retaining existing ones.

**Decision this analysis informs:** Where to focus next quarter's promotion budget: which product categories, which states, and which customer segment to target.

**Analysis window:** January 2017 to August 2018 (20 complete months). Months before and after are excluded because order volumes are too sparse to be reliable. Revenue and customer analysis use delivered orders only.

### Analytical Questions

1. **Growth drivers:** Which product categories and customer states contributed most to revenue growth between Jan–Aug 2017 and Jan–Aug 2018?
2. **Customer value:** Using RFM segmentation, which customer segments are the most valuable, and which high-value customers are at risk of lapsing?
3. **Delivery experience:** Do orders delivered after the estimated date receive significantly lower review scores than on-time orders?
4. **Seasonality:** How do monthly orders and revenue trend over time, and how large is the November (Black Friday) peak compared to a typical month?
5. **Promotion targeting:** Combining the answers above, which category–state–segment combination offers the best return for the next promotion?

### Success Criteria

- Every question is answered with a specific, quantified finding (a share of growth, a segment size and value, a test statistic with p-value).
- The recommendation names a concrete target (category, state(s), segment) with an estimated revenue impact and the assumption behind it.
- The statistical test for Q3 suits ordinal review scores and is correctly interpreted, including effect size.
- All numbers and charts can be reproduced by cloning the repository, installing `requirements.txt` and running the notebooks in order.
- The stakeholder can filter the Excel summary and dashboard by category, state and segment without technical help.

---

## 2. Key Findings

_To be completed after analysis._

1. **Growth:** _[finding]_
2. **Customer value:** _[finding]_
3. **Delivery and reviews:** _[finding]_
4. **Seasonality:** _[finding]_
5. **Recommendation:** _[finding]_

---

## 3. Tools

- **Python 3** — pandas, NumPy, Matplotlib, Seaborn, SciPy, openpyxl
- **SQLite** — via Python's built-in `sqlite3` and `pd.read_sql`
- **Jupyter Notebook**
- **Looker Studio** — interactive dashboard
- **Git / GitHub** — version control

---

## 4. Repository Structure

```
├── README.md                  # Project overview (this file)
├── requirements.txt           # Python libraries used
├── data/
│   ├── README.md              # Source, licence, table grain, ethics & privacy statement
│   ├── raw/                   # Original Olist CSV/ZIP files
│   └── processed/             # Cleaned tables and olist.db (SQLite)
├── src/
│   └── cleaning.py            # Reusable cleaning function + cleaning log
├── notebooks/
│   ├── 01_cleaning.ipynb      # Six-dimension quality audit, cleaning, SQLite load
│   ├── 02_eda.ipynb           # Univariate, bivariate and segmentation EDA
│   └── 03_analysis.ipynb      # SQL results, KPI scorecard, statistical test
├── sql/
│   └── queries.sql            # Commented analytical SQL queries
└── reports/
    ├── executive_summary.pdf  # One-to-two-page summary
    ├── dashboard.png          # Dashboard screenshot
    ├── slides.pdf             # Presentation (max 10 slides)
    └── stakeholder_summary.xlsx  # Filterable summary table
```

---

## 5. How to Run

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>

# 2. Install dependencies
pip install -r requirements.txt

# 3. Check the raw data is in data/raw/
#    (see data/README.md for download instructions if missing)

# 4. Run the notebooks in order
jupyter notebook
#    01_cleaning.ipynb  ->  02_eda.ipynb  ->  03_analysis.ipynb
```

---

## 6. Dashboard

**Live Looker Studio dashboard:** _[add link here]_

![Dashboard preview](reports/dashboard.png)

---

## 7. Data Source

Brazilian E-Commerce Public Dataset by Olist, available on Kaggle. Licence: CC BY-NC-SA 4.0. Full citation, access date and the ethics and privacy statement are in [`data/README.md`](data/README.md).

---

## 8. Author

**Charlyne**
PLP Data Analytics Programme — Capstone Project
GitHub: _[your GitHub profile link]_
LinkedIn / Email: _[optional]_
