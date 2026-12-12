from __future__ import annotations

import json
from pathlib import Path

import pytest

from eval import compare
from eval.stats import bootstrap_ci, paired


def test_bootstrap_constant() -> None:
    assert bootstrap_ci([0.5] * 10) == (0.5, 0.5, 0.5)


def test_bootstrap_deterministic() -> None:
    values = [1.0] * 40 + [0.0] * 60
    first, second = bootstrap_ci(values), bootstrap_ci(values)
    assert first == second
    mean, lo, hi = first
    assert mean == pytest.approx(0.4)
    assert lo < 0.4 < hi


def test_paired_identical_is_zero() -> None:
    x = [0.1, 0.5, 0.9, 0.3]
    res = paired(x, x)
    assert (res["delta"], res["lo"], res["hi"], res["sd"]) == (0.0, 0.0, 0.0, 0.0)


def test_paired_length_mismatch() -> None:
    with pytest.raises(ValueError):
        paired([0.1, 0.2], [0.1])


def _run_dir(root: Path, name: str, values: list[float]) -> Path:
    d = root / name
    d.mkdir()
    rows = [
        {"instance_id": f"i-{k}", "status": "ok", "line_recall@100": v}
        for k, v in enumerate(values)
    ]
    (d / "per_instance.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8"
    )
    return d


def test_compare_cli_format(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    a = _run_dir(tmp_path, "a", [1.0, 1.0, 0.0])
    b = _run_dir(tmp_path, "b", [0.0, 1.0, 0.0])
    assert compare.main([str(a), str(b), "--metric", "line_recall@100"]) == 0
    line = capsys.readouterr().out.strip()
    assert line.startswith("Δ line_recall@100 = +33.33 (95% CI ")
    assert line.endswith(", n = 3")
