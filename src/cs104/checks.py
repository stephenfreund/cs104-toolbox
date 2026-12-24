"""check: lets students test their own work as they go.

In a notebook, CheckSource (an IPython syntax-tree transformer, installed beside the error handler in
errors.py) rewrites check(x > 0.5) so that check receives the source text of each statement and
evaluates it here, which is how it can say why a statement isn't True. Where a call can't be
rewritten (a script, a test, the cell that imports cs104), check receives values instead, and only
reads the statements' source and the values of the names in them.

In a == b, values that differ only by rounding are equal (_equal).

Moved from thinkai (decision 4), with the wording approved in docs/phase3-messages.md.
"""

import ast
import builtins
import inspect
import linecache
import math
import operator
import os
import re
import sys

import numpy as np

from datascience import Table
from datascience import errors as _errors

from cs104.errors import STRICT_CHECKS, LibraryError, explain_python_error

Row = Table.Row

MARKS = {True: "✅", False: "❌", None: "– "}  # the dash is padded to an emoji's width
INDENT = " " * 8
WIDTH = 72  # the longest a value is shown


def _NeedsComparison(message):
    """A statement that isn't a comparison at all, which is not the same as one that isn't True.

    It is raised in the course's own error class (datascience.errors.set_mistakes), marked so that
    a statement's other errors aren't mistaken for it."""
    error = _errors._error(message)
    error.needs_comparison = True
    return error


def _needs_comparison(error):
    return isinstance(error, LibraryError) and getattr(error, "needs_comparison", False)


class _NotAnAnswer(Exception):
    """A call that gives neither True nor False, such as a function that forgets its return. Only its
    own statement fails. `lines` say why."""

    def __init__(self, lines):
        super().__init__()
        self.lines = lines


# Values in plain words


def _number(value):
    """A number with its unneeded decimals left off."""
    if isinstance(value, float) and math.isfinite(value) and value != 0:
        shown = round(value, max(2, 5 - math.floor(math.log10(abs(value)))))
        return repr(shown)
    return repr(value)


def _show(value, full=False):
    """One line about a value: Tables, Rows, and functions described, arrays shortened, the rest as Python writes it."""
    if isinstance(value, np.generic):
        value = value.item()
    if value is ...:
        return "..."
    if isinstance(value, Table):
        return f"a Table with {_count(value.num_rows, 'row')} and {_count(value.num_columns, 'column')}"
    if isinstance(value, Row):
        return f"a Row with {_count(len(value), 'column')}"
    if isinstance(value, (int, float)):
        return repr(value) if full else _number(value)
    if isinstance(value, np.ndarray):
        if value.ndim != 1:
            return "an array of " + " by ".join(str(size) for size in value.shape) + " values"
        first = [_show(v, full) for v in value[:5]]
        more = ", ..." if len(value) > 5 else ""
        return f"an array of {_count(len(value), 'value')}" + (f": {', '.join(first)}{more}" if first else "")
    if isinstance(value, type):
        return f"the class {value.__name__}"
    if _is_function(value):
        return f"the function {_function_name(value)}"
    if type(value) in (list, tuple):
        inside = ", ".join(_show(v, full) for v in value[:50])
        text = f"[{inside}]" if type(value) is list else f"({inside}{',' if len(value) == 1 else ''})"
    else:
        text = " ".join(repr(value).split()) if not isinstance(value, str) else repr(value)
        if not isinstance(value, str) and re.match(r"<.* at 0x[0-9a-fA-F]+>$", text):
            text = f"a value of type {type(value).__name__.lstrip('_')}"  # Python's own wording is only an address
    return text if full or len(text) <= WIDTH else text[: WIDTH - 4] + " ..."


def _is_function(value):
    return inspect.isroutine(value) or isinstance(value, np.ufunc)


def _function_name(value):
    name = getattr(value, "__name__", "")
    return name if name.isidentifier() else "without a name"


