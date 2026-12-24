"""check takes expressions. Moved from thinkai's tests/test_check.py (decision 4)."""

import os
import subprocess
import sys

import numpy as np
import pytest


from datascience import Table, make_array

from cs104 import LibraryError, check
from cs104.checks import CheckSource, install
from cs104.errors import explain_python_error


@pytest.fixture(autouse=True)
def not_strict(monkeypatch):
    monkeypatch.delenv("CS104_STRICT_CHECKS", raising=False)


class Cells:
    """Runs cells as a notebook would, with check's source rewritten, and returns what they print."""

    def __init__(self, capsys):
        self.capsys = capsys
        self.user_ns = {"check": check, "np": np, "Table": Table, "make_array": make_array}
        self.ast_transformers, self.input_transformers_post = [], []
        install(self)

    def run(self, cell):
        import ast

        for step in self.input_transformers_post:
            step(cell.splitlines(keepends=True))
        tree = ast.parse(cell)
        for step in self.ast_transformers:
            tree = step.visit(tree)
        ast.fix_missing_locations(tree)
        exec(compile(tree, "<cell>", "exec"), self.user_ns)
        return self.capsys.readouterr().out


@pytest.fixture
def cells(capsys):
    made = Cells(capsys)
    made.run("""
results = Table().with_columns('species', make_array('a', 'b', 'a'), 'Prediction', make_array('a', 'b', 'b'))
diagnosis_counts = Table().with_columns('diagnosis', make_array('b', 'm'), 'count', make_array(357, 212))
malignant_fraction = 0.62741
accuracy = 0.85
percent = 85.3
word = 'Malignant'
blank = ...
first = make_array(1, 2, 3, 4)
second = make_array(1, 2, 3.5, 9)
""")
    return made


# What it prints


def test_every_passing_statement_is_listed(cells):
    assert cells.run("check(results.num_rows == 3, 'species' in results.labels, accuracy > 0.5)") == (
        "  ✅ results.num_rows == 3\n"
        "  ✅ 'species' in results.labels\n"
        "  ✅ accuracy > 0.5\n")


def test_a_failing_statement_shows_both_sides_and_the_unrounded_value(cells):
    """The example in the design doc, exactly."""
    out = cells.run("""check(
    diagnosis_counts.num_rows == 2,
    round(malignant_fraction, 3) == 0.373,
    hint='Divide the malignant count by the number of rows.',
)""")
    assert out == (
        "Not yet: 1 of 2 checks passed.\n"
        "\n"
        "  ✅ diagnosis_counts.num_rows == 2\n"
        "  ❌ round(malignant_fraction, 3) == 0.373\n"
        "        round(malignant_fraction, 3)  is   0.627\n"
        "        it should be                       0.373\n"
        "        malignant_fraction            is   0.62741\n"
        "\n"
        "Hint: Divide the malignant count by the number of rows.\n")


def test_no_hint_when_everything_passes(cells):
    assert "Hint" not in cells.run("check(accuracy > 0.5, hint='Try again.')")


@pytest.mark.parametrize(
    "statement,words",
    [
        ("accuracy == 0.373", "it should be       0.373"),
        ("accuracy != 0.85", "it should not be       0.85"),
        ("accuracy > 0.9", "it should be more than       0.9"),
        ("accuracy >= 0.9", "it should be at least       0.9"),
        ("accuracy < 0.5", "it should be less than       0.5"),
        ("accuracy <= 0.5", "it should be at most       0.5"),
        ("0 <= accuracy <= 0.5", "it should be between       0 and 0.5"),
        ("0 < accuracy < 0.5", "more than 0 and less than 0.5"),
        ("1 > accuracy >= 0.9", "at least 0.9 and less than 1"),
        ("0.9 < accuracy", "it should be more than       0.9"),
        ("0.5 == accuracy", "it should be       0.5"),
        ("'prediction' in results.labels", "it should contain       'prediction'"),
        ("'M' not in word", "it should not contain       'M'"),
        ("word in ('a', 'b')", "it should be in       ('a', 'b')"),
        ("word is None", "it should be       None"),
    ],
)
def test_wording_follows_the_operator(cells, statement, words):
    out = cells.run(f"check({statement})")
    assert f"❌ {statement}\n" in out and words in out, out


