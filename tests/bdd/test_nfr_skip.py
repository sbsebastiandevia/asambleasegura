"""Los NFR cuantitativos se verifican con k6 (tests/load/), no con pytest-bdd."""

from __future__ import annotations

from pathlib import Path

import pytest

FEATURE = Path(__file__).resolve().parents[2] / "docs/specs/features/nfr.feature"


def test_nfr_feature_existe_y_se_mide_con_k6() -> None:
    assert FEATURE.exists()
    pytest.skip("NFR-01..NFR-08 se miden con k6 en tests/load/ (ver README allí)")