def _pair(value, expected):
    """Both values as text, written out in full when the short forms would look the same."""
    short = _show(value), _show(expected)
    return short if short[0] != short[1] else (_show(value, full=True), _show(expected, full=True))


def _count(number, thing):
    return f"{number} {thing}{'' if number == 1 else 's'}"


def _is_number(value):
    return isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(value, bool)


# Rounding


def _decimals(value):
    """How many decimals a number is written with."""
    text = repr(float(value))
    return 0 if "e" in text or "n" in text else len(text.split(".")[1].rstrip("0"))


def _same_rounded(value, expected):
    """Whether the number with fewer decimals is the other one, rounded, or they differ only as
    0.1 + 0.2 and 0.3 do. Whole numbers are never a rounding of each other."""
    if isinstance(value, (int, np.integer)) and isinstance(expected, (int, np.integer)):
        return bool(value == expected)
    # The absolute tolerance is for an answer of 0, such as 0.1 + 0.2 - 0.3.
    if math.isclose(value, expected, rel_tol=1e-9, abs_tol=1e-15):
        return True
    places = min(_decimals(value), _decimals(expected))
    return places >= 2 and round(float(value), places) == round(float(expected), places)


def _equal(value, expected):
    """Whether two values are equal, allowing for rounding in numbers and in sequences of them."""
    if _is_sequence(value) and _is_sequence(expected):
        same_type = type(value) is type(expected) or isinstance(value, np.ndarray) or isinstance(expected, np.ndarray)
        return same_type and len(value) == len(expected) and all(_equal(a, b) for a, b in zip(value, expected))
    if _is_number(value) and _is_number(expected) and math.isfinite(value) and math.isfinite(expected):
        return _same_rounded(value, expected)
    return bool(np.all(_compare(ast.Eq, value, expected)))


def _is_sequence(value):
    return isinstance(value, (list, tuple)) or (isinstance(value, np.ndarray) and value.ndim == 1)


# Near misses


def _text_note(value, expected):
    if value == expected:
        return None
    no_spaces = "".join(value.split()), "".join(expected.split())
    if value.lower() == expected.lower():
        return "These differ only in capital letters."
    if no_spaces[0] == no_spaces[1]:
        return "These differ only in spaces."
    if no_spaces[0].lower() == no_spaces[1].lower():
        return "These differ only in capital letters and spaces."
    return None


def _note(value, expected):
    """What a recognized near miss is, for two values that should be equal; otherwise None."""
    if _is_sequence(value) and _is_sequence(expected) and len(value) == len(expected):
        notes = {_note(a, b) for a, b in zip(value, expected) if not _equal(a, b)}
        return notes.pop() if len(notes) == 1 else None
    if isinstance(value, str) and isinstance(expected, str):
        return _text_note(value, expected)
    if (isinstance(value, str) and _is_number(expected)) or (_is_number(value) and isinstance(expected, str)):
        return "One is text and the other is a number."
    if _is_number(value) and _is_number(expected) and math.isfinite(value) and math.isfinite(expected):
        proportion = 0 < expected < 1 or (expected == 1 and isinstance(value, float))
        if proportion and value > 1 and math.isclose(value / 100, expected, rel_tol=0.02):
            return "This looks like a percentage, but it should be a proportion, between 0 and 1."
    return None


def _note_in(value, container):
    """A near miss for a value that should be in a container."""
    if isinstance(container, str):
        return _text_note(value, container) or (
            "These differ only in capital letters." if value.lower() in container.lower() else None)
    if isinstance(container, (list, tuple, set, np.ndarray)):
        for item in container:
            if note := _note(item, value):
                return note
    return None


# Comparisons

