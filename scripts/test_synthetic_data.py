"""pytest wrapper: runs every check from scripts/validate_synthetic_data.py as its own test."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import validate_synthetic_data as v  # noqa: E402


@pytest.mark.parametrize("check", v.CHECKS, ids=[c.__name__ for c in v.CHECKS])
def test_check(check):
    v.results.clear()
    check()
    name, ok, msg = v.results[-1]
    assert ok, f"{name}: {msg}"
