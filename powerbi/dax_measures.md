# P30 — DAX measures: NoorMart Executive KPI Pack (SAMPLE)

12 measures. Every one is written against the model in `model.md`
and verified against the SQL in `sql/` — the numbers in Power BI
must match `outputs/summary.json` to the rupee. Paste them into
**Modeling → New measure** in the table named in brackets.

## Revenue and profit

```dax
-- 1. Total Revenue [fact_sales] — NET revenue: returned lines earn nothing
Total Revenue =
SUMX (
    fact_sales,
    IF ( fact_sales[returned] = 0, fact_sales[line_amount_pkr], 0 )
)

-- 2. Gross Sales [fact_sales] — before returns, so the owner sees both
Gross Sales = SUM ( fact_sales[line_amount_pkr] )

-- 3. Returns Amount [fact_sales]
Returns Amount =
SUMX (
    fact_sales,
    IF ( fact_sales[returned] = 1, fact_sales[line_amount_pkr], 0 )
)

-- 4. Returns Rate % [fact_sales]
Returns Rate % =
DIVIDE ( [Returns Amount], [Gross Sales] )

-- 5. Gross Profit [fact_sales] — kept lines only
Gross Profit =
SUMX (
    fact_sales,
    IF ( fact_sales[returned] = 0, fact_sales[gross_profit_pkr], 0 )
)

-- 6. Gross Margin % [fact_sales]
Gross Margin % = DIVIDE ( [Gross Profit], [Total Revenue] )
```

## Orders and customers

```dax
-- 7. Total Orders [fact_sales]
Total Orders = DISTINCTCOUNT ( fact_sales[order_id] )

-- 8. Average Order Value [fact_sales]
Average Order Value = DIVIDE ( [Total Revenue], [Total Orders] )

-- 9. New Customers [dim_customer] — first order in the selected
-- month(s). VALUES (not SELECTEDVALUE) so the year total also
-- works: with all 12 months selected it returns every customer
-- whose first order falls in the year (392 in the sample).
New Customers =
COUNTROWS (
    FILTER (
        dim_customer,
        FORMAT ( dim_customer[first_order_date], "yyyy-MM" )
            IN VALUES ( dim_date[month] )
    )
)

-- 10. Repeat Rate % [fact_sales] — share of the selected month's
-- active customers whose FIRST order was in an earlier month.
-- Compare first-order MONTH with the selected month (not with the
-- earliest sale date in the month, which would count a customer
-- who joined on the 1st as repeat). Single-month context, as on
-- the pack's cards.
Repeat Rate % =
VAR SelectedMonth = SELECTEDVALUE ( dim_date[month] )
VAR ActiveCustomers =
    DISTINCTCOUNT ( fact_sales[customer_id] )
VAR RepeatCustomers =
    COUNTROWS (
        FILTER (
            VALUES ( fact_sales[customer_id] ),
            CALCULATE (
                FORMAT ( MIN ( dim_customer[first_order_date] ), "yyyy-MM" )
            ) < SelectedMonth
        )
    )
RETURN
    DIVIDE ( RepeatCustomers, ActiveCustomers )
```

## Growth and targets

```dax
-- 11. Revenue MoM % [fact_sales]
Revenue MoM % =
VAR CurrentMonth = [Total Revenue]
VAR PreviousMonth =
    CALCULATE (
        [Total Revenue],
        PREVIOUSMONTH ( dim_date[date] )
    )
RETURN
    DIVIDE ( CurrentMonth - PreviousMonth, PreviousMonth )

-- 12. Revenue YoY % [fact_sales] — prior-year monthly totals table.
-- The prior-year table keys its months one year earlier
-- ("2025-MM" for a "2026-MM" pack), so the current month must be
-- re-keyed before the lookup: matching dim_date[month] directly
-- never matches and returns blank. The year is derived, not
-- typed, so next year's pack needs no DAX edit.
Revenue YoY % =
VAR CurrentMonth = [Total Revenue]
VAR CurrentMonthText = SELECTEDVALUE ( dim_date[month] )
VAR PriorMonthText =
    FORMAT ( VALUE ( LEFT ( CurrentMonthText, 4 ) ) - 1, "0000" )
        & "-" & RIGHT ( CurrentMonthText, 2 )
VAR PriorYearRevenue =
    CALCULATE (
        SUM ( monthly_prior_year[revenue_pkr] ),
        monthly_prior_year[month] = PriorMonthText
    )
RETURN
    DIVIDE ( CurrentMonth - PriorYearRevenue, PriorYearRevenue )
```