OPERATORS = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Gt: operator.gt, ast.GtE: operator.ge,
    ast.Lt: operator.lt, ast.LtE: operator.le, ast.Is: operator.is_, ast.IsNot: operator.is_not,
    ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b,
}
WORDS = {
    ast.Eq: "", ast.NotEq: "not be", ast.Gt: "more than", ast.GtE: "at least", ast.Lt: "less than",
    ast.LtE: "at most", ast.Is: "", ast.IsNot: "not be", ast.In: "contain", ast.NotIn: "not contain",
}
# The same comparison, read from the other side.
TURNED = {ast.Gt: ast.Lt, ast.GtE: ast.LtE, ast.Lt: ast.Gt, ast.LtE: ast.GtE}


def _should(op):
    words = WORDS[op]
    if op in (ast.NotEq, ast.IsNot, ast.In, ast.NotIn):
        return f"it should {words}"
    return f"it should be {words}".rstrip()


def _compare(op, left, right):
    if op in (ast.Eq, ast.NotEq) and isinstance(left, np.ndarray) and isinstance(right, np.ndarray):
        if left.shape != right.shape:
            # Python would stretch one value to match, and could pass.
            return op is ast.NotEq
    return OPERATORS[op](left, right)


def _holds(answer):
    """Whether one link of a chain such as 0 <= x <= 1 holds: for an array, at every item."""
    if isinstance(answer, np.ndarray):
        return bool(answer.all())
    return bool(answer)


def _true_or_false(value, text, node=None, wanted=True):
    """Whether a statement's value is True, insisting that it is True, False, or an array of them."""
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, np.ndarray) and value.dtype == bool:
        return bool(value.all())
    if isinstance(node, ast.Call):
        advice = ("Make sure the function returns True or False." if value is None else
                  "Compare it with something, or make sure the function returns True or False.")
        raise _NotAnAnswer([(text, "is", _show(value)), ("it should be", "", str(wanted)), advice])
    is_name = isinstance(node, (ast.Name, ast.Attribute))
    call = f" To use its answer, call it with parentheses, such as {text}()." if is_name and _is_function(value) else ""
    raise _NeedsComparison(
        f"check needs a comparison, which is True or False, such as check(x > 0.5). "
        f"{text} is {_show(value)}, which is neither.{call}")


# Statements


def _text(node, source):
    """A piece of source on one line, or Python's own spelling of it when the source isn't there."""
    segment = ast.get_source_segment(source, node) if source else None
    if segment:
        segment = " ".join(line.strip() for line in segment.splitlines())
        try:
            if ast.dump(ast.parse(segment, mode="eval").body) == ast.dump(node):
                return segment
        except (SyntaxError, ValueError):
            pass
    return ast.unparse(node)


def _names(node):
    """The names in a piece of code, in order, leaving out any that a comprehension makes."""
    found = [n for n in ast.walk(node) if isinstance(n, ast.Name)]
    made = {n.id for n in found if not isinstance(n.ctx, ast.Load)}
    found.sort(key=lambda n: (n.lineno, n.col_offset))
    return [name for name in dict.fromkeys(n.id for n in found) if name not in made]


def _still_blank(node, namespace):
    """The reason when a statement depends on a ... that hasn't been replaced; otherwise None."""
    for name in _names(node):
        if namespace.get(name) is ...:
            return f"{name} is still ... : replace the ... in your answer"
    # x != ... is how a test asks that x was filled in: that ... is the comparison, not a blank.
    compared = {id(side) for n in ast.walk(node) if isinstance(n, ast.Compare)
                for op, side in zip(n.ops, n.comparators) if isinstance(op, (ast.NotEq, ast.IsNot))}
    compared |= {id(n.left) for n in ast.walk(node) if isinstance(n, ast.Compare)
                 and isinstance(n.ops[0], (ast.NotEq, ast.IsNot))}
    if any(isinstance(n, ast.Constant) and n.value is ... and id(n) not in compared for n in ast.walk(node)):
        return "it still has ... : replace the ... in your answer"
    return None


