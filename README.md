# Supply Chain SLA & Delivery Bottleneck Analyzer

**Repository:** [https://github.com/Manasvii577/supply-chain-sla-analyzer](https://github.com/Manasvii577/supply-chain-sla-analyzer)

End-to-end logistics and operations analytics project on the **Olist Brazilian E-Commerce dataset** using **SQLite (`SQL` CTEs, multi-table `JOIN`s, `CASE` classification, date-diff math)**, **Python (`Pandas`)**, and **Matplotlib**.

## Business Problem & Objective
Late deliveries directly erode customer satisfaction and repeat retention in marketplace logistics. This project investigates:
1. **Customer Impact:** How strongly do SLA breaches (`order_delivered_customer_date > order_estimated_delivery_date`) depress customer review scores?
2. **Geographic & Category Bottlenecks:** Which seller states and product categories drive the highest late rates and late order volumes?
3. **Stage-Wise Cycle Time & Root Cause:** Are delays caused primarily by slow seller dispatch or carrier line-haul transit, and when do monthly SLA spikes occur?

## Dataset & Methodology
- **Relational Database (`olist.db`):** Normalized SQLite database built from Olist CSV tables (`orders`, `items`, `reviews`, `sellers`, `products`, `cat_trans`).
- **SLA & Review Analysis (`01_sla_bottleneck_analysis.py`):** Evaluated `96,476` delivered orders (`95,830` with review scores) to quantify late delivery share and review score degradation.
- **State & Root-Cause Attribution (`02_seller_bottlenecks.py`, `03_root_cause_and_categories.py`):** Joined order items, sellers, and English category translations to isolate state-level bottlenecks, high-volume delayed categories, and seller vs. carrier delay attribution.
- **Stage-Wise Durations & Monthly Trends (`04_stage_times_and_trends.py`):** Computed `seller_dispatch_days`, `carrier_transit_days`, and `total_fulfillment_days` (`mean`, `median`, `P90`) across `95,082` valid orders and tracked monthly late rates across `2016-10` to `2018-08`.

## Key Findings
- **SLA Breach & Review Score Drop:** Out of `96,476` delivered orders, **`8.11%`** missed their estimated delivery date. Late orders dropped average customer review scores from **`4.29` (on-time) to `2.57` (late)**—a **`-1.72` star** drop.
- **Carrier vs. Seller Root Cause:** **`72.81%`** of delayed orders were attributable to **carrier transit delays**, while **`27.19%`** stemmed from **late seller dispatch**.
- **Stage-Wise Cycle Time Jump:** Across `95,082` valid orders, overall median **seller dispatch** is **`1.85` days** (`P90: 6.02` days) and median **carrier transit** is **`7.11` days** (`P90: 18.95` days). In late orders (`7,792`), median carrier transit jumped **3.4x** from **`6.93` days** (on-time) to **`23.92` days** (`mean: 25.68` days), whereas median seller dispatch rose from `1.78` to `3.02` days.
- **Geographic & Category Bottlenecks:** **Maranhao (`MA`)** recorded the highest state breach rate at **`23.14%`**, while **Sao Paulo (`SP`)** generated the highest absolute late volume (**`6,018` late orders**). Top late-order volume categories included `bed_bath_table`, `health_beauty`, and `sports_leisure`.
- **Monthly Seasonal & Operational Spikes:** While baseline monthly late rates stayed around **`3%–8%`**, sharp SLA spikes occurred in **`2017-11` (`14.31%` — Black Friday surge)** and **`2018-02` (`15.99%`) to `2018-03` (`21.36%` peak, `1,496 / 7,003` late orders)**.

## Project Structure & Visual Outputs
- `01_sla_bottleneck_analysis.py` — Builds `olist.db`, computes overall SLA breach rate and review score impact.
- `02_seller_bottlenecks.py` — Analyzes state-level late delivery rates and late order volumes (`sla_bottlenecks.png`).
- `03_root_cause_and_categories.py` — Splits delays into carrier vs. seller root causes and identifies top delayed product categories (`sla_root_cause_analysis.png`).
- `04_stage_times_and_trends.py` — Computes stage-wise delivery durations (`mean`, `median`, `P90`) and exports `monthly_sla_trend.png`.
- `queries.sql` — Reusable SQL queries covering SLA impact, seller state rankings, root-cause attribution, stage durations, and monthly trends.
- `.gitignore` — Excludes large raw CSV files (`*.csv`) and SQLite database binaries (`*.db`).

## Limitations
- The dataset captures historical Brazilian e-commerce orders (`2016–2018`) and does not include carrier-level identifiers, weather disruptions, or regional strike logs to explain the `2018-03` (`21.36%`) transit spike.
- Orders missing intermediate timestamps or exhibiting negative timestamp intervals (`1,394` out of `96,476` delivered orders) were excluded from stage-wise duration calculations to prevent timestamp logging artifacts from skewing averages.
- Estimated delivery dates reflect Olist's promised SLA window rather than individual third-party carrier service-level contracts.