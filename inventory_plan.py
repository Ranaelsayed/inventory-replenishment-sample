#!/usr/bin/env python3
"""Replenishment planner for a multi-SKU catalogue.

Reads an item master and weekly demand history, then calculates safety stock,
reorder point and a suggested order quantity per SKU, and flags the SKUs that
need a purchasing decision this week.

Usage:
    python3 inventory_plan.py
    python3 inventory_plan.py --weeks 8 --review-days 7 --output plan.csv
"""
from __future__ import annotations

import argparse
import csv
import math
import statistics
from collections import defaultdict

# One-tailed normal scores for the service levels a catalogue usually runs at.
Z_SCORES = {0.90: 1.28, 0.95: 1.65, 0.98: 2.05, 0.99: 2.33}


def load_items(path):
    items = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            items.append(
                {
                    "sku": row["sku"],
                    "description": row["description"],
                    "category": row["category"],
                    "lead_time_days": float(row["lead_time_days"]),
                    "on_hand": float(row["on_hand"]),
                    "on_order": float(row["on_order"]),
                    "reserved": float(row["reserved"]),
                    "pack_size": int(row["pack_size"]),
                    "service_level": float(row["service_level"]),
                }
            )
    return items


def load_demand(path):
    """Weekly demand per SKU, oldest week first."""
    demand = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            demand[row["sku"]].append((row["week"], float(row["units"])))
    return {sku: [units for _, units in sorted(rows)] for sku, rows in demand.items()}


def plan_item(item, weekly, review_days):
    recent = weekly[-12:]
    avg = statistics.fmean(recent) if recent else 0.0
    sd = statistics.pstdev(recent) if len(recent) > 1 else 0.0
    z = Z_SCORES.get(item["service_level"], 1.65)
    lead_weeks = item["lead_time_days"] / 7.0

    safety_stock = z * sd * math.sqrt(lead_weeks)
    reorder_point = avg * lead_weeks + safety_stock
    cycle_stock = avg * (review_days / 7.0)

    available = item["on_hand"] + item["on_order"] - item["reserved"]
    target = reorder_point + cycle_stock
    gap = target - available
    pack = max(item["pack_size"], 1)
    order_qty = math.ceil(gap / pack) * pack if gap > 0 else 0
    weeks_cover = available / avg if avg > 0 else float("inf")

    if avg == 0:
        flag = "no demand"
    elif available < 0:
        flag = "oversold"
    elif available < reorder_point:
        flag = "order now"
    elif weeks_cover > lead_weeks + review_days / 7.0 + 8:
        flag = "overstock"
    else:
        flag = "ok"

    return {
        "sku": item["sku"],
        "description": item["description"],
        "category": item["category"],
        "on_hand": item["on_hand"],
        "lead_time_days": item["lead_time_days"],
        "avg_weekly": avg,
        "demand_sd": sd,
        "safety_stock": safety_stock,
        "reorder_point": reorder_point,
        "available": available,
        "weeks_cover": weeks_cover,
        "order_qty": order_qty,
        "flag": flag,
    }


def report(rows):
    header = (
        f"{'SKU':<10}{'Item':<34}{'On hand':>9}{'Avail.':>8}{'Avg/wk':>8}"
        f"{'Safety':>8}{'ROP':>7}{'Cover':>7}{'Order':>7}  Flag"
    )
    print(header)
    print("-" * len(header))
    for r in rows:
        cover = "inf" if r["weeks_cover"] == float("inf") else f"{r['weeks_cover']:.1f}"
        print(
            f"{r['sku']:<10}{r['description'][:33]:<34}{r['on_hand']:>9.0f}"
            f"{r['available']:>8.0f}{r['avg_weekly']:>8.1f}{r['safety_stock']:>8.1f}"
            f"{r['reorder_point']:>7.0f}{cover:>7}{r['order_qty']:>7.0f}  {r['flag']}"
        )

    attention = [r for r in rows if r["flag"] in ("order now", "oversold")]
    print()
    print(f"{len(rows)} SKUs planned, {len(attention)} need a decision this week.")
    for r in attention:
        print(f"  {r['sku']} {r['description']}: {r['flag']}, suggested order {r['order_qty']:.0f}")


def write_csv(rows, path):
    fields = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (round(v, 2) if isinstance(v, float) and v != float("inf") else v) for k, v in r.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items", default="items.csv")
    parser.add_argument("--demand", default="demand_weekly.csv")
    parser.add_argument("--weeks", type=int, default=12, help="trailing weeks of demand to plan on")
    parser.add_argument("--review-days", type=int, default=14, help="days between purchasing reviews")
    parser.add_argument("--output", default="replenishment_plan.csv")
    args = parser.parse_args()

    demand = load_demand(args.demand)
    rows = [plan_item(item, demand.get(item["sku"], [])[-args.weeks :], args.review_days)
            for item in load_items(args.items)]
    rows.sort(key=lambda r: (r["flag"] != "oversold", r["flag"] != "order now", r["sku"]))

    report(rows)
    write_csv(rows, args.output)
    print(f"\nWritten to {args.output}")


if __name__ == "__main__":
    main()