def _stopped(node, error):
    """The reason when a statement stopped with an error."""
    missing = getattr(error, "name", None)
    if isinstance(error, NameError) and missing in _names(node):
        return f"{missing} isn't defined yet: run the cell that makes it"
    message = None if isinstance(error, LibraryError) else explain_python_error(type(error), error)
    message = " ".join(str(message or error).split()) or type(error).__name__
    return f"it stopped with an error: {message}"


class _Judge:
    """Evaluates one statement, each piece of it once, and collects the lines that say why it isn't True.

    Lines are plain text, or (label, "is" or "", value) for the ones that line up."""

    def __init__(self, source, namespace):
        self.source = source
        self.namespace = namespace

    def value(self, node):
        return eval(compile(ast.Expression(node), "<check>", "eval"), self.namespace)

    def judge(self, node):
        """(whether it's True, the lines that say why not)."""
        blank = _still_blank(node, self.namespace)
        if blank:
            return False, [blank]
        try:
            return self.look(node)
        except _NotAnAnswer as answer:
            return False, answer.lines
        except Exception as error:
            if _needs_comparison(error):
                raise
            return False, [_stopped(node, error)]

    def look(self, node):
        """What judge does, for a statement that might stop with an error."""
        if isinstance(node, ast.BoolOp):
            return self.every(node) if isinstance(node.op, ast.And) else self.either(node)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return self.opposite(node)
        if isinstance(node, ast.Compare):
            return self.comparison(node)
        if isinstance(node, ast.Call):
            return self.call(node)
        return self.plain(node, self.value(node))

    def every(self, node):
        """a and b: each part gets its own line."""
        lines, passed = [], True
        for part in node.values:
            if not passed:
                lines.append(f"{MARKS[None]} {_text(part, self.source)}    (not reached)")
                continue
            passed, why = self.judge(part)
            lines.append(f"{MARKS[passed]} {_text(part, self.source)}")
            lines += [INDENT[2:] + line for line in _aligned(why)]
        return passed, lines

    def either(self, node):
        """a or b."""
        for part in node.values:
            if self.look(part)[0]:
                return True, []
        how_many = "neither part" if len(node.values) == 2 else f"none of the {len(node.values)} parts"
        return False, [f"{how_many} is True"] + self.names_in(node)

    def opposite(self, node):
        """not a."""
        inner = node.operand
        value = self.value(inner)
        if isinstance(value, np.ndarray):
            value = bool(value)
        if value is ...:
            return False, [f"{_text(inner, self.source)} is still ... : replace the ... in your answer"]
        if not _true_or_false(value, _text(inner, self.source), inner, wanted=False):
            return True, []
        return False, [f"{_text(inner, self.source)} is True, and it should be False"] + self.names_in(inner)

    def call(self, node):
        """A function that answers True or False. np.all(a == b) and np.allclose(a, b) explain their insides."""
        name = ast.unparse(node.func)
        simple = not node.keywords and not any(isinstance(a, ast.Starred) for a in node.args)
        if simple and name in ("all", "np.all") and len(node.args) == 1 and isinstance(node.args[0], ast.Compare):
            function = self.value(node.func)
            if function is np.all or function is builtins.all:
                return self.comparison(node.args[0], function)
        if simple and name == "np.allclose" and len(node.args) == 2 and self.value(node.func) is np.allclose:
            left, right = self.value(node.args[0]), self.value(node.args[1])
            return self.two_values(np.allclose(left, right), np.isclose(left, right), ast.Eq,
                                   node.args[0], left, right)
        return self.plain(node, self.value(node))

    def plain(self, node, value):
        """Anything that's True or False with nothing to compare."""
        text = _text(node, self.source)
        if value is ...:
            return False, [f"{text} is still ... : replace the ... in your answer"]
        if _true_or_false(value, text, node):
            return True, []
        if isinstance(value, np.ndarray) and value.ndim == 1:
            return False, [_false_values(value)] + self.names_in(node)
        return False, [(text, "is", "False"), ("it should be", "", "True")] + self.names_in(node, shown=node)

    def comparison(self, node, everything=None):
        """a == b, 0 <= x <= 1, and the rest. `everything` is the all or np.all around it."""
        sides = [node.left, *node.comparators]
        values = [self.value(side) for side in sides]
        ops = [type(op) for op in node.ops]
        if len(ops) == 2 and all(op in TURNED for op in ops):
            return self.between(node, sides, values, ops)
        if len(ops) > 1:
            for position, op in enumerate(ops):
                left, right = values[position: position + 2]
                if not _holds(_compare(op, left, right)) and not (op is ast.Eq and _equal(left, right)):
                    return self.two_sides(False, False, op, sides[position: position + 2], (left, right))
            return True, []
        try:
            answer = _compare(ops[0], *values)
        except TypeError:
            note = _note(*values)
            if note is None:
                raise
            answer = False  # text against a number, which Python won't compare
        passed = _true_or_false(answer if everything is None else everything(answer), _text(node, self.source))
        return self.two_sides(passed, answer, ops[0], sides, values)

    def two_sides(self, passed, answer, op, sides, values):
        """Which side is the student's: the container for `in`, unless it's written out; otherwise the side with names."""
        (left, right), (left_value, right_value) = sides, values
        if op in (ast.In, ast.NotIn) and _names(left) and not _names(right):
            return (True, []) if passed else (False, self.one_of(op, left, left_value, right_value))
        turn = op in (ast.In, ast.NotIn) or (not _names(left) and _names(right))
        if turn:
            return self.two_values(passed, answer, TURNED.get(op, op), right, right_value, left_value)
        return self.two_values(passed, answer, op, left, left_value, right_value)

    def one_of(self, op, side, value, choices):
        """grade in ('right', 'wrong'): the choices are written out, so the student's side is the value."""
        should = "it should be in" if op is ast.In else "it should not be in"
        note = _note_in(value, choices) if op is ast.In and isinstance(value, str) else None
        lines = [(_text(side, self.source), "is", _show(value)), (should, "", _show(choices))]
        return lines + self.names_in(side, shown=side) + ([note] if note else [])

    def two_values(self, passed, answer, op, side, value, expected):
        """What the student has against what it should be."""
        if passed or (op is ast.Eq and _equal(value, expected)):
            return True, []
        text = _text(side, self.source)
        if value is ...:
            return False, [f"{text} is still ... : replace the ... in your answer"]
        if op is ast.Eq and isinstance(answer, np.ndarray) and _is_sequence(value) and _is_sequence(expected):
            answer = np.array([_equal(a, b) for a, b in zip(value, expected)])  # count only the real differences
        note = None
        if op is ast.Eq:
            note = _note(value, expected)
        elif op is ast.In and isinstance(expected, str):
            note = _note_in(expected, value)
        elif op in TURNED and isinstance(value, str) != isinstance(expected, str):
            note = _note(value, expected)
        lines = _arrays(answer, op, text, value, expected)
        if lines is None:
            has, should = _pair(value, expected) if op is ast.Eq else (_show(value), _show(expected))
            lines = [(text, "is", has), (_should(op), "", should)]
        return False, lines + self.names_in(side, shown=side) + ([note] if note else [])

    def between(self, node, sides, values, ops):
        """0 <= x <= 1, and 0 < x < 1, in either direction."""
        low_answer, high_answer = _compare(ops[0], *values[:2]), _compare(ops[1], *values[1:])
        if _holds(low_answer) and _holds(high_answer):
            return True, []
        low_op, high_op = TURNED[ops[0]], ops[1]  # both about the one in the middle
        (low, value, high), middle = values, sides[1]
        if ops[0] in (ast.Gt, ast.GtE):
            low, high, low_op, high_op = high, low, high_op, low_op
        if (low_op, high_op) == (ast.GtE, ast.LtE):
            should = ("it should be between", "", f"{_show(low)} and {_show(high)}")
        else:
            should = ("it should be", "", f"{WORDS[low_op]} {_show(low)} and {WORDS[high_op]} {_show(high)}")
        text = _text(middle, self.source)
        fits = np.logical_and(low_answer, high_answer)
        if isinstance(value, np.ndarray) and value.ndim == 1 and isinstance(fits, np.ndarray) and fits.shape == value.shape:
            # An array: which of its values are outside, as for a == b with arrays.
            wrong = np.flatnonzero(~fits)
            what = "value doesn't fit" if len(fits) == 1 else "values don't fit"
            lines = [f"{len(wrong)} of {len(fits)} {what}; the first is item {wrong[0]}: {_show(value[wrong[0]])}", should]
            return False, lines + self.names_in(middle, shown=middle)
        lines = [(text, "is", _show(value)), should] + self.names_in(middle, shown=middle)
        numbers = all(_is_number(v) for v in (low, value, high))
        if numbers and 1 < value <= 100 and 0 <= low < high <= 1 and (low > 0 or high == 1):
            if low <= value / 100 <= high:
                lines.append("This looks like a percentage, but it should be a proportion, between 0 and 1.")
        return False, lines

    def names_in(self, node, shown=None):
        """A line for each name in a piece of code, leaving out functions and whatever is already shown."""
        lines = []
        for name in _names(node):
            if name not in self.namespace or (isinstance(shown, ast.Name) and shown.id == name):
                continue
            value = self.namespace[name]
            if not (inspect.isroutine(value) or inspect.isclass(value) or inspect.ismodule(value)
                    or isinstance(value, np.ufunc)):
                lines.append((name, "is", _show(value)))
        return lines


