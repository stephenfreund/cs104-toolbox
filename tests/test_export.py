"""grader.export saves the notebook first, and says so whenever it can't."""

import os
import sys
import time
import types

import pytest

from cs104 import export


class FakeNotebook:
    """otter's Notebook, as far as the hook uses it."""

    def __init__(self, path, fails=False):
        self.path, self.fails, self.exported = path, fails, []

    def _resolve_nb_path(self, nb_path):
        return nb_path or self.path

    def export(self, nb_path=None, pdf=True):
        """Export the notebook."""
        if self.fails:
            raise ValueError("no zip today")
        self.exported.append(pdf)


class FakeFrontEnd:
    """ipylab's JupyterFrontEnd: saving touches the file when `saves` is set."""

    saves = True
    ready = []

    def __init__(self):
        self.commands = types.SimpleNamespace(execute=self.execute)

    def execute(self, command):
        assert command == "docmanager:save"
        if FakeFrontEnd.saves:
            time.sleep(0.01)
            os.utime(FakeFrontEnd.path)

    def on_ready(self, callback):
        FakeFrontEnd.ready.append(callback)


@pytest.fixture
def notebook(tmp_path, monkeypatch):
    path = tmp_path / "lab.ipynb"
    path.write_text("{}")
    os.utime(path, (1, 1))  # long ago, so that a save changes it
    FakeFrontEnd.path, FakeFrontEnd.saves, FakeFrontEnd.ready = path, True, []
    monkeypatch.setitem(sys.modules, "ipylab", types.SimpleNamespace(JupyterFrontEnd=FakeFrontEnd))
    for key in [k for k in os.environ if k.startswith("VSCODE_")]:
        monkeypatch.delenv(key)
    monkeypatch.setattr(export, "SAVE_TIMEOUT", 0.5)
    nb = FakeNotebook(str(path))
    nb.export = types.MethodType(export._saving(FakeNotebook.export), nb)
    return nb


def run_when_ready():
    for callback in FakeFrontEnd.ready:
        callback()


def printed(out):
    return "".join(o["text"] for o in out.outputs if o.get("output_type") == "stream")


def test_it_saves_then_exports(notebook):
    out = notebook.export(pdf=False)
    assert printed(out) == "Saving notebook...\n" and notebook.exported == []
    run_when_ready()
    assert notebook.exported == [False]


def test_a_save_that_does_not_finish_exports_nothing(notebook):
    FakeFrontEnd.saves = False
    out = notebook.export()
    run_when_ready()
    assert notebook.exported == []
    assert export.NOT_SAVED in printed(out)


def test_an_error_in_the_export_is_shown(notebook, monkeypatch):
    shown = []
    monkeypatch.setattr(export, "_show_error", lambda: shown.append(sys.exc_info()[1]))
    notebook.fails = True
    notebook.export()
    run_when_ready()
    assert str(shown[0]) == "no zip today"


def test_a_slow_front_end_is_mentioned(notebook, monkeypatch):
    monkeypatch.setattr(export, "SLOW_AFTER", 0.05)
    out = notebook.export()
    time.sleep(0.3)
    assert export.SLOW in printed(out)
    run_when_ready()
    assert notebook.exported == [True]


def test_where_it_cannot_save_it_says_so_and_exports(notebook, monkeypatch, capsys):
    monkeypatch.setenv("VSCODE_PID", "1")
    notebook.export()
    assert capsys.readouterr().out == export.CANNOT_SAVE + "\n"
    assert notebook.exported == [True]


def test_the_hook_keeps_exports_signature_and_docs():
    hooked = export._saving(FakeNotebook.export)
    assert hooked.__doc__ == "Export the notebook." and hooked.__wrapped__ is FakeNotebook.export
