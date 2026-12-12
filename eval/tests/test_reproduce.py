from __future__ import annotations

from pathlib import Path

import pytest

from eval.reproduce import load_plan


def test_load_plan(tmp_path: Path) -> None:
    plan = tmp_path / "plan.toml"
    plan.write_text(
        '[[system]]\nname = "bm25_function"\nconfig = ""\n\n'
        '[[system]]\nname = "oracle"\nconfig = "bench/configs/oracle_test.toml"\n',
        encoding="utf-8",
    )
    assert load_plan(plan) == [
        ("bm25_function", ""),
        ("oracle", "bench/configs/oracle_test.toml"),
    ]


def test_load_plan_rejects_missing_name(tmp_path: Path) -> None:
    plan = tmp_path / "plan.toml"
    plan.write_text('[[system]]\nconfig = ""\n', encoding="utf-8")
    with pytest.raises(ValueError):
        load_plan(plan)