def _false_values(answer):
    wrong = np.flatnonzero(~answer)
    return f"{len(wrong)} of {len(answer)} values {'is' if len(wrong) == 1 else 'are'} False; the first is item {wrong[0]}"


def _arrays(answer, op, text, value, expected):
    """The lines for arrays, and for lists too long to read; None for anything else."""
    if op is ast.Eq and _is_sequence(value) and _is_sequence(expected):
        if len(value) != len(expected) and (isinstance(value, np.ndarray) or len(_show(value, full=True)) > WIDTH):
            return [f"{text} has {_count(len(value), 'value')}; it should have {len(expected)}"]
        if len(value) == len(expected) and not isinstance(answer, np.ndarray):
            long = max(len(_show(value, full=True)), len(_show(expected, full=True))) > WIDTH
            if long and type(value) is type(expected):
                answer = np.array([_equal(a, b) for a, b in zip(value, expected)])
    if not isinstance(answer, np.ndarray) or answer.ndim != 1:
        return None
    wrong = np.flatnonzero(~answer)
    first = wrong[0]
    has = value[first] if _is_sequence(value) else value
    should = expected[first] if _is_sequence(expected) else expected
    has, should = _pair(has, should) if op is ast.Eq else (_show(has), _show(should))
    if op is ast.Eq:
        what = "value differs" if len(answer) == 1 else "values differ"
    else:
        what = "value doesn't fit" if len(answer) == 1 else "values don't fit"
    wanted = _should(op).removeprefix("it ")
    return [f"{len(wrong)} of {len(answer)} {what}; the first is item {first}: {has}, {wanted} {should}"]