def test_a_table_is_described_and_never_printed(cells):
    out = cells.run("check(results.num_rows == 5)")
    assert "results           is   a Table with 3 rows and 2 columns" in out


def test_numbers_that_only_look_equal_are_written_out(cells):
    assert "123456.1231" in cells.run("check(123456.1231 == 123456.1234)")


def test_and_gets_a_line_for_each_part(cells):
    out = cells.run("check(accuracy > 0.5 and accuracy > 0.9 and nothing > 3)")
    assert "        ✅ accuracy > 0.5\n" in out
    assert "        ❌ accuracy > 0.9\n" in out
    assert "–  nothing > 3    (not reached)" in out


def test_or_and_not(cells):
    assert "neither part is True" in cells.run("check(accuracy > 0.9 or word == 'x')")
    assert "accuracy > 0.5 is True, and it should be False" in cells.run("check(not accuracy > 0.5)")
    assert "❌" not in cells.run("check(accuracy > 0.9 or word == 'Malignant', not accuracy > 0.9)")


@pytest.mark.parametrize(
    "statement,words",
    [
        ("first == second", "2 of 4 values differ; the first is item 2: 3, should be 3.5"),
        ("np.all(first == second)", "2 of 4 values differ; the first is item 2: 3, should be 3.5"),
        ("np.allclose(first, second)", "2 of 4 values differ; the first is item 2: 3, should be 3.5"),
        ("all(first > 3)", "3 of 4 values don't fit; the first is item 0: 1, should be more than 3"),
        ("first == make_array(1)", "first has 4 values; it should have 1"),
    ],
)
def test_arrays(cells, statement, words):
    out = cells.run(f"check({statement})")
    assert words in out, out


def test_arrays_that_match_pass(cells):
    out = cells.run("check(first == first, np.all(first > 0), np.allclose(first, first))")
    assert out.count("✅") == 3 and "❌" not in out


@pytest.mark.parametrize(
    "statement,note",
    [
        ("'3' == 3", "One is text and the other is a number."),
        ("word > 3", "One is text and the other is a number."),
        ("word == 'malignant'", "These differ only in capital letters."),
        ("word == 'Malignant '", "These differ only in spaces."),
        ("'prediction' in results.labels", "These differ only in capital letters."),
        ("results.labels == ('species', 'prediction')", "These differ only in capital letters."),
        ("percent == 0.853", "This looks like a percentage, but it should be a proportion, between 0 and 1."),
        ("0 <= percent <= 1", "This looks like a percentage, but it should be a proportion, between 0 and 1."),
    ],
)
def test_near_misses(cells, statement, note):
    out = cells.run(f"check({statement})")
    assert out.rstrip().endswith(note), out


@pytest.mark.parametrize(
    "statement",
    [
        "0.1 + 0.2 == 0.3",
        "0.1 + 0.2 - 0.3 == 0",
        "malignant_fraction == 0.627",
        "0.627 == malignant_fraction",
        "make_array(malignant_fraction, 1) == make_array(0.627, 1)",
        "np.all(make_array(malignant_fraction, 1) == make_array(0.627, 1))",
        "np.allclose(make_array(malignant_fraction, 1), make_array(0.627, 1))",
        "[malignant_fraction, 'a'] == [0.627, 'a']",
        "accuracy > 0.9 or malignant_fraction == 0.627",
        "malignant_fraction == 0.627 == 0.62741",
    ],
)
def test_values_that_differ_only_by_rounding_are_equal(cells, monkeypatch, statement):
    """They pass, and nothing is said about it."""
    monkeypatch.setenv("CS104_STRICT_CHECKS", "1")
    assert cells.run(f"check({statement})") == f"  ✅ {statement}\n"


