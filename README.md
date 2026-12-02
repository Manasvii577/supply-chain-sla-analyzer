# Supply Chain & Delivery SLA Bottleneck Analyzer

**Repository:** [https://github.com/Manasvii577/supply-chain-sla-analyzer]

End-to-end logistics and SLA breach analysis built on the Olist Brazilian E-Commerce dataset using **Python**, **SQLite**, **SQL (CTEs, JOINs, Window Functions)**, and **Matplotlib**.

## Key Findings
- **SLA Breach & Rating Drop:** Out of delivered orders with delivery timestamps, **8.11%** (`7,826` orders) breached estimated delivery dates by an average of **9.6 days**, dragging average review scores down from **4.29** (on-time) to **2.57** (late).
- **Root Cause Breakdown:** Among late orders (`7,825` orders with carrier timestamps), **72.81%** (`5,697` orders) were tied to **Carrier / Transit Delay** and **27.19%** (`2,128` orders) to **Seller Dispatch Delay**.
- **State & Category Bottlenecks:** Among seller states (`>= 200` delivered orders), **MA** had the highest breach rate (**23.14%**) and **SP** had the highest volume (**6,018** late orders); among categories (`>= 500` orders), **electronics** (`9.81%`), **baby** (`9.18%`), and **office_furniture** (`9.17%`) led late rates.

## Project Structure
- `01_sla_bottleneck_analysis.py` — Loads Olist tables into SQLite (`olist.db`) and computes overall SLA breach rates and review score impact.
- `02_seller_bottlenecks.py` — Evaluates seller state SLA bottlenecks and exports `sla_bottlenecks.png`.
- `03_root_cause_and_categories.py` — Splits late deliveries into carrier vs. seller dispatch delays, analyzes product categories, and exports `sla_root_cause_analysis.png`.
- `queries.sql` — Standalone SQL queries for SLA and seller bottleneck analysis.
- `sla_bottlenecks.png` & `sla_root_cause_analysis.png` — Visual charts summarizing SLA breaches and root causes.