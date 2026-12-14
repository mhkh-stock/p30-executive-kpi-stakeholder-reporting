# P30 — Executive KPI & Stakeholder Reporting Pack: Full Documentation

I am Muhammad Hashir. I built this project as a sample delivery for a service I offer shop owners and managers: a monthly one-page KPI pack that says how the month
went, against the plan, and what needs attention.

This document explains the whole project in order. It covers the problem, the data, the pipeline, the database, the KPI definitions, the checks, and the limits.
Every number in this document comes from the code or the data in this repo. I checked each number before writing it.

One warning first, because it matters. NoorMart is not a real shop. The retailer, the customers, the products, the targets, and the prior year are synthetic SAMPLE
data. I generated them in this repo with a fixed seed. What is real is the method. The same daily-lines to monthly-KPI to RAG to narrative pipeline runs unchanged on
a client's real sales export. The files carry the `_SAMPLE` label for that reason.

## 1. Overview

This project turns daily sales lines into a monthly executive pack. The owner reads one page. That page answers one question: what should I know this month?

The inputs are three files. One holds the sale lines. One holds the management targets. One holds last year's monthly totals. The outputs are:

- An Excel workbook with 5 sheets. The Cover sheet is the one-page pack for the pack month. The other sheets hold the monthly detail, the targets with variance and
  RAG, the category mix, and a data dictionary. Derived cells are live formulas.
- A one-page PDF report. It carries the KPI table with RAG, two charts, a narrative in plain words, and a what-needs-attention list.
- Four preview charts as PNG files.
- A SQLite database with a star schema, a monthly KPI table, and a category-by-month table.
- A machine-readable JSON summary with every headline number.
- A Power BI pack in documents: a model design, DAX measures, and a step-by-step build guide. No `.pbix` file is shipped, by design.

The sample year is January to December 2026. It holds 2,230 sale lines, 1,321 orders, and 392 customers. Net revenue for the year is PKR 13,486,543. Gross margin is
23.49%. December 2026 is the pack month, because it is the latest month with sales.

The key design choice is that every KPI is defined once. The definition lives in `sql/01_monthly_kpi.sql`. The workbook formulas, the PDF, the JSON summary, and the
DAX measures all re-implement the same definitions. `src/checks.py` proves they agree. It recomputes the KPIs from the raw CSV files on its own and compares the
result with the database, the summary, and the workbook recalculated in LibreOffice. Section 9 explains the checks.

The second design choice is honesty about targets. A target is set before the month, not after it. In the sample, targets sit 3% above the shop's plan. Actuals come
from the sale lines. So the RAG mix is earned, not staged. Six months beat the revenue target. Three missed it by more than 5%. Three landed within 5%.

The tools are plain on purpose:

- Python 3.12. `openpyxl` for the workbook, `reportlab` for the PDF, and `matplotlib` for the charts. All three are pinned in `requirements.txt`.
- SQL on SQLite through Python's built-in `sqlite3` module. No database server.
- No pandas. Loading and KPIs are SQL plus the standard library.

There is no server and no paid service in this project. Everything runs on one machine from the command line.

## 2. Business problem

An owner does not want a dashboard to explore. A dashboard makes the owner do the analysis. The owner wants the answer, on one page, in words they can act on.

The usual monthly report fails in three ways. First, it shows totals with no plan next to them. Revenue of PKR 1,234,359 sounds fine until you learn the target was
PKR 1,256,600. Second, it shows percentages with no cause. A margin of 22.7% means little until you learn that Electronics is 44% of revenue at 20% margin, so the
blended margin follows the mix. Third, it is typed by hand, so the words and the tables slowly drift apart.

The business question behind this project is:

> "What should I know this month, in one page?"

That gave me five requirements for the build:

1. **Seven KPIs, no more.** Net revenue, orders, average order value, gross margin, returns rate, new customers, and repeat rate. Each one has a target or a plain
   reason why it has none.
2. **RAG against target, one rule per KPI.** Green, amber, or red, from a written rule. The same rule runs in SQL, in the workbook formulas, and in the DAX.
3. **The trend, not just the month.** Twelve months of revenue against target, month-on-month growth, and year-on-year growth from real prior-year totals.
4. **A narrative that names the cause.** The sentences are built from the numbers by code. A wrong number shows up in the words as well as the tables.
5. **Proof the numbers agree.** The same headline exists in the CSV files, the database, the workbook formulas, and the PDF. Checks compare all of them.

One more requirement sits under all five. The pack must rebuild every month from the new sales export, with no hand editing. The pack month, the categories, and the
month range all come from the data.

## 3. What it delivers

The deliverables are a live Excel workbook and a one-page PDF, backed by four charts, a database, a JSON summary, and the Power BI documents.

An honest note on where the files live. The workbook, the PDF, the charts, the raw data, and every script are in this GitHub repo. The one file that stays out of the
repo is the database, `data/processed/noormart.db`. The `.gitignore` excludes `*.db`, because the database rebuilds from the scripts in seconds. Section 13 lists
exactly what is in the repo and what is local-only.