@pytest.mark.parametrize(
    "statement",
    [
        "malignant_fraction == 0.628",
        "malignant_fraction == 0.6",  # one decimal is too few to call rounding
        "1234567890 == 1234567891",  # whole numbers aren't rounded
        "[malignant_fraction] == (0.627,)",
        "malignant_fraction == 0.627 == 5",
        "np.zeros((2, 2)) == np.zeros((3, 3))",
    ],
)
def test_more_than_rounding_is_still_different(cells, statement):
    out = cells.run(f"check({statement})")
    assert f"❌ {statement}" in out and "stopped" not in out, out


def test_rounded_values_are_not_counted_as_different(cells):
    out = cells.run("check(make_array(malignant_fraction, 1) == make_array(0.627, 2))")
    assert "1 of 2 values differ; the first is item 1: 1.0, should be 2.0" in out


@pytest.mark.parametrize("statement", ["accuracy == 0.9", "results.num_rows == 4", "word == 'benign'", "results.num_rows == 0.5"])
def test_other_misses_have_no_note(cells, statement):
    out = cells.run(f"check({statement})")
    assert "differ only" not in out and "looks like" not in out and "One is" not in out, out


# Reasons


def test_plain_reasons_and_every_statement_reported(cells):
    out = cells.run("check(blank != 3, not_made > 1, results.column('x') == 1, 1 / 0 == 1, accuracy > 0.5)")
    assert "Not yet: 1 of 5 checks passed." in out
    assert "blank is still ... : replace the ... in your answer" in out
    assert "not_made isn't defined yet: run the cell that makes it" in out
    assert "it stopped with an error: " in out and "division by zero" in out
    assert "✅ accuracy > 0.5" in out


def test_a_function_that_still_gives_back_dots(cells):
    cells.run("def half(x):\n    return ...")
    assert "half(4) is still ..." in cells.run("check(half(4) == 2)")


def test_each_piece_is_evaluated_once(cells):
    cells.run("calls = make_array()\ndef noted(x):\n    global calls\n    calls = np.append(calls, x)\n    return x")
    cells.run("check(noted(1) == 5, 0 < noted(2) < 1, noted(3) == 9 and noted(4) == 4)")
    assert list(cells.user_ns["calls"]) == [1, 2, 3]


# How it sees the expression


def test_source_is_kept_as_written(cells):
    out = cells.run('check(\n    word\n    == "it\'s",\n    6e10   ==   accuracy,\n)')
    assert 'word == "it\'s"' in out and "6e10   ==   accuracy" in out


def test_check_inside_a_function_sees_its_names(cells):
    cells.run("def look(amount):\n    check(amount > 3, accuracy > 0.5)")
    out = cells.run("look(2)")
    assert "amount                  is   2" in out and "1 of 2" in out


def test_someone_elses_check_is_left_alone(cells):
    cells.run("def check(x):\n    print('mine', x)\ncheck(1 + 1)")
    assert cells.run("check(1 + 2)") == "mine 3\n"


def test_installing_twice_leaves_one(cells):
    install(cells)
    assert [type(t) for t in cells.ast_transformers] == [CheckSource] and len(cells.input_transformers_post) == 1


def test_in_a_real_notebook_shell():
    code = """
from IPython.core.interactiveshell import InteractiveShell
shell = InteractiveShell.instance()
shell.run_cell("from cs104 import *\\ncheck(1 == 1)")
shell.run_cell("x = 2")
result = shell.run_cell("check(\\n    x == 3,\\n)")
assert result.error_in_exec is None, result.error_in_exec
"""
    environment = {k: v for k, v in os.environ.items() if k != "CS104_STRICT_CHECKS"}
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=environment)
    assert done.returncode == 0, done.stderr
    assert "✅ 1 == 1" in done.stdout
    assert "x             is   2" in done.stdout


# Outside a notebook


