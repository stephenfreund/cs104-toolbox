"""Every error in a notebook is a red box, with the student's code and Python's full report.

Moved from thinkai's tests/test_error_box.py (decisions 4 and 28)."""

import sys

import pytest

from cs104._error_box import show_error

from IPython.core.interactiveshell import InteractiveShell


@pytest.fixture
def box(monkeypatch):
    """Runs cells and returns the box the last one shows, as (text, html)."""
    shell = InteractiveShell.instance()
    shown = []
    monkeypatch.setattr("IPython.display.display", lambda data, raw: shown.append((data["text/plain"], data["text/html"])))
    shell.set_custom_exc((Exception, KeyboardInterrupt),
                         lambda shell, etype, evalue, tb, tb_offset=None: show_error(shell, etype, evalue, tb))

    def run(*cells):
        shown.clear()
        for cell in cells:
            shell.run_cell(cell)
        assert len(shown) == 1, shown
        return shown[0]

    shell.run_cell("from cs104 import *\nfrom datascience import *")
    yield run
    shell.set_custom_exc((), None)


@pytest.mark.parametrize(
    "cell,heading",
    [
        ("dayz * 24", "NameError: name 'dayz' is not defined"),
        ("'3' + 4", 'TypeError: can only concatenate str (not "int") to str'),
        ("assert False", "AssertionError"),
        ("print('hello'", "SyntaxError: '(' was never closed"),
        ("greeting = 'hello", "SyntaxError: unterminated string literal"),
        ("if True:\nx = 1", "IndentationError: expected an indented block"),
        ("raise KeyboardInterrupt", "This cell was stopped before it finished."),
        ("raise LibraryError('Try again.')", "LibraryError: Try again."),
        ("Table().num_rows()", "LibraryError: num_rows is a number"),
    ],
)
def test_any_error_is_a_box_with_full_details(box, cell, heading):
    text, markup = box(cell)
    assert text.startswith(heading)
    assert "<details" in markup and "Full Details" in markup


def test_the_line_is_marked_among_its_neighbors(box):
    text, markup = box("a = 1\nb = 2\nc = 3\nd = nope\ne = 5\nf = 6\ng = 7")
    assert text == (
        "NameError: name 'nope' is not defined\n\n"
        "      2  b = 2\n"
        "      3  c = 3\n"
        "----> 4  d = nope\n"
        "             ^^^^\n"
        "      5  e = 5\n"
        "      6  f = 6")
    assert markup.count("➤") == 1
    # One piece of code has no caption, and its line is styled as the others: no red.
    assert "of your cell" not in markup and "#fff0f0" not in markup
    assert '<span style="color:#c00;">➤</span>' in markup  # only the arrow is red


def test_a_library_error_shows_the_line_too(box):
    text, markup = box("t = Table().with_columns('age', make_array(1, 2))\nt.column('Age')")
    assert "Did you mean 'age'?" in text and "----> 2  t.column('Age')" in text
    # Full Details has the whole report, down into the library.
    assert "_no_such_column" in markup and "Traceback" in markup


def test_a_course_package_error_is_headed_by_its_own_name(box):
    text, _ = box("class CourseError(LibraryError):\n    pass\nraise CourseError('Try again.')")
    assert text.startswith("CourseError: Try again.")


def test_a_function_from_another_cell_gets_its_own_panel(box):
    text, _ = box("def half(a):\n    return a / 0", "half(2)")
    assert "Line 1 of your cell:\n----> 1  half(2)" in text
    assert "Line 2 of the cell that makes half:" in text and "----> 2      return a / 0" in text


def test_a_function_in_the_same_cell_shares_one_panel(box):
    text, _ = box("def half(a):\n    return a / 0\nhalf(2)")
    assert "Line 3 of your cell, then line 2, inside half:" in text
    assert text.count("half(2)") == 1 and text.count("---->") == 2


def test_a_syntax_error_points_at_the_place(box):
    text, _ = box("temp = = 35")
    assert text.endswith("----> 1  temp = = 35\n                ^")


def test_explained_python_errors_keep_pythons_message(box):
    text, markup = box("def half(amount):\n    return amount / 2", "half()")
    assert "half also needs: amount. Call it like this: half(amount)." in text
    assert "Python's own message: TypeError" in text and "Python's own message" in markup