## Targets (bonus measures, used by the pack's RAG cards)

```dax
-- Target Revenue [monthly_targets] — the selected month's target.
-- monthly_targets is deliberately NOT related to the date table
-- (see model.md), so a plain SUM would return the whole year's
-- target (PKR 13,493,000) in every month context and every
-- vs-target measure would read RED. TREATAS carries the slicer's
-- month into the targets table; with no month selected it sums
-- all 12 months, which is the correct year total.
Target Revenue =
CALCULATE (
    SUM ( monthly_targets[revenue_target_pkr] ),
    TREATAS (
        VALUES ( dim_date[month] ),
        monthly_targets[month]
    )
)

-- Revenue vs Target % [fact_sales]
Revenue vs Target % =
DIVIDE ( [Total Revenue] - [Target Revenue], [Target Revenue] )

-- Revenue YTD [fact_sales]
Revenue YTD =
TOTALYTD ( [Total Revenue], dim_date[date] )

-- Revenue RAG [fact_sales] — the pack's rule, as a measure
Revenue RAG =
VAR Ratio = DIVIDE ( [Total Revenue], [Target Revenue] )
RETURN
    IF (
        ISBLANK ( Ratio ),
        "NO TARGET",
        SWITCH (
            TRUE (),
            Ratio >= 1, "GREEN",
            Ratio >= 0.95, "AMBER",
            "RED"
        )
    )

-- Target measures for the other cards (same TREATAS pattern, so a
-- card never shows the whole year's target in a month context):
Target Orders =
CALCULATE (
    SUM ( monthly_targets[orders_target] ),
    TREATAS ( VALUES ( dim_date[month] ), monthly_targets[month] )
)

Target Margin % =
CALCULATE (
    AVERAGE ( monthly_targets[gross_margin_pct_target] ),
    TREATAS ( VALUES ( dim_date[month] ), monthly_targets[month] )
) / 100

Target Returns % =
CALCULATE (
    AVERAGE ( monthly_targets[returns_rate_pct_target] ),
    TREATAS ( VALUES ( dim_date[month] ), monthly_targets[month] )
) / 100

Target New Customers =
CALCULATE (
    SUM ( monthly_targets[new_customers_target] ),
    TREATAS ( VALUES ( dim_date[month] ), monthly_targets[month] )
)
```

## Verification table (check these after building)

| Measure | December 2026 | Year 2026 |
|---|---|---|
| Total Revenue | PKR 1,234,359 | PKR 13,486,543 |
| Gross Sales | PKR 1,293,465 | PKR 13,983,480 |
| Returns Amount | PKR 59,106 | PKR 496,937 |
| Returns Rate % | 4.6% | 3.6% |
| Gross Profit | PKR 280,326 | PKR 3,167,590 |
| Gross Margin % | 22.7% | 23.5% |
| Total Orders | 117 | 1,321 |
| Average Order Value | PKR 10,550 | PKR 10,209 |
| New Customers | 35 | 392 |
| Revenue MoM % | −11.5% | — |
| Revenue YoY % | +23.6% | — |
| Revenue vs Target % | −1.8% | — |

If any of these differ, the model is wrong — check the `returned`
filter first (it is the most common mistake: a measure that sums
`line_amount_pkr` without excluding returned lines overstates
revenue by the returns amount).