def test_values_show_the_statement_and_its_names(capsys):
    table = Table().with_columns("x", make_array(1, 2))
    total = 3
    check(table.num_rows == 2, total
          > 5)
    out = capsys.readouterr().out
    assert "✅ table.num_rows == 2" in out
    assert "❌ total > 5\n        total  is   3\n" in out


def test_an_error_in_a_value_is_pythons_own():
    with pytest.raises(ZeroDivisionError):
        check(1 / 0 == 1)


def test_values_without_source(capsys):
    exec(compile("check(1 == 2)", "<nowhere>", "exec"), {"check": check})
    assert "❌ statement 1" in capsys.readouterr().out


# Mistakes


def test_a_quoted_statement_says_to_remove_the_quotes(cells):
    with pytest.raises(LibraryError, match="Remove the quotes"):
        check("accuracy > 0.5")
    with pytest.raises(LibraryError, match="Remove the quotes"):
        cells.run("check(accuracy > 0.5, 'accuracy > 0.6')")


def test_a_statement_that_is_not_a_comparison(cells):
    number = 0.8
    for mistake in (lambda: check(number), lambda: cells.run("check(accuracy)"), lambda: cells.run("check(first)"),
                    lambda: cells.run("check(accuracy and accuracy > 0)"), lambda: check()):
        with pytest.raises(LibraryError, match="check needs a comparison"):
            mistake()


def test_a_function_without_its_parentheses(cells):
    cells.run("def score():\n    return 0.9\nclass Model:\n    def accuracy(self):\n        return 0.9\nmodel = Model()")
    for text, name in (("score", "score"), ("model.accuracy", "accuracy"), ("np.mean", "mean"), ("max", "max"), ("np.sqrt", "sqrt")):
        with pytest.raises(LibraryError) as mistake:
            cells.run(f"check({text})")
        assert str(mistake.value).endswith(
            f"{text} is the function {name}, which is neither. "
            f"To use its answer, call it with parentheses, such as {text}().")
    out = cells.run("check(score == 0.9)")
    assert "the function score" in out and "0x" not in out


def test_no_value_is_shown_as_an_address(cells):
    cells.run("class Model:\n    pass\nmodel = Model()\nnameless = lambda: 1")
    for text, words in (("model", "a value of type Model"), ("Model", "the class Model"), ("nameless", "the function without a name")):
        with pytest.raises(LibraryError) as mistake:
            cells.run(f"check({text})")
        assert f"{text} is {words}, which is neither." in str(mistake.value)
    assert "[the class Model]" in cells.run("check([Model] == 1)")


def test_a_function_without_a_return_fails_only_its_own_statement(cells, capsys):
    cells.run("def is_big(x):\n    x > 3\ndef is_small(x):\n    return 'yes'")
    out = cells.run("check(is_big(5), accuracy > 0.5, not is_big(1), is_small(2), accuracy > 0.5 and is_big(5))")
    assert "Not yet: 1 of 5 checks passed." in out and "✅ accuracy > 0.5" in out
    assert ("  ❌ is_big(5)\n"
            "        is_big(5)     is   None\n"
            "        it should be       True\n"
            "        Make sure the function returns True or False.\n") in out
    assert "        it should be       False\n" in out
    assert "is_small(2)   is   'yes'" in out and "Compare it with something, or" in out

    def is_big(x):
        x > 3

    check(is_big(5), 1 < 2)
    out = capsys.readouterr().out
    assert "1 of 2" in out and "Make sure the function returns True or False." in out


def test_a_function_without_a_return_is_still_strict(cells, monkeypatch):
    monkeypatch.setenv("CS104_STRICT_CHECKS", "1")
    cells.run("def is_big(x):\n    x > 3")
    with pytest.raises(LibraryError, match=r"A check failed: is_big\(5\)"):
        cells.run("check(is_big(5))")


def test_one_equals_sign():
    with pytest.raises(TypeError) as mistake:
        check(accuracy=0.5)
    assert "two equals signs: check(accuracy == ...)" in explain_python_error(TypeError, mistake.value)


