"""Offline checks of cloud/modal_rescore.py: no Modal token, no network."""
import ast
import warnings
from pathlib import Path

import pytest

modal = pytest.importorskip("modal")

from cloud import modal_rescore as R  # noqa: E402

SRC = Path(R.__file__).read_text(encoding="utf-8")


def test_registers_without_credentials_and_no_gpu():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert set(R.app.registered_functions) == {"prepare", "rescore"}
        assert set(R.app.registered_entrypoints) == {"main"}
    for node in ast.parse(SRC).body:
        if isinstance(node, ast.FunctionDef):
            for d in node.decorator_list:
                if isinstance(d, ast.Call) and getattr(d.func, "attr", "") == "function":
                    kws = {k.arg for k in d.keywords}
                    assert "gpu" not in kws and "retries" not in kws


def test_cost_guard_is_cents():
    w = R.check_budget()
    assert 0 < w < 2.0
    with pytest.raises(R.CostGuardError):
        R.check_budget(budget=0.01)


def test_find_testsuite_dir_handles_zip_layouts(tmp_path):
    for layout in ("database", "test_suite_databases/database", "."):
        root = tmp_path / layout.replace("/", "_").replace(".", "flat")
        d = root / layout / "concert_singer" if layout != "." else root / "concert_singer"
        d.mkdir(parents=True)
        (d / "concert_singer.sqlite").write_bytes(b"x")
        (d.parent / "pets_1").mkdir()
        assert R.find_testsuite_dir(root) == d.parent
    assert R.find_testsuite_dir(tmp_path / "empty") is None


def test_find_testsuite_dir_skips_macosx_resource_forks(tmp_path):
    junk = tmp_path / "__MACOSX" / "database" / "concert_singer"
    junk.mkdir(parents=True)
    (junk / "._concert_singer.sqlite").write_bytes(b"x" * 212)
    assert R.find_testsuite_dir(tmp_path) is None          # debris alone is not a test suite
    real = tmp_path / "database" / "concert_singer"
    real.mkdir(parents=True)
    (real / "concert_singer.sqlite").write_bytes(b"x")
    assert R.find_testsuite_dir(tmp_path) == real.parent


def test_dirty_tree_patterns_cover_records_and_gold_file():
    assert R.dirty_used_files(" M rsi_pilot/runs_v5/s20261211/ablation/ablation.json\n")
    assert R.dirty_used_files("?? rsi_pilot/third_party/spider_dev_gold/gold_example.txt\n")
    assert R.dirty_used_files(" M rsi_pilot/rsi/rescore_ablation.py\n")
    assert not R.dirty_used_files(" M rsi_pilot/README.md\n M docs/x.md\n")


def test_image_ignores_heavy_dirs_but_keeps_ablation_records():
    assert "runs_v5/ablation_modal_run" in R.IGNORE and "runs_v5/*/arm_*" in R.IGNORE
    assert not any(p.startswith("runs_v5/s*/ablation") for p in R.IGNORE)
    assert "third_party" not in R.IGNORE