**The Excel workbook** (`outputs/executive_kpi_pack_SAMPLE.xlsx`, 5 sheets) carries:

- **Cover.** The one-page pack for December 2026. Seven KPI rows with this month, target, variance, RAG, and versus last year where that applies. Below that, the
  12-month revenue-versus-target trend table, the narrative, and the attention list. Every number on the Cover is a formula pointing at the detail sheets.
- **Monthly KPI.** One row per calendar month, January to December 2026, plus a total row. Sixteen columns: net revenue, orders, average order value, gross profit,
  gross margin %, gross sales, returns, returns rate %, new customers, repeat customers, repeat rate %, prior-year revenue, YoY %, MoM %, and prior-year orders. The
  base values come from the database. The derived columns are live formulas.
- **Targets.** The management plan for each month, with variance % and RAG as live formulas for revenue, orders, margin, returns, and new customers. RAG cells are
  colour-formatted.
- **Category Mix.** Monthly net revenue by category, a total column, and a share % formula per category. The sample has 5 categories. The columns come from the data,
  so a client's new category gets its own column.
- **Data Dictionary.** Every input column, every KPI definition, and the four RAG rules, in plain words inside the file.

**The PDF report** (`outputs/executive_kpi_pack_SAMPLE.pdf`, 1 page, A4) carries, in order: the pack-month headline sentence, the seven-KPI table with RAG colours,
the revenue-versus-target chart next to the category-mix donut, the five narrative bullets, the attention list, and a method and SAMPLE note. Every number in the PDF
comes from `outputs/summary.json`. Nothing is typed into the report script except the shop name and the SAMPLE wording, which section 12 names as a limit.

**The four charts** are `revenue_vs_target.png` (monthly net revenue bars coloured by RAG, with the target as a line), `kpi_trend.png` (revenue bars with the
gross-margin % line against its target), `category_mix.png` (annual revenue share by category, a donut), and `orders_aov.png` (monthly orders with average order
value).

**The JSON summary** (`outputs/summary.json`) holds every headline figure in machine-readable form: the annual totals, the pack-month KPIs, targets, growth, and
variance, the best and worst months, the worst returns month, the annual RAG counts, the category mix, all 12 monthly rows, the narrative, and the attention list.

**The Power BI documents** (`powerbi/`) hold the model design, the DAX measures with a verification table, and a build guide that takes about 45 minutes. The client
builds the file from their own data, so the file they keep is theirs, not a black box.

**Checks.** `src/checks.py` runs 449 automated checks over the raw data, the database, the JSON summary, the workbook formulas recalculated in LibreOffice, the
charts, the PDF, the Power BI documents, and the README. All 449 pass. Section 9 lists what they cover.

The headline numbers for the sample year are:

- Net revenue PKR 13,486,543. Gross sales PKR 13,983,480. Returns PKR 496,937, which is 3.55% of gross.
- 1,321 orders, 2,230 sale lines, 392 customers. Average order value PKR 10,209.34.
- Gross profit PKR 3,167,589.64. Gross margin 23.49%, against a 23.5% target.
- December 2026: PKR 1,234,359. That is 1.77% below target (AMBER), 11.52% below November, and 23.55% above December 2025.
- Best month March 2026 at PKR 1,396,518. Weakest month June 2026 at PKR 929,233. The swing between them is PKR 467,285.

## 4. Data

All data in this repo is SAMPLE data. NoorMart is a fictional neighbourhood retailer in Lahore. I generated the data with `src/generate_data.py`, seed 30. Re-running
the generator produces byte-identical files. The checks prove that.

There are three input files, plus a manifest:

| File | Rows | What it is |
|---|---|---|
| `data/raw/daily_sales.csv` | 2,230 | One row per sale line, Jan–Dec 2026 |
| `data/raw/monthly_targets.csv` | 12 | The management plan, one row per month |
| `data/raw/monthly_prior_year.csv` | 12 | 2025 monthly totals for YoY |
| `data/raw/data_manifest.json` | — | Counts and the plan behind the numbers |

The sale lines run from 2026-01-01 to 2026-12-31. The grain is one row per sale line. An order has 1 to 3 lines: 596 orders have one line, 541 have two, and 184 have
three. The columns are `order_id`, `sale_date`, `customer_id`, `customer_type`, `channel`, `product`, `category`, `qty`, `unit_price_pkr`, `unit_cost_pkr`,
`line_amount_pkr`, and `returned`. That is 12 columns.

There are 25 products in 5 categories: Groceries, Electronics, Home & Kitchen, Clothing, and Beauty & Care. There are two channels: Store with 1,508 lines and Online
with 722 lines. Of the 2,230 lines, 84 are marked returned. A returned line is returned in full. There is no partial return and no return date. Section 12 explains
what that means for the numbers.

The plan behind the numbers is written down, not hidden. Planned monthly revenue follows the shop's year: a Ramadan and Eid bump in March and May, and a
wedding-season peak in November. Targets sit 3% above the plan. The orders target is the revenue target divided by PKR 10,500, the expected net basket. The margin
target is 23.5% every month. The returns target is 4.5% every month. The new-customer target is 32 every month.