def _aligned(lines):
    """The lines under a failing statement, with the values lined up."""
    width = max((len(line[0]) for line in lines if isinstance(line, tuple)), default=0)
    return [line if isinstance(line, str) else f"{line[0]:{width}}  {line[1]:2}   {line[2]}" for line in lines]


# Where the statements come from


def _is_quoted(node):
    return isinstance(node, ast.JoinedStr) or (isinstance(node, ast.Constant) and isinstance(node.value, str))


def _remove_quotes(text):
    return _NeedsComparison(
        f"Remove the quotes: write check(x > 0.5), not check('x > 0.5'). "
        f"Text in quotes isn't compared with anything. Here the quotes are around {text}.")


def _makes_check(node):
    """Whether a piece of code gives the name check another meaning."""
    if isinstance(node, ast.Name):
        return node.id == "check" and not isinstance(node.ctx, ast.Load)
    if isinstance(node, ast.alias):
        return "check" in (node.name, node.asname)
    if isinstance(node, ast.arg):
        return node.arg == "check"
    return isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == "check"


class CheckSource(ast.NodeTransformer):
    """Rewrites check(x > 0.5, hint='...') as check.statements('x > 0.5', hint='...')."""

    def __init__(self, shell):
        self.shell = shell
        self.source = ""

    def remember(self, lines):
        """An input transformer that changes nothing: it keeps the cell's text for the rewrite."""
        self.source = "".join(lines)
        return lines

    def visit(self, node):
        # IPython gives the whole cell. The calls are ours only if check is cs104's (or a copy a
        # course package made with copy_of_check) and stays so.
        if isinstance(node, ast.Module):
            if not any(self.shell.user_ns.get("check") is ours for ours in _ours):
                return node
            if any(_makes_check(inner) for inner in ast.walk(node)):
                return node
        return super().visit(node)

    def visit_Call(self, node):
        self.generic_visit(node)
        if not (isinstance(node.func, ast.Name) and node.func.id == "check"):
            return node
        if any(isinstance(a, ast.Starred) for a in node.args) or any(k.arg != "hint" for k in node.keywords):
            return node
        node.func = ast.copy_location(ast.Attribute(node.func, "statements", ast.Load()), node.func)
        node.args = [ast.copy_location(ast.Constant(_text(a, self.source)), a) for a in node.args]
        return node


