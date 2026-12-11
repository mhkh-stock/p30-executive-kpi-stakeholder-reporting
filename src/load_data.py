"""P30 — load the SAMPLE files into SQLite and build the KPI tables.

  data/raw/*.csv  ->  staging (verbatim, all text)
                  ->  dim_product / dim_customer / fact_sales
                  ->  monthly_targets / monthly_prior_year
                  ->  sql/01_monthly_kpi.sql  -> monthly_kpi
                  ->  sql/04_category_mix.sql -> category_monthly

The .db rebuilds from the scripts and is never committed.
Usage:  python3 src/load_data.py
"""
import csv
import math
import os
import re
import sqlite3
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "noormart.db"


def run_sql_file(conn, path):
    with open(path) as f:
        conn.executescript(f.read())


def load_staging(conn, table, csv_path):
    with open(csv_path, newline="") as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0])
    placeholders = ", ".join("?" * (len(cols) + 1))
    conn.executemany(
        f"INSERT INTO {table} (row_no, {', '.join(cols)}) "
        f"VALUES ({placeholders})",
        [(i + 1, *[r[c] for c in cols]) for i, r in enumerate(rows)],
    )
    return len(rows)

SALES_COLS = ["order_id", "sale_date", "customer_id", "customer_type",
              "channel", "product", "category", "qty", "unit_price_pkr",
              "unit_cost_pkr", "line_amount_pkr", "returned"]
TARGET_COLS = ["month", "revenue_target_pkr", "orders_target",
               "gross_margin_pct_target", "returns_rate_pct_target",
               "new_customers_target"]
PRIOR_COLS = ["month", "revenue_pkr", "orders", "new_customers"]
MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def fail(msg):
    print(f"FAIL  {msg}")
    return 1


def read_rows(path, cols):
    if not path.exists():
        raise ValueError(f"missing input file: {path.relative_to(ROOT)}")
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != cols:
            raise ValueError(
                f"{path.name}: header must be {','.join(cols)} "
                f"(got {','.join(reader.fieldnames or [])})")
        rows = [{c: (r.get(c) or "").strip() for c in cols} for r in reader]
    if not rows:
        raise ValueError(f"{path.name}: no data rows")
    return rows


def num(value, field, row_no, minimum=None, integer=False):
    try:
        out = int(value) if integer else float(value)
    except (TypeError, ValueError):
        raise ValueError(f"row {row_no}: {field} is not a number: {value!r}")
    if not math.isfinite(out) or (minimum is not None and out < minimum):
        raise ValueError(f"row {row_no}: {field} must be >= {minimum}: {value!r}")
    return out


def validate(sales, targets, prior):
    orders, products = {}, {}
    for i, r in enumerate(sales, start=2):
        for c in SALES_COLS:
            if c != "customer_type" and not r[c]:
                raise ValueError(f"daily_sales.csv row {i}: {c} is blank")
        try:
            date.fromisoformat(r["sale_date"])
        except ValueError:
            raise ValueError(f"daily_sales.csv row {i}: bad sale_date {r['sale_date']!r}")
        qty = num(r["qty"], "qty", i, 1, integer=True)
        price = num(r["unit_price_pkr"], "unit_price_pkr", i, 0)
        num(r["unit_cost_pkr"], "unit_cost_pkr", i, 0)
        amount = num(r["line_amount_pkr"], "line_amount_pkr", i, 0)
        if abs(amount - qty * price) > 0.01:
            raise ValueError(f"daily_sales.csv row {i}: line_amount_pkr != qty x unit_price_pkr")
        if r["returned"] not in ("0", "1"):
            raise ValueError(f"daily_sales.csv row {i}: returned must be 0 or 1")
        if r["customer_type"] and r["customer_type"] not in ("new", "repeat"):
            raise ValueError(f"daily_sales.csv row {i}: customer_type must be new or repeat")
        key = (r["customer_id"], r["sale_date"], r["channel"])
        if orders.setdefault(r["order_id"], key) != key:
            raise ValueError(f"daily_sales.csv row {i}: order {r['order_id']} has inconsistent customer/date/channel")
        if products.setdefault(r["product"], r["category"]) != r["category"]:
            raise ValueError(f"daily_sales.csv row {i}: product {r['product']!r} appears in two categories")
    months = sorted({r["sale_date"][:7] for r in sales})
    # every calendar month in the sales range needs a target row, so a
    # month can never silently drop out of the variance table
    y, m = int(months[0][:4]), int(months[0][5:])
    calendar = []
    while f"{y:04d}-{m:02d}" <= months[-1]:
        calendar.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    for name, rows, fields in (
            ("monthly_targets.csv", targets,
             (("revenue_target_pkr", 0.01, False), ("orders_target", 1, True),
              ("gross_margin_pct_target", 0, False),
              ("returns_rate_pct_target", 0, False),
              ("new_customers_target", 0, True))),
            ("monthly_prior_year.csv", prior,
             (("revenue_pkr", 0, False), ("orders", 0, True),
              ("new_customers", 0, True)))):
        seen = set()
        for i, r in enumerate(rows, start=2):
            if not MONTH_RE.match(r["month"]):
                raise ValueError(f"{name} row {i}: month must be YYYY-MM")
            if r["month"] in seen:
                raise ValueError(f"{name} row {i}: duplicate month {r['month']}")
            seen.add(r["month"])
            for field, minimum, integer in fields:
                num(r[field], field, i, minimum, integer)
    missing = [m for m in calendar
               if m not in {r["month"] for r in targets}]
    if missing:
        raise ValueError("monthly_targets.csv: no target row for "
                         + ", ".join(missing))


