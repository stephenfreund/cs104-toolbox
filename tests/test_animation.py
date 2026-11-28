"""animate: its frames, the student's random state, and its mistakes."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest
from datascience import Figure, Table, make_array

from cs104 import LibraryError, animate


@pytest.fixture
def shown(monkeypatch):
    pages = []
    import cs104.animation as animation

    monkeypatch.setattr(animation, "display", lambda thing: pages.append(thing.data))
    return pages


def draw(size):
    Table().with_columns("x", make_array(1, 2, 3), "y", make_array(1, 2, 3) * size).scatter("x")


def frames():
    for size in (1, 2, 3):
        yield {"size": size}


def test_animate_makes_a_player(shown):
    animate(draw, frames(), default_mode="reflect")
    assert len(shown) == 1 and "<script" in shown[0]
    assert plt.get_fignums() == []


def test_the_students_random_state_is_kept(shown):
    np.random.seed(7)
    expected = np.random.random()
    np.random.seed(7)
    animate(draw, frames())
    assert np.random.random() == expected


def test_a_frame_without_a_parameter(shown):
    def bad_frames():
        yield {"size": 1}
        yield {"other": 2}

    with pytest.raises(LibraryError) as error:
        animate(draw, bad_frames())
    assert str(error.value) == "draw needs a value for size in every frame, but frame 2 has none."
    assert plt.get_fignums() == []  # the figure is closed


def test_figure_settings_with_fig():
    with pytest.raises(LibraryError) as error:
        animate(draw, frames(), fig=Figure(1, 1), figsize=(4, 4))
    assert str(error.value) == (
        "animate uses figsize and other Figure settings only when it makes the figure, "
        "so leave them out when you pass fig=.")
    plt.close("all")


def test_gen_can_be_a_generator_function(shown):
    """As the docstring says and the CS104 lectures write it: animate(f, gen), not gen()."""
    animate(draw, frames, default_mode="reflect")
    assert len(shown) == 1 and "<script" in shown[0]