class _Rewrite(CheckSource):
    """CheckSource for a piece of code that isn't a notebook cell, such as a graded test."""

    def __init__(self, source):
        self.source = source
        self.changed = False

    def visit(self, node):
        return ast.NodeTransformer.visit(self, node)

    def visit_Call(self, node):
        before = node.func
        node = super().visit_Call(node)
        self.changed = self.changed or node.func is not before
        return node


def _rewrite(source):
    """
    Code as a notebook runs it: each check(statement) becomes check.statements('statement'), so
    that check evaluates its statements itself. A grader that runs tests outside the notebook,
    such as otter's doctests, calls this as check.rewrite, so that a test such as
    check(len(numbers) == 3) says to replace the ... rather than showing Python's TypeError.
    Code that isn't Python, or that gives check another meaning, is returned as it is.
    """
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return source
    if any(_makes_check(node) for node in ast.walk(tree)):
        return source
    rewrite = _Rewrite(source)
    tree = rewrite.visit(tree)
    return ast.unparse(tree) + "\n" if rewrite.changed else source


def install(shell):
    """Give a notebook's check its source. Installing twice leaves one transformer."""
    for step in [t for t in shell.ast_transformers if type(t).__name__ == "CheckSource"]:
        shell.ast_transformers.remove(step)
    shell.input_transformers_post[:] = [
        step for step in shell.input_transformers_post if type(getattr(step, "__self__", None)).__name__ != "CheckSource"
    ]
    transformer = CheckSource(shell)
    shell.ast_transformers.append(transformer)
    shell.input_transformers_post.append(transformer.remember)