def main():
    raw = ROOT / "data" / "raw"
    try:
        sales = read_rows(raw / "daily_sales.csv", SALES_COLS)
        targets = read_rows(raw / "monthly_targets.csv", TARGET_COLS)
        prior = read_rows(raw / "monthly_prior_year.csv", PRIOR_COLS)
        validate(sales, targets, prior)
        for sql in ("data/schema.sql", "sql/01_monthly_kpi.sql",
                    "sql/04_category_mix.sql"):
            if not (ROOT / sql).exists():
                raise ValueError(f"missing SQL file: {sql}")
    except (OSError, ValueError) as e:
        return fail(str(e))
    DB.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = DB.with_suffix(".db.tmp")
    if tmp_db.exists():
        tmp_db.unlink()
    conn = sqlite3.connect(tmp_db)
    try:
        run_sql_file(conn, ROOT / "data" / "schema.sql")
        n = {}
        n["daily_sales"] = load_staging(
            conn, "stg_daily_sales", ROOT / "data" / "raw" / "daily_sales.csv")
        n["targets"] = load_staging(
            conn, "stg_monthly_targets", ROOT / "data" / "raw" / "monthly_targets.csv")
        n["prior_year"] = load_staging(
            conn, "stg_prior_year", ROOT / "data" / "raw" / "monthly_prior_year.csv")

        # ---- dimensions + fact, typed from staging ----
        conn.execute("""
            INSERT INTO dim_product (product_name, category, base_price_pkr, margin_pct)
            SELECT product, category,
                   SUM(CAST(unit_price_pkr AS REAL) * CAST(qty AS INTEGER))
                       / SUM(CAST(qty AS INTEGER)),
                   1.0 - SUM(CAST(unit_cost_pkr AS REAL) * CAST(qty AS INTEGER))
                       / NULLIF(SUM(CAST(unit_price_pkr AS REAL)
                                    * CAST(qty AS INTEGER)), 0)
            FROM stg_daily_sales GROUP BY product, category""")
        conn.execute("""
            INSERT INTO dim_customer (customer_id, first_order_id, first_order_date)
            SELECT customer_id, order_id, sale_date FROM (
                SELECT customer_id, order_id, sale_date,
                       ROW_NUMBER() OVER (PARTITION BY customer_id
                                          ORDER BY sale_date, order_id) AS rn
                FROM stg_daily_sales)
            WHERE rn = 1""")
        conn.execute("""
            INSERT INTO fact_sales
                (order_id, sale_date, month, customer_key, product_key,
                 channel, qty, unit_price_pkr, unit_cost_pkr,
                 line_amount_pkr, gross_profit_pkr, returned)
            SELECT s.order_id, s.sale_date, substr(s.sale_date, 1, 7),
                   c.customer_key, p.product_key, s.channel,
                   CAST(s.qty AS INTEGER),
                   CAST(s.unit_price_pkr AS REAL),
                   CAST(s.unit_cost_pkr AS REAL),
                   CAST(s.line_amount_pkr AS REAL),
                   (CAST(s.unit_price_pkr AS REAL)
                    - CAST(s.unit_cost_pkr AS REAL)) * CAST(s.qty AS INTEGER),
                   CAST(s.returned AS INTEGER)
            FROM stg_daily_sales s
            JOIN dim_customer c ON c.customer_id = s.customer_id
            JOIN dim_product p ON p.product_name = s.product AND p.category = s.category""")
        conn.execute("""
            INSERT INTO monthly_targets
            SELECT month, CAST(revenue_target_pkr AS REAL),
                   CAST(orders_target AS INTEGER),
                   CAST(gross_margin_pct_target AS REAL),
                   CAST(returns_rate_pct_target AS REAL),
                   CAST(new_customers_target AS INTEGER)
            FROM stg_monthly_targets""")
        conn.execute("""
            INSERT INTO monthly_prior_year
            SELECT month, CAST(revenue_pkr AS REAL),
                   CAST(orders AS INTEGER), CAST(new_customers AS INTEGER)
            FROM stg_prior_year""")

        run_sql_file(conn, ROOT / "sql" / "01_monthly_kpi.sql")
        run_sql_file(conn, ROOT / "sql" / "04_category_mix.sql")
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        if tmp_db.exists():
            tmp_db.unlink()
        return fail(f"load failed, previous database kept: {e}")
    conn.close()
    os.replace(tmp_db, DB)

    print(f"loaded: {n['daily_sales']} sale lines, {n['targets']} target "
          f"months, {n['prior_year']} prior-year months -> {DB.name}")


if __name__ == "__main__":
    sys.exit(main())
