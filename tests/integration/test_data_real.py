from __future__ import annotations

import pytest

from eval.data import load_split

pytestmark = [pytest.mark.integration, pytest.mark.timeout(600)]


def test_real_splits() -> None:
    assert len(load_split("dev")) == 225
    assert load_split("dev25")[0].instance_id == "pvlib__pvlib-python-1072"
    assert len(load_split("test")) == 500