Actuals come from the lines. The generator keeps taking orders in a month until net revenue reaches planned revenue times a demand multiplier. The multipliers run
from 0.92 in June to 1.09 in March. That is how the RAG mix is earned. No month's revenue is typed.

Gross margin differs by category in the generator: Groceries 16%, Electronics 20%, Home & Kitchen 28%, Clothing 36%, and Beauty & Care 34%. Unit cost is price times
one minus the category margin, jittered by up to 2%. The realised margins in the data come out close to those rates. Section 11 gives the exact figures.

Customers come from a pool of 700 codes. An order picks an unseen customer about 30% of the time. In the end, 392 customers bought in
2026. A customer's first order is "new". Every later order is "repeat". The repeat rate rises from 0% in January, because a new shop has no repeat base, to 66.98% in
      December.

The prior-year file holds monthly totals only: revenue, orders, and new customers for each month of 2025. The 2025 revenue total is PKR 11,141,474. December 2025
revenue is PKR 999,072 from 95 orders. YoY growth is computed from this file, never typed.

For a real client, the same three files come from their systems. Their daily sales export replaces `daily_sales.csv`, with the same column names. Their targets and
prior-year totals replace the other two files. The loader validates the files before it touches the database. Section 5 describes that validation.

## 5. Architecture / pipeline

The pipeline has six stages: generate, load, define, analyse, present, and verify. Each stage is one script or one SQL file. Each stage reads only what the stage
before it wrote.

```
data/raw/daily_sales.csv (2,230) ──▶ staging ──▶ fact_sales (2,230)
data/raw/monthly_targets.csv (12) ──▶ staging ──▶ monthly_targets (12)
data/raw/monthly_prior_year.csv (12) ──▶ staging ──▶ monthly_prior_year (12)
        (src/load_data.py: validate -> staging -> star schema)
                                  │
                                  ▼
               sql/01_monthly_kpi.sql ──▶ monthly_kpi (12 months)
               sql/04_category_mix.sql ──▶ category_monthly (60 rows)
                                  │
                                  ▼
               src/analyze.py ──▶ outputs/summary.json (+ narrative)
                                  │
                                  ▼
               src/build_charts.py ──▶ 4 preview PNGs
               src/build_workbook.py ──▶ executive_kpi_pack_SAMPLE.xlsx
               src/build_report.py   ──▶ executive_kpi_pack_SAMPLE.pdf
                                  ▲ src/checks.py verifies all of it
```

**Stage 1, generate (sample only).** `src/generate_data.py` writes the three SAMPLE files and the manifest. A client never runs this stage. Their files arrive from
their own systems.

**Stage 2, load.** `src/load_data.py` reads the three CSV files and validates them first. The header must match exactly. Dates must be real calendar dates. Quantity
must be a whole number of at least 1. Prices and costs must be numbers of at least 0. Every line amount must equal quantity times unit price. The returned flag must
be 0 or
1. One order must keep one customer, one date, and one channel. One product must sit in one category. Every calendar month in the sales range must have a target row,
   so a month can never silently drop out of the variance table. If any check fails, the loader stops with a plain message and the previous database is kept.

The loader then builds a temporary database. It loads the CSV files verbatim into staging tables, all text, exactly as exported. It types them into the star schema.
It runs the monthly KPI SQL and the category SQL. Only when all of that succeeds does it replace the live database file. A failed load never leaves a half-built
database behind.

**Stage 3, define.** `sql/01_monthly_kpi.sql` builds the monthly KPI table. `sql/04_category_mix.sql` builds the category-by-month table. `sql/02_growth.sql` and
`sql/03_target_variance.sql` are queries, run when needed. They compute MoM and YoY growth, and actual versus target with RAG.

**Stage 4, analyse.** `src/analyze.py` reads the database and writes `outputs/summary.json`. The pack month is the latest month with sales, or a month given on the
command line. The narrative sentences and the attention list are built from the numbers in this stage.

**Stage 5, present.** `src/build_charts.py` renders the four PNG charts from the database. `src/build_workbook.py` builds the workbook from the database and the
summary. `src/build_report.py` builds the PDF from the summary and two of the charts.

**Stage 6, verify.** `src/checks.py` recomputes everything from the raw CSV files in Python, without the database code, and compares. Section 9 gives the detail.

There is no scheduler in this repo. The pack is monthly. A person runs five commands when the month closes, or points a scheduler at the same commands. Section 10
gives the exact steps. The Power BI guide describes the scheduled-refresh route for a client who wants the pack to refresh itself.

## 6. Database design

The database is one SQLite file, `data/processed/noormart.db`. It holds three staging tables, a small star schema, two plan tables, and two built tables. Ten tables
in total.

**Staging tables** hold the CSV files verbatim, all text, with a 1-based row number from the source file:

- `stg_daily_sales` — 2,230 rows, the sale lines as exported.
- `stg_monthly_targets` — 12 rows, the plan as exported.
- `stg_prior_year` — 12 rows, the 2025 totals as exported.