def test_strict_stops(cells, monkeypatch):
    monkeypatch.setenv("CS104_STRICT_CHECKS", "1")
    with pytest.raises(LibraryError, match="A check failed: accuracy == 2"):
        cells.run("check(accuracy > 0.5, accuracy == 2)")
    with pytest.raises(LibraryError, match="A check failed: 1 == 2"):
        check(1 == 2)


def test_a_course_packages_copy_works_as_check(cells):
    from cs104.checks import copy_of_check

    theirs = copy_of_check("course", "Test your answer, in the course's words.")
    assert theirs.__module__ == "course" and theirs.__doc__.startswith("Test your answer")
    cells.user_ns["check"] = theirs
    out = cells.run("check(accuracy > 0.9)")
    assert "it should be more than       0.9" in out  # the statement's source, as for check


def test_a_copy_outside_a_notebook_sees_its_callers_names(capsys):
    from cs104.checks import copy_of_check

    theirs = copy_of_check("course", "")
    total = 3
    theirs(total > 5)
    assert "❌ total > 5\n        total  is   3\n" in capsys.readouterr().out


def test_rewrite_gives_check_its_statements_as_text():
    from cs104.checks import check

    assert check.rewrite("check(len(numbers) == 3)\n") == "check.statements('len(numbers) == 3')\n"
    assert check.rewrite("check(x > 1, y < 2, hint='h')\n") == "check.statements('x > 1', 'y < 2', hint='h')\n"
    assert check.rewrite("x == 2\n") == "x == 2\n"  # no check: unchanged
    assert check.rewrite("check = print\ncheck(1)\n") == "check = print\ncheck(1)\n"
    assert check.rewrite("check(\n") == "check(\n"  # not Python


def test_a_rewritten_test_says_to_replace_the_blank(capsys):
    from cs104.checks import check

    namespace = {"check": check, "numbers": ...}
    exec(compile(check.rewrite("check(len(numbers) == 3)\n"), "<test>", "single"), namespace)
    out = capsys.readouterr().out
    assert "numbers is still ... : replace the ... in your answer" in out


def test_a_course_packages_copy_can_rewrite_too():
    from cs104.checks import copy_of_check

    copy = copy_of_check("course", "doc")
    assert copy.rewrite("check(a == 1)\n") == "check.statements('a == 1')\n"


def test_a_chain_holds_for_an_array_when_every_value_fits(cells):
    """-200 <= gains <= 200 with an array, as the CS104 labs write it: each link holds at every item."""
    cells.run("gains = make_array(1, 50, 199)")
    assert "✅" in cells.run("check(-200 <= gains <= 200)")
    assert "✅" in cells.run("check(0 <= gains <= 200 <= 300)")
    out = cells.run("check(0 <= gains <= 5)")
    assert "2 of 3 values don't fit; the first is item 1: 50" in out
    assert "it should be between" in out and "0 and 5" in out
    assert "ambiguous" not in out


def test_a_rewritten_approx_on_an_array_grades_as_before(cells):
    """The old x == approx(54, plus_or_minus=10) took arrays; its rewrite does too."""
    cells.run("votes = make_array(50, 60)")
    assert "✅" in cells.run("check(44 <= votes <= 64)")
    assert "1 of 2 values don't fit" in cells.run("check(44 <= votes <= 55)")


def test_x_not_equal_to_blank_asks_that_x_was_filled_in(cells):
    """check(species != ...), as the CS104 labs write it: passes once species is filled in."""
    cells.run("species = Table().with_columns('a', make_array(1))")
    assert "✅" in cells.run("check(species != ...)")
    assert "✅" in cells.run("check(species is not ...)")
    cells.run("species = ...")
    assert "species is still ... : replace the ... in your answer" in cells.run("check(species != ...)")
    assert "it still has ... : replace the ... in your answer" in cells.run("check(... == 3)")
