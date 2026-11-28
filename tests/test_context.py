"""Where the code is running."""

from cs104.context import in_jupyter


def test_not_in_jupyter_outside_ipython():
    assert in_jupyter() is False


def test_in_jupyter_in_a_kernel(monkeypatch):
    import IPython

    class ZMQInteractiveShell:
        pass

    monkeypatch.setattr(IPython, "get_ipython", lambda: ZMQInteractiveShell())
    assert in_jupyter() is True


def test_not_in_jupyter_in_a_terminal(monkeypatch):
    import IPython

    class TerminalInteractiveShell:
        pass

    monkeypatch.setattr(IPython, "get_ipython", lambda: TerminalInteractiveShell())
    assert in_jupyter() is False
