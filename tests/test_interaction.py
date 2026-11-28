"""interact and its controls: the arguments they take, and html_interact's pages."""

import os

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest
from datascience import make_array

from cs104 import CheckBox, Choice, Fixed, LibraryError, Slider, html_interact, interact
from cs104.interaction import make_widgets


@pytest.fixture
def shown(monkeypatch):
    """What html_interact displays, as text."""
    pages = []
    import cs104.interaction as interaction

    monkeypatch.setattr(interaction, "display", lambda thing: pages.append(thing.data))
    return pages


# Slider


@pytest.mark.parametrize("args,values", [
    ((0, 10), (0, 10, 1)),
    ((0.0, 1.0), (0.0, 1.0, 0.1)),
    ((0, 10, 2), (0, 10, 2)),
    ((make_array(0, 10),), (0, 10, 1)),  # used to become 1..11
    ((make_array(0, 10, 5),), (0, 10, 5)),
])
def test_slider_takes_two_or_three_numbers_or_an_array(args, values):
    assert Slider(*args)._v == values


@pytest.mark.parametrize("args,message", [
    ((10, 0), "A Slider goes from low to high, so 10 should be less than 0."),
    ((0, 10, 0), "A Slider's step must be more than 0, not 0."),
    (("0", 10), "A Slider's low must be a number, not '0'. Example: Slider(0, 10)."),
    ((0, 10, "1"), "A Slider's step must be a number, not '1'. Example: Slider(0, 10)."),
    ((5,), "(5,) is not a valid range for a Slider."),
])
def test_slider_explains_its_mistakes(args, message):
    with pytest.raises(LibraryError) as error:
        Slider(*args)
    assert str(error.value) == message


def test_choice_needs_a_value():
    with pytest.raises(LibraryError, match=r"A Choice needs at least one value to pick from: Choice\('a', 'b'\)\."):
        Choice()
    assert Choice(make_array("a", "b"))._values() == ["a", "b"]


# interact's arguments


def square(x):
    return x * x


@pytest.mark.parametrize("call,message", [
    (lambda: make_widgets(5, {}), "interact needs a function to rerun, but got 5."),
    (lambda: make_widgets(square, {}), "square needs a control for each of its inputs, and these have none: x."),
    (lambda: make_widgets(square, {"x": Slider(0, 1), "y": Slider(0, 1)}), "square has no input called 'y'. Its inputs are: x."),
    (lambda: make_widgets(square, {"x": 3}), "x=3 isn't a control. Use Slider(low, high), Choice(...), or CheckBox(), or Fixed(3) to keep it the same."),
])
def test_interact_explains_its_mistakes(call, message):
    with pytest.raises(LibraryError) as error:
        call()
    assert str(error.value).startswith(message)


def test_a_parameter_may_be_named_f(shown, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def scaled(f):
        return f * 2

    interact(scaled, f=Slider(0, 3))
    html_interact(scaled, f=Choice(1, 2))
    assert "<pre>4<\\/pre>" in shown[-1]  # inside the page's JSON, where </ is <\/


# html_interact


def test_html_interact_stops_when_the_controls_cannot_shrink(shown, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def nine(a, b, c, d, e, g, h, i, j):
        return a

    boxes = {name: CheckBox() for name in "abcdeghij"}  # 512 settings, more than 256
    html_interact(nine, **boxes)
    assert len(shown) == 1


def test_html_interact_shrinks_a_short_slider_without_dividing_by_zero(shown, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    html_interact(square, max_choices=1, x=Slider(0, 2))
    assert len(shown) == 1


def test_html_interact_shows_what_a_function_prints(shown, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def mult(x, y, z):
        print(x * y * z)

    html_interact(mult, x=Choice(1, 2), y=Choice(3), z=Fixed(5))
    assert "<pre>15\\n<\\/pre>" in shown[-1] and "<pre>None<\\/pre>" not in shown[-1]


def test_html_interact_takes_a_function_that_returns_an_array(shown, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    html_interact(lambda n: np.arange(n), n=Choice(2, 3))
    assert "[0 1 2]" in shown[-1]


def test_html_interact_escapes_values(shown, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    html_interact(lambda word: word, word=Choice("</script>", "<b>"))
    page = shown[-1]
    assert "</script>\\n" not in page.split("<script>")[1].split("</script>")[0]
    assert "&lt;b&gt;" in page


# interact, as thinkai's (decision 38)


def test_interact_without_widgets_draws_the_start(capsys, monkeypatch):
    import cs104.interaction as interaction

    pages = []
    monkeypatch.setattr(interaction, "display", lambda item, display_id=None: pages.append(item))
    seen = []
    interact(lambda n, kind, table: seen.append((n, kind, table)), n=Slider(1, 9), kind=Choice("a", "b"), table=Fixed("t"))
    assert seen == [(5, "a", "t")]
    assert interaction.NO_WIDGETS in capsys.readouterr().out
    assert len(pages) == 1


def test_interact_redraws_one_display_in_place(monkeypatch):
    import ipywidgets
    from datascience import Table
    from IPython.core.interactiveshell import InteractiveShell

    import cs104.interaction as interaction

    shown, updates = [], []

    class Handle:
        def update(self, item):
            updates.append(item)

    InteractiveShell.instance()  # so the function's own displays can be captured

    def fake_display(item, display_id=None):
        shown.append(item)
        return Handle() if display_id else None

    monkeypatch.setattr(interaction, "_widgets_available", lambda: True)
    monkeypatch.setattr(interaction, "display", fake_display)

    def picture(amount, kind, table):
        print(f"amount is {amount}")
        return table.with_columns("kind", make_array(kind))

    table = Table().with_columns("a", make_array(1))
    assert interact(picture, amount=Slider(0, 1, 0.25), kind=Choice("x", "y"), table=Fixed(table)) is None
    controls, first = shown
    assert isinstance(controls, ipywidgets.VBox) and len(controls.children) == 2  # no widget for Fixed
    assert "amount is 0.5" in first.data and "<table" in first.data
    controls.children[1].value = "y"
    assert len(updates) == 1 and "amount is 0.5" in updates[0].data and "<td>y" in updates[0].data


def test_interact_shows_a_chart_once(monkeypatch):
    import matplotlib.pyplot as plt
    from datascience import Table

    import cs104.interaction as interaction

    pages = []
    monkeypatch.setattr(interaction, "_widgets_available", lambda: False)
    monkeypatch.setattr(interaction, "display", lambda item, display_id=None: pages.append(item))

    def chart(n):
        Table().with_columns("x", np.arange(n), "y", np.arange(n)).plot("x")

    interact(chart, n=Slider(2, 10))
    assert plt.get_fignums() == []  # shown in the picture, not again when the cell ends
