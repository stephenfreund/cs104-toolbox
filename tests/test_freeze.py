"""cs104.freeze: CS104's build step for a master notebook, then otter assign."""

import json

import nbformat as nbf
import pytest
import yaml

from cs104 import freeze


def raw(source):
    return {"cell_type": "raw", "metadata": {}, "source": [line + "\n" for line in source.split("\n")]}


def code(source):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": [line + "\n" for line in source.split("\n")]}


def markdown(source):
    return {"cell_type": "markdown", "metadata": {}, "source": [source]}


@pytest.fixture
def master(tmp_path):
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump({"gradescope": {"course_id": "1234"}, "labs": {}}))
    nb = {
        "nbformat": 4, "nbformat_minor": 4,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                     "language_info": {"name": "python"}},
        "cells": [
            raw("# ASSIGNMENT CONFIG\ngenerate:\n    points: 5\n    course_id: $course_id\ntests:\n    files: true"),
            markdown("## Squares"),
            raw("# BQ"),
            markdown("#### Part"),
            raw("# BS"),
            code("x = 2 # SOLUTION"),
            raw("# ES;BT"),
            code("check(x==2)"),
            code("# HIDDEN\n# FAILURE: x should be 2\ncheck(x > 1)"),
            code("# SUBMIT_ONLY\n# SUCCESS: well done\ncheck(x < 3)"),
            raw("# ET;EQ"),
        ],
    }
    path = tmp_path / "master.ipynb"
    path.write_text(json.dumps(nb))
    return config, path, tmp_path / "frozen.ipynb"


def frozen_cells(master):
    config, path, out = master
    freeze.main([str(config), str(path), str(out)])
    return json.loads(out.read_text())["cells"]


def test_the_config_and_shorthand_are_filled_in(master):
    cells = frozen_cells(master)
    assert "course_id: 1234" in "".join(cells[0]["source"])
    sources = ["".join(c["source"]).strip() for c in cells]
    assert "# BEGIN QUESTION\npoints: 5\nname: p1.1" in sources
    assert "# END SOLUTION" in sources and "# BEGIN TESTS" in sources and "# END QUESTION" in sources


def test_test_cells_keep_check_and_give_messages_only_where_written(master):
    tests = ["".join(c["source"]) for c in frozen_cells(master) if "check(" in "".join(c["source"])]
    plain, hidden, submit_only = tests
    assert plain == ('""" # BEGIN TEST CONFIG\nhidden:          False\nsubmit_only:     False\n'
                     '""" # END TEST CONFIG\ncheck(x == 2)\n')  # written check(x==2)
    assert "hidden:          True" in hidden and 'failure_message: "x should be 2"' in hidden
    assert "success_message" not in hidden and hidden.endswith("check(x > 1)\n")
    assert "submit_only:     True" in submit_only and 'success_message: "well done"' in submit_only
    assert "check_str" not in "".join(tests)


def test_otter_assign_reads_what_it_writes(master, tmp_path):
    """The frozen notebook, run and then assigned: the student's tests leave out the hidden and
    submit_only cases."""
    from nbconvert.preprocessors import ExecutePreprocessor

    assign = pytest.importorskip("otter.assign").main

    config, path, out = master
    freeze.main([str(config), str(path), str(out)])
    nb = nbf.read(out, as_version=4)
    # No Gradescope here: otter would want an assignment_id too, and a token.
    nb.cells[0].source = nb.cells[0].source.replace("    course_id: 1234\n", "")
    nb.cells.insert(1, nbf.v4.new_code_cell("from cs104 import *"))
    ExecutePreprocessor(timeout=120, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(tmp_path)}})
    nbf.write(nb, out)
    assign(str(out), str(tmp_path / "dist"), no_run_tests=True, no_pdfs=True)

    def cases(kind):
        env = {}
        exec((tmp_path / "dist" / kind / "tests" / "p1.1.py").read_text(), env)
        return env["test"]["suites"][0]["cases"]

    student, autograder = cases("student"), cases("autograder")
    # Written check(x==2) in the master, the test and its output agree on otter's spelling.
    assert [c["code"] for c in student] == [">>> check(x == 2)\n  ✅ x == 2\n"]
    assert len(autograder) == 3 and autograder[1]["hidden"] and autograder[1]["failure_message"] == "x should be 2"