def test_text_in_an_error_is_never_html(box):
    _, markup = box("raise ValueError('<script>alert(1)</script>')")
    assert "<script>" not in markup


def test_an_error_that_cannot_say_what_it_is(box):
    text, _ = box("class Broken(Exception):\n    def __str__(self):\n        raise ValueError\nraise Broken()")
    assert text.startswith("Broken\n")


def test_a_runaway_function_has_a_short_report(box):
    _, markup = box("def again(n):\n    return again(n + 1)\nagain(0)")
    assert len(markup) < 100_000


def test_the_handler_covers_pythons_errors_and_the_stop_button(monkeypatch):
    from cs104.errors import install_handler

    monkeypatch.delenv("CS104_STRICT_CHECKS", raising=False)
    shell = InteractiveShell.instance()
    install_handler()
    assert shell.custom_exceptions == (Exception, KeyboardInterrupt)
    monkeypatch.setattr(shell, "kernel", object(), raising=False)  # as in Jupyter
    shown = []
    monkeypatch.setattr("IPython.display.display", lambda data, raw: shown.append(data["text/plain"]))
    shell.run_cell("1/0")
    assert shown and shown[0].startswith("ZeroDivisionError: division by zero")
    assert sys.last_type is ZeroDivisionError  # for %debug
    shell.set_custom_exc((), None)


def test_a_library_function_links_to_its_documentation(box):
    text, markup = box("Table().with_columns('a')")
    assert ("More about with_columns: https://cs104williams.github.io/assets/python-library-ref.html#with_columns"
            in text)
    assert '<a href="https://cs104williams.github.io/assets/python-library-ref.html#with_columns"' in markup


def test_a_function_written_in_c_links_by_its_name(box):
    text, _ = box("len(5)")
    assert "More about len: https://cs104williams.github.io/assets/python-library-ref.html#len" in text


def test_the_students_own_function_has_no_link(box):
    text, _ = box("def half(a):\n    return a / 0", "half(2)")
    assert "More about" not in text


def test_nothing_is_wrapped():
    import builtins

    import numpy as np
    from datascience import Table

    import cs104  # noqa: F401

    assert type(builtins.len).__name__ == "builtin_function_or_method"
    assert Table.with_columns.__qualname__ == "Table.with_columns"
    assert np.mean.__module__ == "numpy"


def test_a_course_package_can_turn_the_links_off(box):
    from cs104 import docs

    docs.show_links(False)
    try:
        text, _ = box("Table().with_columns('a')")
        assert "More about" not in text
    finally:
        docs.show_links(True)


def test_a_private_course_error_is_named_by_its_public_class(box):
    from datascience.errors import LibraryError

    import builtins

    class CourseError(LibraryError):
        pass

    class _Private(CourseError, AttributeError):
        pass

    builtins._Private = _Private
    try:
        text, _ = box("raise _Private('No such thing.')")
    finally:
        del builtins._Private
    assert text.startswith("CourseError: No such thing.")


def test_hidden_packages_are_left_out_of_full_details(box):
    from cs104 import _error_box

    _, html = box("from datascience import Table\nTable().with_columns('a', [1]).column('b')")
    assert "datascience/tables.py" in html
    _error_box.hide_frames("datascience")
    try:
        text, html = box("from datascience import Table\nTable().with_columns('a', [1]).column('b')")
    finally:
        _error_box._hidden.clear()
    assert "datascience/tables.py" not in html and "Traceback" in html
    assert "There's no column called 'b'" in text


def test_the_part_that_failed_is_underlined_in_red(box):
    """As Python's own tracebacks do: ^^^^ under the expression that was running."""
    text, markup = box("t = Table().with_columns('age', make_array(1, 2))\nn = t.column('Age') * 2")
    assert "----> 2  n = t.column('Age') * 2\n             ^^^^^^^^^^^^^^^" in text
    assert '<div style="padding:0 10px;color:#c00;">' in markup and "^^^^^^^^^^^^^^^" in markup
    text, _ = box("x = (1,\ny = 2")
    assert text.count("^") == 1  # a syntax error keeps its one caret
