"""Where the code is running."""

__all__ = []

import os


def in_jupyter() -> bool:
    """Whether we're running in a Jupyter notebook (or Colab, or Databricks), not a terminal."""
    try:
        from IPython import get_ipython
    except ImportError:
        return False
    ipython = get_ipython()
    if ipython is None:
        return False
    return (
        "google.colab" in str(ipython.__class__)
        or bool(os.getenv("DATABRICKS_RUNTIME_VERSION"))
        or ipython.__class__.__name__ == "ZMQInteractiveShell"
    )
