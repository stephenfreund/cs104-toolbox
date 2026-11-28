"""The course's errors, Python's errors in plain words, and how both appear in a notebook.

LibraryError and LibraryWarning come from the datascience fork (decision 12): cs104 re-exports
them and adds the red box (_error_box.py). Python's own errors for a call with the wrong values
are translated here for any function, the student's own and the libraries' (decision 29); a
course package adds its own names and translations with add_signatures and add_explanations.
"""

import inspect
import os
import re
import sys

from datascience.errors import LibraryError, LibraryWarning, set_mistakes

__all__ = ["LibraryError", "LibraryWarning", "set_mistakes"]

# Set by the test runs of solved notebooks: a failed check is an error, and errors reach the
# kernel as real errors so that the run fails.
STRICT_CHECKS = "CS104_STRICT_CHECKS"

_signature_sources = []  # functions (owner, name) -> how to call it, or None
_explanations = []  # functions (etype, evalue) -> a message, or None


def add_signatures(source):
    """Let a course package say how its functions are called: source(owner, name) returns text
    such as 'score(table)', or None for a name it doesn't know. Tried before cs104's own lookup."""
    if source not in _signature_sources:
        _signature_sources.insert(0, source)


def add_explanations(explain):
    """Let a course package explain more of Python's errors: explain(etype, evalue) returns a
    message, or None to leave the error to cs104. Tried before cs104's own translations."""
    if explain not in _explanations:
        _explanations.insert(0, explain)


def _usage(function, name, method):
    """How to call a function, such as 'with_columns(*labels_and_values)', or None."""
    try:
        parameters = list(inspect.signature(function).parameters.values())
    except (TypeError, ValueError):
        return None
    if method or inspect.isclass(function):
        parameters = [p for p in parameters if p.name != "self"]
    if any(p.kind is p.VAR_POSITIONAL for p in parameters):
        # Values in pairs, such as with_columns('a', [1, 2], 'b', [3, 4]): its docstring's example
        # shows them better than *labels_and_values would.
        example = re.search(rf"Example: (?:\w+\.)?({name}\(.*\))", function.__doc__ or "")
        if example:
            return example.group(1)
    listed = ", ".join(str(p).replace("Ellipsis", "...") for p in parameters if p.kind is not p.VAR_KEYWORD)
    return f"{name}({listed})"


def _student_names():
    """The names the student's notebook has defined, or imported."""
    try:
        from IPython import get_ipython

        shell = get_ipython()
        if shell is not None:
            return shell.user_ns
    except ImportError:
        pass
    return vars(sys.modules["__main__"])


def _signature(owner, name):
    """How to call the function or method Python named in an error, or None."""
    for source in _signature_sources:
        found = source(owner, name)
        if found:
            return found
    names = _student_names()
    if owner is None:
        # The student's own name first, then what the course libraries export.
        import datascience

        import cs104

        for space in (names, vars(cs104), vars(datascience)):
            thing = space.get(name)
            if callable(thing):
                return _usage(thing, name, method=False)
        return None
    from datascience import Table

    classes = [Table] + [c for c in names.values() if inspect.isclass(c) and c.__name__ == owner]
    for cls in classes:
        if cls.__name__ != owner:
            continue
        member = inspect.getattr_static(cls, name, None)
        if callable(member):
            return _usage(member, name, method=True)
    return None


def explain_python_error(etype, evalue):
    """A message in plain words for a few of Python's errors, or None."""
    for explain in _explanations:
        message = explain(etype, evalue)
        if message:
            return message
    message = str(evalue)
    if issubclass(etype, TypeError):
        called = re.match(r"(?:(\w+)\.)?(\w+)\(\) (takes|missing|got)\b(.*)", message)
        if called:
            owner, name, kind, rest = called.groups()
            if name == "__init__":
                # Making an object of a class: Slider(0, 10, 1, 2).
                owner, name = None, owner
            usage = _signature(owner, name)
            if usage is None:
                return None
            if kind == "takes":
                numbers = re.findall(r"\d+", rest)
                method = owner is not None or "__init__" in message
                given = int(numbers[-1]) - (1 if method else 0) if numbers else None
                was = f"was given {given} value{'s' if given != 1 else ''}, which is too many" if given is not None else "was given too many values"
                return f"{name} {was}. Call it like this: {usage}."
            if kind == "missing":
                needed = ", ".join(re.findall(r"'(\w+)'", rest))
                return f"{name} also needs: {needed}. Call it like this: {usage}."
            option = re.search(r"unexpected keyword argument '(\w+)'", rest)
            if option and name == "check":
                return (f"To compare two values, use two equals signs: check({option.group(1)} == ...). "
                        f"One equals sign gives a name a value.")
            if option:
                return f"{name} has no option called {option.group(1)}=. Call it like this: {usage}."
        if "not compatible with" in message or "flexible type" in message or "did not contain a loop" in message:
            if "<U" in message or "flexible type" in message or "str" in message:
                return (
                    "That column holds text, so it can't be averaged, added, or compared with a "
                    "number. Check which column you chose, and whether its values are in quotes."
                )
    return None


def _in_notebook(shell):
    """Whether a shell can show HTML: a Jupyter kernel, not a terminal."""
    return hasattr(shell, "kernel")


def install_warnings():
    """Show the course's own warnings, and silence every other library's (decision 17).

    In a notebook, a course warning is a yellow box (decision 41); elsewhere it is its message.
    """
    import warnings

    warnings.filterwarnings("ignore")
    warnings.filterwarnings("always", category=LibraryWarning)
    if getattr(warnings.showwarning, "_cs104", False):
        return
    original = warnings.showwarning

    def showwarning(message, category, filename, lineno, file=None, line=None):
        if issubclass(category, LibraryWarning):
            try:
                from IPython import get_ipython

                shell = get_ipython()
                if shell is not None and _in_notebook(shell):
                    from cs104._error_box import show_warning

                    show_warning(message, filename, lineno)
                    return
            except Exception:
                pass
        original(message, category, filename, lineno, file, line)

    showwarning._cs104 = True
    warnings.showwarning = showwarning


def install_handler(shell=None):
    """Show every error in a notebook as a red box (decision 28), and give check its statements.

    A terminal gets a box only for a course's own errors. Installing again replaces the handler.
    """
    if shell is None:
        try:
            from IPython import get_ipython
        except ImportError:
            return
        shell = get_ipython()
    if shell is None:
        return
    from cs104 import checks
    from cs104._error_box import show_error

    def handler(shell, etype, evalue, tb, tb_offset=None):
        # For Python's own tools, such as %debug, which look here for the last error.
        sys.last_type, sys.last_value, sys.last_traceback = etype, evalue, tb
        try:
            if issubclass(etype, LibraryError) or _in_notebook(shell):
                show_error(shell, etype, evalue, tb)
                return
        except Exception:
            pass
        # A terminal can't fold anything away, so Python's own report is all there is.
        shell.showtraceback((etype, evalue, tb), tb_offset)

    # check works on the syntax tree, so that it sees each statement's source.
    checks.install(shell)

    # In the test runs of solved notebooks, errors must reach the kernel as real errors so that
    # the run fails. A custom handler displays an error without marking the cell as failed.
    if os.environ.get(STRICT_CHECKS):
        shell.set_custom_exc((), None)
        return

    # IPython keeps one handler. KeyboardInterrupt, the stop button, isn't an Exception.
    shell.set_custom_exc((Exception, KeyboardInterrupt), handler)
