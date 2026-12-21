from app import pipeline


def test_medallion_run(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "BRONZE", tmp_path / "bronze")
    monkeypatch.setattr(pipeline, "SILVER", tmp_path / "silver")
    monkeypatch.setattr(pipeline, "GOLD", tmp_path / "gold")
    monkeypatch.setattr(pipeline, "DOCS", tmp_path / "docs")
    # bronze/silver/gold default args bind at import; pass dirs explicitly instead
    clean, report = pipeline.silver(pipeline.bronze(out=tmp_path / "b"), out=tmp_path / "s")
    summary = pipeline.gold(clean, report, out=tmp_path / "g")
    assert report["passed"]
    assert report["quarantined_rows"] == 3  # duplicate + bad status + negative qty
    assert summary["total_orders"] == 240
    assert summary["total_revenue"] > 0
    assert summary["revenue_by_category"][0]["revenue"] >= summary["revenue_by_category"][-1]["revenue"]


def test_revenue_only_completed():
    rows = [{"order_id": "1", "order_date": "2026-01-01", "customer_id": "C1",
             "category": "books", "region": "north", "quantity": "2",
             "unit_price": "100", "status": "returned"}]
    import tempfile
    from pathlib import Path
    clean, _ = pipeline.silver(rows, out=Path(tempfile.mkdtemp()))
    assert clean[0]["revenue"] == 0.0
    assert clean[0]["category"] == "Books"
