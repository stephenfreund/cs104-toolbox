"""The cs104 package installs, imports, and carries its data files."""

import importlib.resources


def test_imports_the_course_names():
    import cs104

    names = {}
    exec("from cs104 import *", names)
    for name in ("check", "interact", "Slider", "Choice", "CheckBox", "Fixed"):
        assert name in names, name
    assert cs104.__version__


def test_ships_its_map_data():
    data = importlib.resources.files("cs104") / "data"
    assert {"hopkins-forest.json", "us-states.json", "world-countries.json"} <= {p.name for p in data.iterdir()}
