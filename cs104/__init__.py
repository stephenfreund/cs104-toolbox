import warnings

from .animation import *
from .check import *
from .docs import *
from .exceptions import *
from .export import *
from .inference import *
from .interaction import *
from .maps import *
from .version import __version__

warnings.filterwarnings("ignore")

import numpy as np
np.set_printoptions(formatter={'int': str, 'float': str})
np.set_printoptions(legacy=True) 
