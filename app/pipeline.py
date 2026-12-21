"""Medallion ETL: bronze -> silver -> gold over sample e-commerce orders.

Stdlib only, so the pipeline runs anywhere (laptop, Docker, GitHub Actions)
with zero installs. Gold outputs are JSON + CSV; if pyarrow is installed a
Parquet copy is written too, queryable with DuckDB.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "data" / "seed" / "orders.csv"
BRONZE = ROOT / "data" / "bronze"
SILVER = ROOT / "data" / "silver"
GOLD = ROOT / "data" / "gold"
DOCS = ROOT / "docs"

VALID_STATUSES = {"completed", "returned", "cancelled"}


def _read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def bronze(seed: Path = SEED, out: Path = BRONZE) -> list[dict]:
    """Land raw rows untouched, stamped with lineage metadata."""
    rows = _read_csv(seed)
    ingested_at = datetime.now(timezone.utc).isoformat()
    stamped = [
        {**r, "_source": seed.name, "_ingested_at": ingested_at,
         "_row_hash": hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest()[:16]}
        for r in rows
    ]
    _write_json(out / "orders.json", stamped)
    return stamped


def silver(rows: list[dict], out: Path = SILVER) -> tuple[list[dict], dict]:
    """Clean, type, dedupe and validate. Bad rows are quarantined, not dropped silently."""
    clean, quarantine, seen = [], [], set()
    for r in rows:
        try:
            order_id = r["order_id"].strip()
            qty, price = int(r["quantity"]), float(r["unit_price"])
            status = r["status"].strip().lower()
            day = datetime.strptime(r["order_date"].strip(), "%Y-%m-%d").date()
            if not order_id or qty <= 0 or price < 0 or status not in VALID_STATUSES:
                raise ValueError("invalid field")
            if order_id in seen:
                quarantine.append({**r, "_reason": "duplicate order_id"})
                continue
            seen.add(order_id)
            clean.append({
                "order_id": order_id, "order_date": day.isoformat(),
                "month": day.strftime("%Y-%m"), "customer_id": r["customer_id"].strip(),
                "category": r["category"].strip().title(), "region": r["region"].strip().title(),
                "quantity": qty, "unit_price": price,
                "revenue": round(qty * price, 2) if status == "completed" else 0.0,
                "status": status,
            })
        except (KeyError, ValueError, AttributeError) as e:
            quarantine.append({**r, "_reason": str(e)})
    _write_json(out / "orders.json", clean)
    _write_json(out / "quarantine.json", quarantine)
    report = {
        "bronze_rows": len(rows), "silver_rows": len(clean),
        "quarantined_rows": len(quarantine),
        "checks": {
            "no_duplicate_order_ids": len({c["order_id"] for c in clean}) == len(clean),
            "all_statuses_valid": all(c["status"] in VALID_STATUSES for c in clean),
            "revenue_only_on_completed": all(
                c["revenue"] == 0 for c in clean if c["status"] != "completed"),
            "no_negative_prices": all(c["unit_price"] >= 0 for c in clean),
        },
    }
    report["passed"] = all(report["checks"].values())
    return clean, report


def _aggregate(rows: list[dict], key: str) -> list[dict]:
    agg: dict[str, dict] = defaultdict(
        lambda: {"orders": 0, "units": 0, "revenue": 0.0, "returns": 0})
    for r in rows:
        a = agg[r[key]]
        a["orders"] += 1
        a["units"] += r["quantity"]
        a["revenue"] = round(a["revenue"] + r["revenue"], 2)
        a["returns"] += r["status"] == "returned"
    return sorted(({"name": k, **v} for k, v in agg.items()),
                  key=lambda x: -x["revenue"])


def gold(rows: list[dict], report: dict, out: Path = GOLD) -> dict:
    completed = [r for r in rows if r["status"] == "completed"]
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_orders": len(rows),
        "completed_orders": len(completed),
        "total_revenue": round(sum(r["revenue"] for r in rows), 2),
        "return_rate_pct": round(
            100 * sum(r["status"] == "returned" for r in rows) / max(len(rows), 1), 2),
        "revenue_by_category": _aggregate(rows, "category"),
        "revenue_by_region": _aggregate(rows, "region"),
        "revenue_by_month": sorted(_aggregate(rows, "month"), key=lambda x: x["name"]),
        "quality": report,
    }
    _write_json(out / "summary.json", summary)
    with (out / "revenue_by_category.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["name", "orders", "units", "revenue", "returns"])
        w.writeheader()
        w.writerows(summary["revenue_by_category"])
    try:  # optional Parquet for DuckDB / lakehouse tooling
        import pyarrow as pa
        import pyarrow.parquet as pq

        pq.write_table(pa.Table.from_pylist(rows), out / "orders.parquet")
        summary["parquet"] = "data/gold/orders.parquet"
    except ImportError:
        summary["parquet"] = None
    return summary


def run(seed: Path = SEED) -> dict:
    clean, report = silver(bronze(seed))
    summary = gold(clean, report)
    if not report["passed"]:
        raise SystemExit(f"data quality checks failed: {report['checks']}")
    _write_json(DOCS / "demo.json", summary)  # precomputed data for GitHub Pages
    return summary


if __name__ == "__main__":
    s = run()
    print(f"gold: {s['total_orders']} orders, revenue {s['total_revenue']}, "
          f"quality passed={s['quality']['passed']}")
