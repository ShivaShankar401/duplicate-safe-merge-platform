"""Tests for checksum calculation, normalization, and classification services."""
import pandas as pd
from app.services.ingestion import _checksum, _normalise_columns
from app.services.detection import _classify


def test_checksum_determinism():
    """Identical rows must produce identical SHA-256 checksums."""
    row1 = {"order_id": "ORD-101", "customer_name": "Alice", "total_amount": "100.0"}
    row2 = {"order_id": "ORD-101", "customer_name": "Alice", "total_amount": "100.0"}
    assert _checksum(row1) == _checksum(row2)


def test_checksum_differs_on_variation():
    """Differing rows must produce different checksums."""
    row1 = {"order_id": "ORD-101", "customer_name": "Alice", "total_amount": "100.0"}
    row2 = {"order_id": "ORD-101", "customer_name": "Alice", "total_amount": "200.0"}
    assert _checksum(row1) != _checksum(row2)


def test_normalise_column_headers():
    """Verify common header variations are mapped to standard business fields."""
    df = pd.DataFrame(columns=["Order ID", "Customer", "QTY", "Price", "Total"])
    norm = _normalise_columns(df)
    assert "order_id" in norm.columns
    assert "customer_name" in norm.columns
    assert "quantity" in norm.columns
    assert "unit_price" in norm.columns
    assert "total_amount" in norm.columns


def test_classify_exact_duplicate():
    """No conflicting fields should classify as exact_duplicate."""
    classification, confidence, rec = _classify([], {})
    assert classification == "exact_duplicate"
    assert confidence >= 0.95


def test_classify_field_conflict():
    """Conflicts in total_amount or quantity should classify as field_conflict."""
    diff = {"total_amount": ["100.0", "200.0"]}
    classification, confidence, rec = _classify([], diff)
    assert classification == "field_conflict"
    assert confidence > 0.60
