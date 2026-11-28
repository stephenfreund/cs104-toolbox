"""
Save the notebook before otter exports it, so that the zip has the student's latest work, including
the outputs that the written questions are graded from.

In JupyterLab, grader.export() asks the front end to save (through ipylab), waits until the
notebook's file has changed, and then exports. Where the notebook can't be saved automatically, or
the save doesn't finish, the student is told what to do; nothing fails quietly.

Basic idea here:
https://stackoverflow.com/questions/66880698/how-to-cause-jupyter-lab-to-save-notebook-programmatically
"""

__all__ = []

import functools
import os
import sys
import threading
import time

from .context import in_jupyter

# The wording approved in decision 37.
CANNOT_SAVE = (
    "This notebook can't be saved automatically here, so save it now (File > Save) and run this "
    "cell again: the zip holds the last saved version."
)
NOT_SAVED = (
    "The notebook didn't finish saving, so nothing was exported. Save it with File > Save, then "
    "run this cell again."
)
SLOW = "Saving is taking a while. If nothing happens, save with File > Save, then run this cell again."

SAVE_TIMEOUT = 30  # seconds to wait for the saved file
SLOW_AFTER = 15  # seconds before saying that the front end hasn't answered


def _in_jupyterlab():
    """Whether the notebook runs in JupyterLab (or Notebook 7), whose front end ipylab drives.
    VS Code and Colab run notebooks without it."""
    if "google.colab" in sys.modules or any(key.startswith("VSCODE_") for key in os.environ):
        return False
    try:
        import ipylab  # noqa: F401
        import ipywidgets  # noqa: F401
    except ImportError:
        return False
    return True


def _wait_for_save(path, before, timeout):
    """Whether the file at path changes, after its modification time `before`, within timeout seconds."""
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        try:
            if os.path.getmtime(path) > before and os.path.getsize(path) > 0:
                return True
        except OSError:
            pass  # in the middle of being written
        time.sleep(0.2)
    return False


def _show_error():
    """Show the error being handled as the red box, in the export's output."""
    from IPython import get_ipython

    from cs104._error_box import show_error

    etype, evalue, tb = sys.exc_info()
    show_error(get_ipython(), etype, evalue, tb)


def _saving(export):
    """otter's Notebook.export, saving the notebook first."""

    @functools.wraps(export)
    def saving_export(self, nb_path=None, *args, **kwargs):
        if not _in_jupyterlab():
            print(CANNOT_SAVE)
            return export(self, nb_path, *args, **kwargs)

        from ipylab import JupyterFrontEnd
        from ipywidgets import Output

        path = self._resolve_nb_path(nb_path)
        out = Output()
        out.append_stdout("Saving notebook...\n")
        app = JupyterFrontEnd()

        # The save can start only when this cell has finished and the front end answers.
        started = threading.Event()

        def slow():
            if not started.is_set():
                out.append_stdout(SLOW + "\n")

        timer = threading.Timer(SLOW_AFTER, slow)
        timer.daemon = True
        timer.start()

        def save_then_export():
            started.set()
            timer.cancel()
            with out:
                try:
                    before = os.path.getmtime(path)
                    app.commands.execute("docmanager:save")
                    if not _wait_for_save(path, before, SAVE_TIMEOUT):
                        out.append_stdout(NOT_SAVED + "\n")
                        return
                    out.append_stdout("Exporting notebook...\n")
                    export(self, nb_path, *args, **kwargs)  # otter's own output goes to out
                except Exception:
                    _show_error()

        app.on_ready(save_then_export)
        return out

    saving_export._cs104_saves = True
    return saving_export


def install():
    """Make otter's export save the notebook first, in a notebook that has otter."""
    if not in_jupyter():
        return
    try:
        import otter
    except ImportError:
        return  # nothing to export with
    if not getattr(otter.Notebook.export, "_cs104_saves", False):
        otter.Notebook.export = _saving(otter.Notebook.export)


install()
