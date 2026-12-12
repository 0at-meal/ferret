from __future__ import annotations

from eval.gold import Gold, Group
from eval.metrics import METRIC_KEYS, aggregate, cover, instance_metrics
from eval.systems import PredSpan

G0 = Gold(
    instance_id="o__n-1",
    repo="o/n",
    base_commit="0" * 40,
    files=("a.py", "b.py"),
    lines={"a.py": (10, 11), "b.py": (5,)},
    groups=(Group("a.py", "modify", (10, 11)), Group("b.py", "insert", (5,))),
    functions=("a.py::f", "b.py::<module>"),
    excluded_files=(),
)


def test_cover_order_and_dedup() -> None:
    spans = [PredSpan("a.py", 9, 11), PredSpan("a.py", 10, 12), PredSpan("b.py", 1, 3)]
    assert cover(spans, 5) == [("a.py", 9), ("a.py", 10), ("a.py", 11), ("a.py", 12), ("b.py", 1)]


def test_cover_truncates_inside_span() -> None:
    assert cover([PredSpan("a.py", 1, 100)], 3) == [("a.py", 1), ("a.py", 2), ("a.py", 3)]


def test_line_recall() -> None:
    m = instance_metrics([PredSpan("a.py", 10, 10), PredSpan("b.py", 5, 5)], [], G0)
    assert m["line_recall@100"] == 2 / 3
    assert m["line_precision@100"] == 1.0
    assert m["all_groups@100"] == 1.0


def test_all_groups_zero_when_group_missed() -> None:
    m = instance_metrics([PredSpan("a.py", 10, 11)], [], G0)
    assert m["all_groups@100"] == 0.0
    assert m["line_recall@100"] == 2 / 3


def test_file_acc() -> None:
    m = instance_metrics([PredSpan("a.py", 1, 1), PredSpan("b.py", 1, 1)], [], G0)
    assert m["file_acc@1"] == 0.0
    assert m["file_acc@3"] == 1.0
    assert m["file_recall@5"] == 1.0


def test_func_acc() -> None:
    m = instance_metrics([], ["a.py::f", "x.py::g", "b.py::<module>"], G0)
    assert m["func_acc@5"] == 1.0
    m = instance_metrics([], ["a.py::f"], G0)
    assert m["func_acc@5"] == 0.0
    assert m["func_recall@10"] == 0.5


def test_empty_prediction_scores_zero() -> None:
    m = instance_metrics([], [], G0)
    assert set(m) == set(METRIC_KEYS)
    assert all(v == 0.0 for v in m.values())


def test_aggregate_skips_none() -> None:
    agg = aggregate([{"line_recall@100": 1.0}, {"line_recall@100": None}, {"line_recall@100": 0.5}])
    assert agg["line_recall@100"] == {"mean": 75.0, "n": 2}
    assert set(agg) == set(METRIC_KEYS)