Staging is the audit trail. What arrived is kept exactly as it arrived. Typing happens after staging, never before.

**The star schema** is the clean model the pack is built from:

- `fact_sales` — one row per sale line, 2,230 rows. Columns: `sale_key`, `order_id`, `sale_date`, `month` (YYYY-MM), `customer_key`, `product_key`, `channel`, `qty`,
  `unit_price_pkr`, `unit_cost_pkr`, `line_amount_pkr`, `gross_profit_pkr`, and `returned`. The gross profit column is price minus cost, times quantity. Whether a
  returned line's profit counts is decided in the KPI query, not stored here.
- `dim_product` — one row per product, 25 rows. Columns: `product_key`, `product_name` (unique), `category`, `base_price_pkr`, and `margin_pct`. The base price is
  the quantity-weighted average selling price from the lines. The margin is the realised margin from the lines: 1 minus total cost over total price. It is derived
  from the data, never typed per category, so a client's new category still gets a margin.
- `dim_customer` — one row per customer, 392 rows. Columns: `customer_key`, `customer_id` (unique, as exported), `first_order_id`, and `first_order_date`. The first
  order is the earliest by date, then order id. New and repeat counts are built from this table, not from the `customer_type` column in the export.

**The plan tables** hold the management plan and last year:

- `monthly_targets` — one row per month, 12 rows, keyed by month. Revenue target, orders target, margin % target, returns % target, and new-customers target.
- `monthly_prior_year` — one row per month, 12 rows, keyed by month. Revenue, orders, and new customers for 2025. It is a separate table because 2025 has monthly
  totals only, with no daily lines, so it cannot sit in the fact table.

**The built tables** are made by the SQL files, not by the schema file:

- `monthly_kpi` — one row per calendar month, 12 rows, built by `sql/01_monthly_kpi.sql`. One row exists for every month from the first to the last month covered by
  the sales or the targets. A month with no sales is shown as missing, with zeros and an `is_missing` flag. It is never silently dropped and never filled with
  invented sales.
- `category_monthly` — one row per month per category, 60 rows in the sample (12 months times 5 categories), built by `sql/04_category_mix.sql`. Every category in
  the data appears for every month, with zeros where it sold nothing.

Relationships are simple. `fact_sales.customer_key` points at `dim_customer`. `fact_sales.product_key` points at `dim_product`. The targets and prior-year tables
join on the month text. There are no other joins. The schema declares the two foreign keys. SQLite does not enforce them unless asked, and the loader does not ask.
The checks prove there are no orphan fact rows instead. Section 12 names this plainly.

The Power BI model mirrors this design. It adds a date table of 365 days for 2026, generated in Power Query. The targets table is left unrelated on purpose. The
vs-target measures join it by month key inside DAX, so a month slicer never double-counts targets through the fact table.

## 7. Transformation & analysis logic

Every KPI has one written definition. This section is that definition in plain words. The SQL files are the same definitions in code.

**Net revenue** is gross sales minus returns. A returned line earns nothing. In SQL, net revenue sums line amounts where `returned = 0`. Gross sales sums every line.
Returns sums line amounts where `returned = 1`. For the sample year: PKR 13,983,480 gross, minus PKR 496,937 returns, equals PKR 13,486,543 net.

**Orders** is the count of distinct order ids in the month. It counts an order even if every line came back. There are 19 such orders in the sample. Section 12
discusses that choice.

**Average order value** is net revenue divided by orders. For the year, PKR 13,486,543 divided by 1,321 orders is PKR 10,209.34. For December, PKR 1,234,359 divided
by 117 orders is PKR 10,550.08.

**Gross profit** counts kept lines only. A returned line's goods came back, so its profit is excluded with its revenue. Gross profit is the sum of price minus cost,
times quantity, over kept lines. For the year that is PKR 3,167,589.64.

**Gross margin %** is gross profit divided by net revenue. For the year, 23.49%. For December, 22.71%.

**Returns rate %** is returns divided by gross sales. For the year, 3.55%. For December, 4.57%. The rate is volatile because one returned television is about PKR
42,000. So the pack always shows the rate next to the line count. In March 2026, the worst returns month at 5.78%, only 10 of 227 lines came back. Two of those lines
were Electronics, and they were PKR 64,705 of the PKR 85,686 returned value. That is a handful of big-ticket returns, not a broad quality problem. The narrative says
exactly that.

**New customers** in a month are customers whose first order falls in that month. **Repeat customers** in a month are distinct customers who ordered that month and
whose first order was in an earlier month. A customer who is new in January and buys again in March counts as new once, in January, and as repeat in March. **Active
customers** is new plus repeat. **Repeat rate %** is repeat divided by active. In December, 35 new and 71 repeat make 106 active, and the repeat rate is 66.98%. In
January it is 0%, because no customer had ordered before.

