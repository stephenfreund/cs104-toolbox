"""
Ties library functions to their entries in the course's documentation, so that the red error box
can link to the page about the function that went wrong (decision 35).

Most of the datascience and numpy functions the course uses are listed here. If there are others,
use the `@doc_tag` decorator to connect a function to its documentation tag. Nothing is wrapped:
the box finds the function in the error's traceback, or for a function written in C (len, np.sqrt)
by the name in Python's message.
"""

__all__ = []

import builtins
import inspect
import re
import numpy as np
import datascience

# The URL of the docs page -- use the indirect on github to avoid
# being dependent on where the local pages are installed...

# The url except for the last bit
_root = "https://cs104williams.github.io/assets/"

# The main doc page -- this is separate so we can override it with tags
#  for special pages like the inference page.
_path = "python-library-ref.html"

# All of the library functions we want to link to the docs.
_libs_to_wrap = [
    (
        builtins,
        ["abs", "all", "any", "len", "max", "min", "pow", "round", "sorted", "sum"],
    ),
    (
        np,
        [
            "max",
            "min",
            "sum",
            "abs",
            "round",
            "mean",
            "average",
            "diff",
            "sqrt",
            "arange",
            "count_nonzero",
            "append",
            "percentile",
            "std",
        ],
    ),
    (
        datascience.Table,
        [
            ("__init__", "Table"),
            ("read_table", "read_table", True),
            "with_columns",
            "column",
            "select",
            "drop",
            "relabeled",
            "show",
            "sort",
            "where",
            "take",
            "take_clean",
            "take_messy",
            "scatter",
            "plot",
            "barh",
            "hist",
            "bin",
            "apply",
            "group",
            "pivot",
            "join",
            "sample",
            "row",
        ],
    ),
    (datascience, ["make_array", "percentile", "sample_proportions", "minimize"]),
    (
        datascience.Plot,
        [
            "dot",
            "square",
            "interval",
            "line",
            ("set_title", "set-labels"),
            ("set_ylabel", "set-labels"),
            ("set_xlabel", "set-labels"),
            ("set_ylim", "set-limits"),
            ("set_xlim", "set-limits"),
        ],
    ),
    (np.random, ["choice"]),
]


def _url(path=None, tag=None):
    """Build a URL out of the root, the path, and a function's tag"""
    if path == None:
        path = _path
    if tag != None:
        return _root + path + "#" + tag
    else:
        return _root + path


_by_code = {}  # a function's code object -> (its name, its documentation URL)
_by_name = {}  # a function's name -> its documentation URL, for functions written in C


def _register(func, name, tag=None, path=None):
    url = _url(path=path, tag=tag if tag is not None else name)
    code = getattr(inspect.unwrap(func), "__code__", None)
    if code is not None:
        _by_code[code] = (name, url)
    _by_name.setdefault(name, url)


def doc_tag(tag=None, path=None):
    """
    A function decorator that ties a function to the given tag on the documentation page. The
    function itself is unchanged.
    """

    def decorator_tag(func):
        _register(func, func.__name__, tag, path)
        return func

    return decorator_tag


_showing = {"links": True}


def show_links(on):
    """Whether the red error box links to the course's documentation. A course package whose
    students use other documentation, such as thinkai, turns the links off."""
    _showing["links"] = bool(on)


def doc_link(tb, message):
    """(function name, documentation URL) for the library function an error happened in, or None.

    That is the first listed function the student's code called on its way to the error, or else a
    function written in C that Python's message names, such as len() or sqrt().
    """
    if not _showing["links"]:
        return None
    frames = []
    while tb is not None:
        frames.append(tb.tb_frame)
        tb = tb.tb_next
    students = [i for i, frame in enumerate(frames) if frame.f_globals.get("__name__") == "__main__"]
    for frame in frames[students[-1] + 1 if students else 0:]:
        if frame.f_code in _by_code:
            return _by_code[frame.f_code]
    for name in re.findall(r"\b(\w+)\(\)", message):
        if name in _by_name:
            return name, _by_name[name]
    return None


for module, fn_names in _libs_to_wrap:
    for entry in fn_names:
        if type(entry) == str:
            fn_name, tag = entry, entry  # tag is same as function name
        else:
            fn_name, tag = entry[0], entry[1]  # tag is different than function name
        function = module.__dict__[fn_name]
        function = getattr(function, "__func__", function)  # a static or class method
        _register(function, "Table" if fn_name == "__init__" else fn_name, tag)
