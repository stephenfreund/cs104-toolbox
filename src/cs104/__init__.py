"""Course tools for CSCI 104 at Williams College."""

import datascience as _datascience

# cs104 is built on the course's fork of datascience (decision 19), which marks itself.
if getattr(_datascience, "__fork__", None) != "cs104":
    raise ImportError(
        "cs104 needs the course's version of datascience, but another one is installed. "
        "Install the course's version, then restart the kernel."
    )

from .animation import *
from .checks import check
from .docs import *
from .errors import *
from .export import *
from .inference import *
from .interaction import *
from .maps import *
from .version import __version__

# Numbers print as in the current materials: the datascience fork sets numpy's legacy 1.13 mode
# (decision 39).

# The course's own warnings show, as yellow boxes in a notebook, and other libraries' are
# silenced (decisions 17, 41); every error in a notebook is a red box, and check sees each
# statement's source (decision 28).
from .errors import install_handler as _install_handler, install_warnings as _install_warnings

_install_warnings()
_install_handler()