**Growth** is plain ratios. No smoothing, no annualising. MoM compares a month with the previous month in the KPI table, using the SQL `LAG` window function. YoY
compares a month with the same month one year earlier from the prior-year table. The prior year is derived from the month text, never typed. December revenue MoM is
minus 11.52%. December revenue YoY is plus 23.55%. December orders YoY is plus 23.16%, 117 orders against 95 in December 2025.

**Variance** is actual minus target, divided by target, for revenue, orders, and new customers. For margin and returns, variance is in percentage points, because
those KPIs are already percentages. December revenue variance is minus 1.77%. December margin variance is minus 0.79 points. December returns variance is plus 0.07
points.

**RAG** has one rule per KPI:

| KPI | GREEN | AMBER | RED |
|---|---|---|---|
| Revenue, orders | at or above target | 95% to 99.9% of target | below 95% |
| Gross margin % | at or above target | within 2 points below | more than 2 below |
| Returns rate % | at or below target | up to 1 point above | more than 1 above |
| New customers | at or above target | at or above 80% | below 80% |

Returns is the one KPI where lower is better, so its rule runs the other way. A month with no target row reads NO TARGET, not a colour. The same rules are written
three times: in `sql/03_target_variance.sql`, in the workbook formulas, and in Python inside `src/checks.py`. The checks prove the three agree, month by month, for
all five RAG KPIs.

**Category mix** is net revenue by category, per month and for the year. Share % is category net revenue divided by total net revenue. Margin % is category gross
profit on kept lines, divided by category net revenue. The annual mix is in section 11.

**The narrative** is built by `src/analyze.py` from the numbers. Five sentences: the pack month against target, MoM, and YoY, with the year's RAG counts; the margin
cap and the mix behind it; the returns rate and the worst returns month with its line count; the repeat rate and new customers; and the best and worst months with
the swing between them. If a month is missing, a sixth sentence names it as missing, not filled.

**The attention list** names every month where any of the five RAG KPIs went red, with the revenue variance, margin, and returns rate attached. It ends with the
margin-target note. The sample list has 7 items: 6 months with a red, plus the margin note. March is red on returns. April is red on revenue and orders. May is red
on orders. June is red on revenue, orders, and new customers. July is red on orders. September is red on revenue.

**The DAX measures** re-implement the same logic for Power BI. There are 12 numbered measures: Total Revenue, Gross Sales, Returns Amount, Returns Rate %, Gross
Profit, Gross Margin %, Total Orders, Average Order Value, New Customers, Repeat Rate %, Revenue MoM %, and Revenue YoY %. Eight more measures support the cards:
Target Revenue, Revenue vs Target %, Revenue YTD, Revenue RAG, and target measures for orders, margin, returns, and new customers. Net revenue is a measure, not a
column, so the rule "returned lines earn nothing" lives in one place. The verification table in `powerbi/dax_measures.md` gives the December and year figures every
measure must match.

## 8. Outputs

Every output file, and what it shows:

| File | What it shows |
|---|---|
| `outputs/executive_kpi_pack_SAMPLE.xlsx` | The deliverable workbook: Cover pack, Monthly KPI, Targets, Category Mix, Data Dictionary |
| `outputs/executive_kpi_pack_SAMPLE.pdf` | The one-page pack: KPI table, two charts, narrative, attention list |
| `outputs/summary.json` | Every headline number, the narrative, and the attention list, machine-readable |
| `outputs/revenue_vs_target.png` | Monthly net revenue vs target, RAG-coloured bars |
| `outputs/kpi_trend.png` | Revenue bars with gross-margin % against its target |
| `outputs/category_mix.png` | Annual revenue share by category, donut |
| `outputs/orders_aov.png` | Monthly orders with average order value |
| `data/processed/noormart.db` | The built database. Local only, never committed |

The workbook's Cover is the page the owner reads. For December 2026 it shows net revenue PKR 1,234,359 against a PKR 1,256,600 target, AMBER. Orders 117 against 120,
AMBER. Average order value PKR 10,550, with no target. Gross margin 22.7% against 23.5%, AMBER. Returns rate 4.6% against 4.5%, AMBER. New customers 35 against 32,
GREEN. Repeat rate 67.0%, with no target. December held, just short of target on four KPIs. Only new customers beat the plan. The pack shows that honestly instead of
rounding it up.

The PDF shows the same December table, the same narrative, and the first four attention items, with a line pointing to the workbook Cover for the rest. The workbook
Cover shows all 7 attention items.

The summary JSON is the single source the workbook Cover text, the PDF, and the README quote. If a number changes, it changes there first, from the database, and the
presenters follow.

## 9. Data-quality checks

`src/checks.py` is the verification suite. It has 449 checks. All 449 pass on the delivered files. I also rebuilt the project from a clean copy, with the database,
workbook, PDF, and charts deleted, and the rebuilt project passes the same 449 checks. The rebuilt `summary.json` is byte-identical to the delivered one.

The suite recomputes everything independently. It reads the raw CSV files in Python. It does not reuse the loader or the SQL. Then it compares its own numbers with
the database, the summary, and the workbook. A mistake in any one path shows up as a failure.

The checks fall into groups:

