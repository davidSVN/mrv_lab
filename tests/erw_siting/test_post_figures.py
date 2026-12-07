"""Tests for the LinkedIn reference figures (post_figures)."""

import pandas as pd
import pytest

from mrv_lab.erw_siting import post_figures as pf


def _table() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "scenario_id": ["base"] * 4 + ["s5"] * 2,
            "candidate": [1, 1, 1, 0, 1, 1],
            "department": ["Meta"] * 6,
            "net_tco2_per_t": [0.01, -0.02, 0.03, 0.5, -0.01, 0.002],
            "road_km": [100.0, 200.0, 300.0, 5.0, 400.0, 500.0],
            "breakeven_km": [250.0, 150.0, 400.0, 900.0, 200.0, 600.0],
        }
    )


def test_scenario_stats_uses_candidate_cells_only() -> None:
    stats = pf._scenario_stats(_table(), "base", "Meta")
    assert stats["share_net_positive_pct"] == pytest.approx(200 / 3)
    assert stats["median_net_kgco2_per_t"] == pytest.approx(10.0)
    assert stats["median_road_km"] == pytest.approx(200.0)
    assert stats["median_breakeven_km"] == pytest.approx(250.0)


def test_save_data_writes_csv(tmp_path) -> None:  # noqa: ANN001
    path = pf._save_data(pd.DataFrame({"a": [1]}), tmp_path, "P00_x")
    assert path == tmp_path / "data" / "P00_x.csv"
    assert pd.read_csv(path)["a"].tolist() == [1]


def test_default_dir_is_gitignored_private_folder() -> None:
    assert pf.default_dir().parts[-2:] == ("private", "linkedin_images")
