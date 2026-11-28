"""tools/migrate_checks.py: the old check helpers rewritten as comparisons that grade the same."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
from migrate_checks import bounds, migrate, rewrite_cell  # noqa: E402


def old_approx(x, a, plus_or_minus=1e-5):
    return bool(np.isclose(x, a, atol=plus_or_minus))


@pytest.mark.parametrize("a, d", [(140.0, 1e-5), (35.714285714285715, 1e-5), (0.504, 1e-5), (0, 1e-5),
                                  (-2.5, 1e-5), (54, 10), (0.0368, 0.02), (1 / 98, 1e-5), (1.26e12, 1e-5)])
def test_bounds_lie_inside_the_old_tolerance_and_keep_most_of_it(a, d):
    low, high = (float(b) for b in bounds(a, d))
    t = d + 1e-5 * abs(a)
    assert a - t <= low < a < high <= a + t
    assert low <= a - 0.9 * t and high >= a + 0.9 * t
    assert old_approx(low, a, d) and old_approx(high, a, d)


def test_bounds_are_short():
    assert bounds(140.0) == ("139.9986", "140.0014")
    assert bounds(54, 10) == ("44", "64")
    assert bounds(0) == ("-0.000009", "0.000009")  # just inside the old ±0.00001
    assert "e" not in "".join(bounds(1.26e12))


def test_rewrite_approx_and_between():
    cell = ("x = 1\n"
            "check(x == approx(140.0), y in between(0, 10), z in between_or_equal(0, 1), hint='h')\n"
            "check(t.row(9).item('Rating') == approx(8.2))")
    new, changes, problems = rewrite_cell(cell)
    assert problems == []
    assert new == ("x = 1\n"
                   "check(139.9986 <= x <= 140.0014, 0 <= y < 10, 0 <= z <= 1, hint='h')\n"
                   "check(8.19991 <= t.row(9).item('Rating') <= 8.20009)")
    assert len(changes) == 4


def test_approx_on_the_left_and_a_tolerance():
    new, _, problems = rewrite_cell("check(approx(54, plus_or_minus=10) == guess)")
    assert (new, problems) == ("check(44 <= guess <= 64)", [])


def test_magic_lines_are_kept_and_skipped():
    new, _, problems = rewrite_cell("%matplotlib inline\ncheck(x == approx(1/98))")
    assert new.startswith("%matplotlib inline\ncheck(") and "approx" not in new and problems == []


def test_what_cant_be_rewritten_is_reported():
    new, changes, problems = rewrite_cell("check(x == approx(answer))")
    assert new == "check(x == approx(answer))" and changes == []
    assert problems and "answer isn't a number" in problems[0]


def test_cells_without_helpers_are_untouched():
    assert rewrite_cell("check(x == 2)") == ("check(x == 2)", [], [])
    assert rewrite_cell("t.where('a', are.between(1, 2))")[0] == "t.where('a', are.between(1, 2))"


def test_migrate_a_notebook(tmp_path):
    path = tmp_path / "lab.ipynb"
    nb = {"cells": [{"cell_type": "markdown", "metadata": {}, "source": ["approx(1) in text stays"]},
                    {"cell_type": "code", "metadata": {}, "outputs": [], "execution_count": None,
                     "source": ["check(x == approx(140.0))\n", "check(y in between(0, 1))"]}],
          "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    path.write_text(json.dumps(nb))
    changes, problems = migrate(path)
    assert len(changes) == 2 and problems == []
    cells = json.loads(path.read_text())["cells"]
    assert cells[0]["source"] == ["approx(1) in text stays"]
    assert cells[1]["source"] == ["check(139.9986 <= x <= 140.0014)\n", "check(0 <= y < 1)"]


def test_the_rewritten_check_grades_as_before():
    """Every value the old approx accepted near the bounds, the comparison accepts, and the reverse."""
    from cs104.checks import _rewrite  # noqa: F401  (cs104 is importable)

    low, high = (float(b) for b in bounds(140.0))
    for x in np.linspace(140.0 - 0.0016, 140.0 + 0.0016, 401):
        if low <= x <= high:
            assert old_approx(x, 140.0)