- **Files exist.** All 31 expected files, from the README to the four charts. Missing inputs are clean failures, not tracebacks.
- **Raw CSV files.** Row counts, the exact header, all 12 months present, real calendar dates, no nulls in key fields, every line amount equal to quantity times
  price, cost below price on every line, returned flag 0 or 1, 5 categories, 25 products, 1,321 orders, 392 customers, target values, and prior-year rows.
- **Manifest and determinism.** The manifest totals match the CSV files. Re-running the generator leaves `daily_sales.csv` byte-identical.
- **Database.** Row counts for every table, no orphan fact rows on either foreign key, and staging counts matching the CSV files.
- **Independent recompute.** For each of the 12 months: net revenue, gross sales, returns, gross profit, orders, new customers, repeat customers, margin %, returns
  rate %, and average order value, recomputed from the CSV and compared with `monthly_kpi` row for row. Then the annual totals, and the category mix summing to the
  annual net revenue with shares summing to 100%.
- **RAG rules.** The four RAG rules re-implemented in Python and compared with the SQL output for every month and every KPI. The year must read 6 green, 3 amber, 3
  red on revenue.
- **Growth.** YoY for every month and MoM for February to December, recomputed and compared. December MoM must be minus 11.52% and December YoY plus 23.55%.
- **Targets against the plan.** Every month's revenue target must equal planned revenue times 1.03, from the manifest.
- **Workbook structure.** Five sheets in order. Sampled cells on Monthly KPI, Targets, Category Mix, and Cover must be live formulas. No post-2007 Excel functions,
  so LibreOffice can recalculate everything.
- **LibreOffice recalc.** The workbook is recalculated headlessly. Every month's revenue, the annual total, December's AOV, margin, returns, repeat rate, YoY, MoM,
  every month's revenue RAG, the Cover figures, the Cover trend, and every Category Mix monthly total must match the database. Zero error values are allowed.
- **PDF.** The file exists, is over 20 KB, and is exactly 1 page.
- **Summary JSON.** Annual and December figures match the database. Best month is March. Worst month is June. The narrative names the December figure. The attention
  list has 7 items.
- **Charts.** All four PNG files exist and are over 10 KB.
- **Power BI documents.** The model doc covers all six tables. All 12 numbered DAX measures are present. The verification table holds the December and annual
  revenue. The YoY measure derives the prior year instead of typing it. The target measures carry the month with TREATAS.
- **Regression guards.** The loader, analyser, workbook, and charts must not contain typed sample values: no typed category list, no typed pack month, no typed
  margin target. The outputs must follow the data.
- **README and package note.** The headline numbers and the service tiers quoted there must be present and current.

Two limits of the suite, stated plainly. The PDF checks prove the file exists and is one page. They do not read the PDF text. The DAX is checked by reading the
documents, not by running Power BI. No `.pbix` is shipped, so there is nothing to run. The verification table is the contract a client checks after building.

The suite needs LibreOffice (`soffice`) and `pdfinfo` on the PATH. Without them, the recalc and PDF sections fail cleanly and say why. The checks pin the sample
numbers, so they are a regression suite for this sample, not a test to run on client data.

## 10. How to run

From a fresh clone, five steps:

1. Install the pinned tools: `pip install -r requirements.txt`. That is `openpyxl==3.1.2`, `reportlab==5.0.1`, and `matplotlib==3.8.4`, on Python 3.12. The full
   check suite also needs LibreOffice and `pdfinfo` installed.
