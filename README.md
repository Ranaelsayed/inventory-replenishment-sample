# Purchasing & Inventory Planner

Weekly demand history and a stock position go in; safety stock, reorder point and a
suggested order quantity come out, with a flag on every SKU that needs a purchasing
decision this week.

Part of a small set of supply-chain and commercial operations tools. All data here is
synthetic: no company, supplier or customer names and no real figures.

## What it does

- **Safety stock** from demand variability and lead time: `z x sigma_weekly x sqrt(lead time in weeks)`, with z set per SKU from its service level (90-99%).
- **Reorder point**: expected demand over the lead time plus safety stock.
- **Order quantity**: tops the stock position up to reorder point plus review-period cover, then rounds up to the pack size so nothing is ordered in broken packs.
- **Available stock** is on hand + on order - reserved, so committed stock is never counted twice.
- **Flags**: `oversold` (available is negative), `order now` (below reorder point), `overstock`, `no demand`.

## Run it

```bash
python3 inventory_plan.py
python3 inventory_plan.py --weeks 8 --review-days 7 --output plan.csv
```

Python 3 standard library only.

## Sample output

```
SKU       Item                                On hand  Avail.  Avg/wk  Safety    ROP  Cover  Order  Flag
--------------------------------------------------------------------------------------------------------
SKU-1004  Adhesive dressings box/100               96     -44   112.2    85.3    534   -0.4    804  oversold
SKU-1006  Reusable blood pressure cuff             64      58     9.4     5.2     66    6.2     27  order now
SKU-1007  Fingertip pulse oximeter                 12      32     9.5     4.7     66    3.4     53  order now

10 SKUs planned, 3 need a decision this week.
  SKU-1004 Adhesive dressings box/100: oversold, suggested order 804
  SKU-1006 Reusable blood pressure cuff: order now, suggested order 27
  SKU-1007 Fingertip pulse oximeter: order now, suggested order 53
```

`replenishment_plan.csv` carries the full numbers for the buyer.

## Files

| File | What it is |
| --- | --- |
| `inventory_plan.py` | the planner |
| `items.csv` | item master: lead time, stock position, pack size, service level |
| `demand_weekly.csv` | weekly demand history per SKU |
| `replenishment_plan.csv` | the plan, one row per SKU (generated) |

## Where it comes from

Built from the purchasing and inventory-planning work I do in medical supplies
distribution: keeping safety stock honest, reconciling committed stock before
promising an item to a customer, and turning a stock position into a purchase order
that respects supplier pack sizes.
