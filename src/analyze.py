"""P30 — headline numbers + narrative for the pack, recomputed from the DB.

Reads monthly_kpi / monthly_targets / monthly_prior_year /
category_monthly and writes outputs/summary.json — the single
source the workbook, the PDF and the README quote. Nothing here is
typed: every number comes from a query, and the narrative sentences
are built from those numbers, so a wrong number shows up in the
words as well as the tables. The pack month is the latest month
with sales (or the YYYY-MM given on the command line), so the same
script builds next month's pack — or a client's — unchanged.

Usage:  python3 src/analyze.py [YYYY-MM]
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "noormart.db"
OUT = ROOT / "outputs" / "summary.json"

MONTH_NAMES = {"01": "January", "02": "February", "03": "March",
               "04": "April", "05": "May", "06": "June", "07": "July",
               "08": "August", "09": "September", "10": "October",
               "11": "November", "12": "December"}


def mname(yyyymm):
    return f"{MONTH_NAMES[yyyymm[5:]]} {yyyymm[:4]}"


def money(n):
    return f"PKR {n:,.0f}"


def prev_month(yyyymm):
    y, m = int(yyyymm[:4]), int(yyyymm[5:])
    return f"{y - (m == 1):04d}-{m - 1 if m > 1 else 12:02d}"


def pct_or_na(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not DB.exists():
        print("FAIL  database missing — run src/load_data.py first")
        return 1
    for sql in ("02_growth.sql", "03_target_variance.sql",
                "04_category_mix.sql"):
        if not (ROOT / "sql" / sql).exists():
            print(f"FAIL  missing SQL file: sql/{sql}")
            return 1
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    try:
        kpi = [dict(r) for r in conn.execute(
            "SELECT * FROM monthly_kpi ORDER BY month")]
        targets = {r["month"]: dict(r) for r in conn.execute(
            "SELECT * FROM monthly_targets")}
        growth = {r["month"]: dict(r) for r in conn.execute(
            open(ROOT / "sql" / "02_growth.sql").read())}
        var = {r["month"]: dict(r) for r in conn.execute(
            open(ROOT / "sql" / "03_target_variance.sql").read())}
        cats = [dict(r) for r in conn.execute(
            open(ROOT / "sql" / "04_category_mix.sql").read()
            .split("-- annual mix")[1])]
        sales_months = [k for k in kpi if not k["is_missing"]]
        if not sales_months:
            print("FAIL  no months with sales in monthly_kpi")
            return 1
        pack_month = argv[0] if argv else sales_months[-1]["month"]
        by_month = {k["month"]: k for k in kpi}
        if pack_month not in by_month or by_month[pack_month]["is_missing"]:
            print(f"FAIL  pack month {pack_month} has no sales")
            return 1
        if pack_month not in targets:
            print(f"FAIL  no target row for pack month {pack_month}")
            return 1
        worst_returns = max(sales_months,
                            key=lambda k: k["returns_rate_pct"] or 0)
        ret_cat = conn.execute(
            "SELECT p.category, COUNT(*) AS lines, "
            "SUM(f.line_amount_pkr) AS amount FROM fact_sales f "
            "JOIN dim_product p ON p.product_key = f.product_key "
            "WHERE f.returned = 1 AND f.month = ? GROUP BY p.category "
            "ORDER BY amount DESC LIMIT 1",
            (worst_returns["month"],)).fetchone()
    except sqlite3.Error as e:
        print(f"FAIL  database read failed ({e}) — re-run src/load_data.py")
        return 1
    finally:
        conn.close()

    pack = by_month[pack_month]
    pack_t = targets[pack_month]
    pack_g = growth[pack_month]
    pack_v = var[pack_month]
    first = sales_months[0]
    missing = [k["month"] for k in kpi if k["is_missing"]]

    annual_revenue = round(sum(k["net_revenue_pkr"] for k in kpi), 2)
    annual_orders = sum(k["orders"] for k in kpi)
    annual_profit = round(sum(k["gross_profit_pkr"] for k in kpi), 2)
    annual_margin = (round(100 * annual_profit / annual_revenue, 2)
                     if annual_revenue else 0.0)
    annual_returns = round(sum(k["returns_pkr"] for k in kpi), 2)
    annual_gross = round(sum(k["gross_sales_pkr"] for k in kpi), 2)
    annual_new = sum(k["new_customers"] for k in kpi)
    best = max(sales_months, key=lambda k: k["net_revenue_pkr"])
    worst = min(sales_months, key=lambda k: k["net_revenue_pkr"])
    top_cat = cats[0] if cats else {"category": "—", "share_pct": 0,
                                    "margin_pct": 0}
    high_margin = sorted(cats, key=lambda c: -(c["margin_pct"] or 0))[:2]
    n_months = len(sales_months)
    green = sum(1 for v in var.values() if v["revenue_rag"] == "GREEN")
    amber = sum(1 for v in var.values() if v["revenue_rag"] == "AMBER")
    red = sum(1 for v in var.values() if v["revenue_rag"] == "RED")
    prior_name = mname(f"{int(pack_month[:4]) - 1:04d}-{pack_month[5:]}")
    ret_note = ""
    if ret_cat and worst_returns["returns_pkr"]:
        ret_note = (f" {ret_cat['category']} was "
                    f"{100 * ret_cat['amount'] / worst_returns['returns_pkr']:.0f}% "
                    f"of the returned value ({ret_cat['lines']} of "
                    f"{worst_returns['returned_lines']} lines).")
    new_vs = ("beating" if pack["new_customers"]
              >= pack_t["new_customers_target"] else "against")

    narrative = [
        f"{mname(pack_month)} closed at {money(pack['net_revenue_pkr'])} — "
        f"{abs(pack_v['revenue_variance_pct'] or 0):.1f}% "
        f"{'below' if (pack_v['revenue_variance_pct'] or 0) < 0 else 'above'} "
        f"target ({money(pack_t['revenue_target_pkr'])}), "
        f"{pct_or_na(pack_g['revenue_mom_pct'])} on "
        f"{MONTH_NAMES[prev_month(pack_month)[5:]]} and "
        f"{pct_or_na(pack_g['revenue_yoy_pct'])} on {prior_name}. "
        f"Over the {n_months} months with sales, revenue was "
        f"{pack_v['revenue_rag'].lower()} this month: {green} "
        f"of {len(var)} months beat target, {red} "
        f"missed it by more than 5%, and {amber} "
        f"landed within 5% of target.",
        f"Margin was {pack['gross_margin_pct']:.1f}% against a "
        f"{pack_t['gross_margin_pct_target']:.1f}% target. The cap is "
        f"structural, not a bad month: {top_cat['category']} is "
        f"{top_cat['share_pct']:.0f}% of revenue at "
        f"{top_cat['margin_pct']:.0f}% margin, so the blended margin "
        f"follows the mix the shop actually sells — the "
        f"{pack_t['gross_margin_pct_target']:.1f}% target reflects that mix.",
        f"Returns ran at {pack['returns_rate_pct']:.1f}% in "
        f"{MONTH_NAMES[pack_month[5:]]} "
        f"(target {pack_t['returns_rate_pct_target']:.1f}%). The worst "
        f"month was {mname(worst_returns['month'])} at "
        f"{worst_returns['returns_rate_pct']:.1f}% — only "
        f"{worst_returns['returned_lines']} of "
        f"{worst_returns['sale_lines']} lines came back.{ret_note}",
        f"Customers are sticking: {pack['repeat_rate_pct']:.0f}% of "
        f"{MONTH_NAMES[pack_month[5:]]}'s active customers had bought "
        f"before, up from {first['repeat_rate_pct']:.0f}% in "
        f"{MONTH_NAMES[first['month'][5:]]} — and "
        f"{pack['new_customers']} new customers still joined in "
        f"{MONTH_NAMES[pack_month[5:]]}, {new_vs} the "
        f"{pack_t['new_customers_target']} target.",
        f"Best month was {mname(best['month'])} at "
        f"{money(best['net_revenue_pkr'])}; weakest month with sales was "
        f"{mname(worst['month'])} at {money(worst['net_revenue_pkr'])} — "
        f"a {money(best['net_revenue_pkr'] - worst['net_revenue_pkr'])} "
        f"swing between the two, which is why the pack watches the "
        f"monthly trend, not a single month.",
    ]
    if missing:
        narrative.append(
            "Missing months (no sales loaded, shown as missing, not "
            "filled): " + ", ".join(mname(m) for m in missing) + ".")

    attention = []
    for k in kpi:
        v = var[k["month"]]
        if k["is_missing"]:
            attention.append(
                f"{mname(k['month'])}: no sales loaded — shown as "
                f"missing against a {money(targets[k['month']]['revenue_target_pkr'])} "
                f"target" if k["month"] in targets else
                f"{mname(k['month'])}: no sales loaded — shown as missing")
            continue
        reds = [label for label, rag in
                (("revenue", v["revenue_rag"]),
                 ("orders", v["orders_rag"]),
                 ("margin", v["margin_rag"]),
                 ("returns", v["returns_rag"]),
                 ("new customers", v["new_customers_rag"]))
                if rag == "RED"]
        if reds:
            attention.append(
                f"{mname(k['month'])}: {', '.join(reds)} red — "
                f"revenue {v['revenue_variance_pct']:+.1f}% vs target, "
                f"margin {k['gross_margin_pct']:.1f}% vs "
                f"{targets[k['month']]['gross_margin_pct_target']:.1f}%, "
                f"returns {k['returns_rate_pct']:.1f}%")
    if high_margin:
        attention.append(
            f"Margin target: the {pack_t['gross_margin_pct_target']:.1f}% "
            f"blended target already reflects the {top_cat['category']}-heavy "
            f"mix — raising margin means shifting mix ("
            + ", ".join(f"{c['category']} {c['margin_pct']:.0f}%"
                        for c in high_margin)
            + f") or renegotiating {top_cat['category']} cost, "
            f"not asking the shop to sell harder.")

    summary = {
        "project": "P30 — Executive KPI & Stakeholder Reporting Pack",
        "client_sample": "NoorMart — fictional retailer (SAMPLE data)",
        "period": (f"{mname(kpi[0]['month'])}–{mname(kpi[-1]['month'])}"
                   if kpi[0]["month"] != kpi[-1]["month"]
                   else mname(kpi[0]["month"])),
        "pack_month": pack_month,
        "pack_month_name": mname(pack_month),
        "generated_from": "data/processed/noormart.db (seed 30, deterministic)",
        "months_with_sales": n_months,
        "missing_months": missing,
        "annual": {
            "net_revenue_pkr": annual_revenue,
            "gross_sales_pkr": annual_gross,
            "returns_pkr": annual_returns,
            "returns_rate_pct": (round(100 * annual_returns / annual_gross, 2)
                                 if annual_gross else 0.0),
            "gross_profit_pkr": annual_profit,
            "gross_margin_pct": annual_margin,
            "orders": annual_orders,
            "avg_order_value_pkr": (round(annual_revenue / annual_orders, 2)
                                    if annual_orders else 0.0),
            "new_customers": annual_new,
            "sale_lines": sum(k["sale_lines"] for k in kpi),
            "returned_lines": sum(k["returned_lines"] for k in kpi),
        },
        "pack_month_kpi": {k: pack[k] for k in
                           ("orders", "net_revenue_pkr", "gross_sales_pkr",
                            "returns_pkr", "gross_profit_pkr",
                            "gross_margin_pct", "returns_rate_pct",
                            "avg_order_value_pkr", "new_customers",
                            "repeat_customers", "repeat_rate_pct")},
        "pack_month_target": {k: pack_t[k] for k in
                              ("revenue_target_pkr", "orders_target",
                               "gross_margin_pct_target",
                               "returns_rate_pct_target",
                               "new_customers_target")},
        "pack_month_growth": {"revenue_mom_pct": pack_g["revenue_mom_pct"],
                              "revenue_yoy_pct": pack_g["revenue_yoy_pct"],
                              "orders_mom_pct": pack_g["orders_mom_pct"],
                              "orders_yoy_pct": pack_g["orders_yoy_pct"]},
        "pack_month_variance": {"revenue_variance_pct": pack_v["revenue_variance_pct"],
                                "revenue_rag": pack_v["revenue_rag"],
                                "orders_variance_pct": pack_v["orders_variance_pct"],
                                "orders_rag": pack_v["orders_rag"],
                                "margin_variance_pts": pack_v["margin_variance_pts"],
                                "margin_rag": pack_v["margin_rag"],
                                "returns_variance_pts": pack_v["returns_variance_pts"],
                                "returns_rag": pack_v["returns_rag"],
                                "new_customers_variance_pct": pack_v["new_customers_variance_pct"],
                                "new_customers_rag": pack_v["new_customers_rag"]},
        "best_month": {"month": best["month"], "name": mname(best["month"]),
                       "net_revenue_pkr": best["net_revenue_pkr"]},
        "worst_month": {"month": worst["month"], "name": mname(worst["month"]),
                        "net_revenue_pkr": worst["net_revenue_pkr"]},
        "worst_returns_month": {"month": worst_returns["month"],
                                "name": mname(worst_returns["month"]),
                                "returns_rate_pct": worst_returns["returns_rate_pct"]},
        "rag_counts_annual": {
            rag: sum(1 for m in var.values() if m["revenue_rag"] == rag)
            for rag in ("GREEN", "AMBER", "RED")},
        "category_mix_annual": cats,
        "monthly": [
            {**{k: kk[k] for k in
                ("month", "is_missing", "orders", "net_revenue_pkr",
                 "gross_sales_pkr", "returns_pkr", "gross_profit_pkr",
                 "gross_margin_pct", "returns_rate_pct",
                 "avg_order_value_pkr", "new_customers",
                 "repeat_customers", "repeat_rate_pct")},
             "revenue_target_pkr": (targets[kk["month"]]["revenue_target_pkr"]
                                    if kk["month"] in targets else None),
             "revenue_variance_pct": var[kk["month"]]["revenue_variance_pct"],
             "revenue_rag": var[kk["month"]]["revenue_rag"],
             "revenue_mom_pct": growth[kk["month"]]["revenue_mom_pct"],
             "revenue_yoy_pct": growth[kk["month"]]["revenue_yoy_pct"]}
            for kk in kpi],
        "narrative": narrative,
        "attention": attention,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"annual net revenue {money(annual_revenue)} | "
          f"{annual_orders} orders | margin {annual_margin}%")
    print(f"pack month {mname(pack_month)}: "
          f"{money(pack['net_revenue_pkr'])} "
          f"({pack_v['revenue_variance_pct']:+.1f}% vs target, "
          f"{pack_v['revenue_rag']})")
    print(f"best {mname(best['month'])} {money(best['net_revenue_pkr'])} | "
          f"worst {mname(worst['month'])} {money(worst['net_revenue_pkr'])}")
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
