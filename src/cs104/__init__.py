import warnings

from .animation import *
from .checks import check
from .docs import *
from .errors import *
from .export import *
from .inference import *
from .interaction import *
from .maps import *
from .version import __version__

warnings.filterwarnings("ignore")

import numpy as np
np.set_printoptions(formatter={'int': str, 'float': str})
np.set_printoptions(legacy=True) 

# Every error in a notebook is a red box, and check sees each statement's source (decision 28).
from .errors import install_handler as _install_handler

_install_handler()