2. Build the database: `python3 src/load_data.py`. This validates the three CSV files in `data/raw/` and builds `data/processed/noormart.db`.
3. Analyse: `python3 src/analyze.py`. This writes `outputs/summary.json` for the latest month with sales. To build an earlier month's pack, pass it: `python3
   src/analyze.py 2026-11`.
4. Present: `python3 src/build_charts.py`, then `python3 src/build_workbook.py`, then `python3 src/build_report.py`. Charts first, because the PDF embeds two of
   them.
5. Verify: `python3 src/checks.py`. Expect `449/449 checks passed` and exit code 0.

To rebuild the SAMPLE data itself, run `python3 src/generate_data.py` before step 2. It regenerates the three raw files byte-identically. Do not run it on client
data. It would overwrite their files with the sample.

To reuse the pack for a real client, replace the three files in `data/raw/` with theirs, keeping the column names. One target row is needed for every month in the
sales range. Then run steps 2 to 4. The pack month, categories, and month range come from the data. Do not run `generate_data.py` or `checks.py` on client data. One
is the sample generator. The other pins the sample numbers.

## 11. Results

The sample year, January to December 2026, in full. Every figure below is recomputed from the sale lines.

**The year.** Gross sales PKR 13,983,480. Returns PKR 496,937 on 84 lines, a 3.55% returns rate. Net revenue PKR 13,486,543. Gross profit PKR 3,167,589.64, a 23.49%
margin against the 23.5% target. Orders 1,321. Average order value PKR 10,209.34. Customers 392, all of them new at some point in the year. The annual revenue target
was PKR 13,493,000. The year landed PKR 6,457 below it, a variance of minus 0.05%. The plan was honest, and the year almost exactly met it.

**December 2026, the pack month:**

| KPI | This month | Target | Variance | RAG |
|---|---|---|---|---|
| Net revenue | PKR 1,234,359 | PKR 1,256,600 | −1.77% | AMBER |
| Orders | 117 | 120 | −2.50% | AMBER |
| Avg order value | PKR 10,550.08 | — | — | — |
| Gross margin | 22.71% | 23.5% | −0.79 pts | AMBER |
| Returns rate | 4.57% | 4.5% | +0.07 pts | AMBER |
| New customers | 35 | 32 | +9.38% | GREEN |
| Repeat rate | 66.98% | — | — | — |

December gross sales were PKR 1,293,465. Returns were PKR 59,106. Gross profit was PKR 280,326.10. Revenue fell 11.52% on November and rose 23.55% on December 2025.
Orders fell 20.95% on November and rose 23.16% on December
2025. Four KPIs sat amber, just short. Only new customers beat the plan.

**Monthly revenue against target:**

| Month | Net revenue (PKR) | Target (PKR) | Variance | RAG |
|---|---|---|---|---|
| January | 950,059 | 978,500 | −2.91% | AMBER |
| February | 968,173 | 906,400 | +6.82% | GREEN |
| March | 1,396,518 | 1,287,500 | +8.47% | GREEN |
| April | 987,906 | 1,081,500 | −8.65% | RED |
| May | 1,352,203 | 1,339,000 | +0.99% | GREEN |
| June | 929,233 | 1,009,400 | −7.94% | RED |
| July | 1,077,984 | 1,050,600 | +2.61% | GREEN |
| August | 1,053,108 | 1,091,800 | −3.54% | AMBER |
| September | 943,625 | 1,019,700 | −7.46% | RED |
| October | 1,198,346 | 1,153,600 | +3.88% | GREEN |
| November | 1,395,029 | 1,318,400 | +5.81% | GREEN |
| December | 1,234,359 | 1,256,600 | −1.77% | AMBER |
| **2026 total** | **13,486,543** | **13,493,000** | **−0.05%** | — |

Six green months, three amber, three red. The red months are April, June, and September. June is the weakest month of the year and the only month where new customers
also went red, 21 against a target of 32. May and July went red on orders while revenue beat target. May's average order value was PKR 12,520.40, the highest of the
year. Fewer, bigger baskets. Footfall and basket size tell different stories, so the pack watches both.

**Category mix for the year:**

| Category | Lines | Net revenue (PKR) | Share | Margin |
|---|---|---|---|---|
| Electronics | 416 | 5,927,832 | 43.95% | 20.03% |
| Home & Kitchen | 413 | 3,380,860 | 25.07% | 28.04% |
| Groceries | 784 | 2,310,137 | 17.13% | 15.94% |
| Clothing | 341 | 1,417,953 | 10.51% | 36.03% |
| Beauty & Care | 276 | 449,761 | 3.33% | 34.07% |

Electronics carries the shop. It is 43.95% of revenue at 20.03% margin. That is why the blended margin caps near 23.5%, and why the old 26% margin plan was replaced
honestly instead of quietly missed every month. Raising margin means shifting mix toward Clothing at 36.03% and Beauty & Care at 34.07%, or renegotiating Electronics
cost. It does not mean asking the shop to sell harder.

**Customers.** The repeat rate climbed from 0% in January to 49.09% in February, 55.70% in March, and 66.98% in December. The highest repeat rate was October at
73.68%. New customers still joined every month, from 21 in June to 48 in November. December added 35.

**Returns.** The monthly returns rate ran from 1.48% in June to 5.78% in March. March is the only month red on returns. As section 7 showed, that spike is 10 lines,
two of them big Electronics returns. The year rate, 3.55%, sits inside the 4.5% target.

## 12. Limitations & honest notes

What this project does not do, stated plainly:

- **The data is SAMPLE.** NoorMart, its customers, its targets, and its 2025 history are generated. The method is real. The business is not. No figure here describes
  a real shop.
- **One year only.** The pack shows 12 months and one prior year of monthly totals. There is no multi-year trend, no forecast, and no seasonality model. YoY rests on
  monthly totals, not daily lines, so last year's margin and returns cannot be compared.
- **Returns have no date and no partial quantity.** A line is kept or returned in full, and the return hits the month of the sale. A real shop takes returns weeks
  later, sometimes part of a line. On real data, the returns rate for a month would move as late returns arrive. This pack would need a return date column to handle
  that correctly.
- **Orders count fully returned orders.** Nineteen orders had every line returned. They still count in orders, so they pull average order value down. That is a
  definition choice, and it is applied the same way everywhere. A client who defines orders as kept orders would need that one definition changed in the SQL, the
  workbook, and the DAX together.
- **New means new in the data, not new to the shop.** A customer whose first order in the export is in January counts as new in January, even if they bought for
  years before the export starts. January's 0% repeat rate is exactly this effect. On a real export with history before the pack year, the loader would need that
  history, or the first months would overstate new customers.
- **The shop name and SAMPLE wording are typed in the presenters.** The workbook Cover, the PDF title and footer, and two chart titles say NoorMart and seed 30. The
  numbers all come from the data. The name does not. For a client, those strings need editing in `build_workbook.py`, `build_report.py`, and `build_charts.py`.
- **The PDF attention list is truncated.** It shows the first four items and points to the workbook for the rest. The workbook Cover shows all of them. The PDF
  checks prove one page, not the text.
- **Power BI is documents, not a file.** No `.pbix` is shipped. The DAX is verified by reading and by the verification table, not by running Power BI. The Repeat
  Rate measure works in a single-month context, as on the pack's cards. It does not give a meaningful year figure. The build guide's date table is written for 2026,
  365 days. A client year needs its own range.
- **The workbook base values are values, not formulas.** Monthly revenue, orders, profit, gross, returns, and customer counts are written from the database. Derived
  columns, variance, RAG, totals, shares, and the whole Cover are live formulas. Editing a base value moves the derived cells. It does not move the database. The
  next rebuild overwrites the edit.
- **Foreign keys are declared, not enforced.** SQLite enforcement is off unless switched on, and the loader does not switch it on. The checks prove there are no
  orphan rows after each build. The built tables, `monthly_kpi` and `category_monthly`, are created as table-as-select, so they carry no primary keys.
- **The loader trusts some columns.** It validates structure, dates, numbers, and consistency. It does not validate that `customer_type` matches the first-order
  rule, because the KPIs do not use that column. It accepts any non-blank channel. Duplicate identical lines are loaded as they arrive. A product sold under two
  spellings becomes two products.
- **The checks pin the sample.** Counts like 2,230 lines and 449 checks are the sample's regression suite. They fail on client data by design. One check name says
  "13 expected columns" while the list it compares has 12. The comparison itself is correct. The name is wrong.
- **The generator overwrites.** `generate_data.py` rewrites the three raw files in place. Run on a client's folder, it would replace their export with the sample.
  The README warns about this. There is no guard in the code.
- **RAG thresholds are a choice.** Amber within 5%, 2 points on margin, 1 point on returns, 80% on new customers. Those bands fit this sample and read well for a
  small retailer. A client with tighter plans needs the bands changed in the SQL, the workbook formulas, the DAX, and the checks together.
- **No costs beyond product cost.** Gross profit is price minus product cost. Rent, wages, delivery, payment fees, and tax are not in the data and not in the pack.
  This is a sales pack, not the books. Accounting stays with the client's accountant.

## 13. File structure

Every file in the project, one line each. The database is the only local-only file. Everything else is in the GitHub repo.

```
p30-executive-kpi-stakeholder-reporting/
├── README.md                  Project overview and headline numbers
├── DOCUMENTATION.md           This document
├── PACKAGE-NOTE.md            Service tiers and what the client gets
├── LICENSE                    Copyright notice, all rights reserved
├── requirements.txt           Pinned Python tools
├── .gitignore                 Keeps the database and scratch files out
├── data/
│   ├── README.md              Data dictionary and the plan
│   ├── schema.sql             Staging and star-schema tables
│   ├── raw/
│   │   ├── daily_sales.csv        2,230 SAMPLE sale lines
│   │   ├── monthly_targets.csv    12 target rows
│   │   ├── monthly_prior_year.csv 12 prior-year rows
│   │   └── data_manifest.json     Counts and plan, for the checks
│   └── processed/
│       └── noormart.db        Built database, local only
├── sql/
│   ├── 01_monthly_kpi.sql     The KPI table, every KPI defined
│   ├── 02_growth.sql          MoM and YoY growth queries
│   ├── 03_target_variance.sql Actual vs target, variance, RAG
│   └── 04_category_mix.sql    Category mix by month and year
├── powerbi/
│   ├── model.md               Star-schema model design
│   ├── build_guide.md         Step-by-step Power BI build
│   └── dax_measures.md        DAX measures and verification table
├── src/
│   ├── generate_data.py       Generates the SAMPLE files, seed 30
│   ├── load_data.py           Validates and loads into SQLite
│   ├── analyze.py             Headlines and narrative to JSON
│   ├── build_charts.py        Renders the four preview charts
│   ├── build_workbook.py      Builds the 5-sheet workbook
│   ├── build_report.py        Builds the one-page PDF
│   └── checks.py              449-check verification suite
└── outputs/
    ├── executive_kpi_pack_SAMPLE.xlsx  The workbook deliverable
    ├── executive_kpi_pack_SAMPLE.pdf   The one-page pack
    ├── summary.json                    Headlines and narrative
    ├── revenue_vs_target.png           Revenue vs target chart
    ├── kpi_trend.png                   Revenue and margin chart
    ├── category_mix.png                Category share donut
    └── orders_aov.png                  Orders and AOV chart
```

I built this pack so an owner can read one page and know the month. The numbers are defined once, computed from the lines, and checked four ways. Where the pack
cannot know, it says so. That honesty is part of the deliverable.
