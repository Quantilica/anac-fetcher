"""Tests for anac_fetcher.wrangling."""

from anac_fetcher.wrangling import spec_for


def test_spec_for_defaults():
    spec = spec_for("vra")
    assert spec["separator"] is None  # None = sniffa separador
    assert spec["encoding"] is None
    assert spec["numeric_columns"] == []
