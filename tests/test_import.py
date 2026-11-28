"""What `import cs104` does: checks for the fork, shows the course's warnings, silences others."""

import subprocess
import sys
import warnings

import pytest


def run(code):
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def test_berkeleys_datascience_is_refused():
    code = ("import sys, types\n"
            "sys.modules['datascience'] = types.ModuleType('datascience')\n"
            "import cs104\n")
    returncode, output = run(code)
    assert returncode != 0
    assert ("ImportError: cs104 needs the course's version of datascience, but another one is "
            "installed. Install the course's version, then restart the kernel.") in output


def test_numbers_print_in_numpys_1_13_mode():
    returncode, output = run("import numpy as np, cs104\nprint(np.array([0.1, 2.5]), np.get_printoptions()['legacy'])")
    assert returncode == 0, output
    assert output.strip() == "[ 0.1  2.5] 1.13"


def test_course_warnings_show_and_others_are_silenced():
    code = ("import warnings, cs104\n"
            "from datascience import Table, make_array\n"
            "warnings.warn('from another library', DeprecationWarning)\n"
            "Table().with_columns('name', make_array('Adelie')).where('name', 'adelie')\n")
    returncode, output = run(code)
    assert returncode == 0, output
    assert "another library" not in output
    assert "No row has name 'adelie'. Did you mean 'Adelie'?" in output


def test_a_course_warning_in_a_notebook_is_a_yellow_box(monkeypatch):
    from IPython.core.interactiveshell import InteractiveShell

    import cs104  # noqa: F401
    from cs104.errors import install_warnings

    shell = InteractiveShell.instance()
    monkeypatch.setattr(shell, "kernel", object(), raising=False)  # as in Jupyter
    shown = []
    monkeypatch.setattr("IPython.display.display", lambda data, raw: shown.append(data))
    install_warnings()
    shell.run_cell("from datascience import *\nt = Table().with_columns('name', make_array('Adelie'))")
    with warnings.catch_warnings():
        install_warnings()
        shell.run_cell("t.where('name', 'adelie')")
    assert shown and shown[0]["text/plain"].startswith("No row has name 'adelie'. Did you mean 'Adelie'?")
    assert "#fff8e1" in shown[0]["text/html"] and "----> 1  t.where('name', 'adelie')" in shown[0]["text/plain"]