def _arguments(frame):
    """The source of the statements in the check(...) call a frame is running: (nodes, text), or (None, '')."""
    code = frame.f_code
    source = "".join(linecache.getlines(code.co_filename, frame.f_globals))
    try:
        calls = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Call)]
    except (SyntaxError, ValueError):
        return None, ""
    if hasattr(code, "co_positions"):
        line, end_line, column, end_column = list(code.co_positions())[frame.f_lasti // 2]
        calls = [n for n in calls if (n.lineno, n.end_lineno, n.col_offset, n.end_col_offset)
                 == (line, end_line, column, end_column)]
    else:  # Python 3.10 knows only the line
        calls = [n for n in calls if n.lineno <= frame.f_lineno <= n.end_lineno
                 and ast.unparse(n.func).split(".")[-1] == "check"]
    if len(calls) != 1 or any(isinstance(a, ast.Starred) for a in calls[0].args):
        return None, ""
    return calls[0].args, source


def _namespace(frame):
    """The names a statement can use, with a function's own names first."""
    if frame.f_locals is frame.f_globals:
        return frame.f_globals
    return {**frame.f_globals, **frame.f_locals}


# check


def _report(judged, hint):
    """Print every statement, marked, with the reasons under each one that isn't True."""
    if not judged:
        raise _NeedsComparison("check needs a comparison to test, such as check(x > 0.5).")
    failed = [text for text, passed, _ in judged if not passed]
    if failed:
        print(f"Not yet: {len(judged) - len(failed)} of {_count(len(judged), 'check')} passed.\n")
    for text, passed, lines in judged:
        print(f"  {MARKS[passed]} {text}")
        for line in _aligned(lines):
            print(INDENT + line)
    if failed and hint:
        print(f"\nHint: {hint}")
    if failed and os.environ.get(STRICT_CHECKS):
        raise _errors._error(f"A check failed: {failed[0]}")


def _check_source(*statements, hint=None):
    """What a rewritten check calls: each statement is source text, evaluated here."""
    namespace = _namespace(sys._getframe(1))
    nodes = [ast.parse(text, mode="eval").body for text in statements]
    for text, node in zip(statements, nodes):
        if _is_quoted(node):
            raise _remove_quotes(text)
    _report([(text, *_Judge(text, namespace).judge(node)) for text, node in zip(statements, nodes)], hint)


def check(*statements, hint=None):
    """Test your answer. Each statement is a comparison that should be True.

    Parameters: one or more statements; hint, what to try if a statement isn't True yet.
    Example: check(0 <= x <= 1, x > 0.5, hint='x is a proportion.')
    """
    frame = sys._getframe(1)
    namespace = _namespace(frame)
    nodes, source = _arguments(frame)
    if nodes is None or len(nodes) != len(statements):
        nodes = [None] * len(statements)
    for value, node in zip(statements, nodes):
        if isinstance(value, str) and (node is None or _is_quoted(node)):
            raise _remove_quotes(repr(value))
    judged = []
    for position, (value, node) in enumerate(zip(statements, nodes)):
        text = f"statement {position + 1}" if node is None else _text(node, source)
        judge = _Judge(source, namespace)
        blank = None if node is None else _still_blank(node, namespace)
        if value is ... and not blank:
            blank = f"{text} is still ... : replace the ... in your answer"
        try:
            passed = not blank and _true_or_false(value, text, node)
        except _NotAnAnswer as answer:
            judged.append((text, False, answer.lines))
            continue
        if blank:
            judged.append((text, False, [blank]))
        elif passed:
            judged.append((text, True, []))
        else:
            lines = [_false_values(value)] if isinstance(value, np.ndarray) and value.ndim == 1 else []
            judged.append((text, False, lines + (judge.names_in(node) if node is not None else [])))
    _report(judged, hint)


check.statements = _check_source
check.rewrite = _rewrite


_ours = [check]  # check, and the copies a course package makes


def copy_of_check(module, doc):
    """check under a course package's own name: the same code, with that package's module and
    docstring, so that the package's students see only its names (thinkai's rule). It reads its
    caller's statements just as check does, and a notebook rewrites its calls just the same."""
    import types

    copy = types.FunctionType(check.__code__, check.__globals__, "check", check.__defaults__, check.__closure__)
    copy.__kwdefaults__ = check.__kwdefaults__
    copy.__module__, copy.__doc__, copy.__qualname__ = module, doc, "check"
    copy.statements = _check_source
    copy.rewrite = _rewrite
    _ours.append(copy)
    return copy
