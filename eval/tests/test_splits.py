from __future__ import annotations

import json
from pathlib import Path

DEV25 = [
    "pvlib__pvlib-python-1072",
    "pvlib__pvlib-python-1707",
    "pylint-dev__astroid-1978",
    "pylint-dev__astroid-984",
    "pylint-dev__astroid-1196",
    "pyvista__pyvista-4406",
    "marshmallow-code__marshmallow-2123",
    "pylint-dev__astroid-1417",
    "pydicom__pydicom-955",
    "sqlfluff__sqlfluff-4041",
    "pylint-dev__astroid-1616",
    "marshmallow-code__marshmallow-1524",
    "pvlib__pvlib-python-1616",
    "sqlfluff__sqlfluff-3648",
    "pylint-dev__astroid-1719",
    "sqlfluff__sqlfluff-1625",
    "pydicom__pydicom-916",
    "sqlfluff__sqlfluff-2419",
    "sqlfluff__sqlfluff-2326",
    "pydicom__pydicom-1228",
    "pyvista__pyvista-3750",
    "sqlfluff__sqlfluff-2625",
    "pylint-dev__astroid-1364",
    "pvlib__pvlib-python-1349",
    "pvlib__pvlib-python-1822",
]


def test_dev25_ids_match_eval_md() -> None:
    path = Path(__file__).resolve().parents[1] / "data" / "splits.json"
    assert json.loads(path.read_text(encoding="utf-8"))["dev25"] == DEV25
