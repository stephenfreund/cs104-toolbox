"""
Rewrite the old check helpers, which cs104 no longer has (decision 27), as chained comparisons
that grade exactly as before:

    x == approx(a)                      ->  a - t <= x <= a + t,  t = 1e-5 + 1e-5·|a|
    x == approx(a, plus_or_minus=d)     ->  a - t <= x <= a + t,  t = d + 1e-5·|a|
    x in between(a, b)                  ->  a <= x < b
    x in between_or_equal(a, b)         ->  a <= x <= b

The old approx was np.isclose(x, a, atol=d), whose relative tolerance adds 1e-5·|a|. The bounds
are written as short decimals inside that tolerance, keeping at least nine tenths of it.

Usage: python tools/migrate_checks.py [--dry-run] notebook.ipynb ...
It changes code cells only, and only these comparisons; it prints each change, and lists any use
it can't rewrite (an argument that isn't a number) for a person to fix.
"""

import ast
import json
import math
import re
import sys
from decimal import Decimal

HELPERS = ("approx", "between", "between_or_equal")
KEEP = 0.9  # the share of the old tolerance kept on each side


class CantRewrite(Exception):
    pass


def _number(node):
    """The value of a number written in the code, such as 0.5, -3, or 1/98."""
    allowed = (ast.Expression, ast.Constant, ast.BinOp, ast.UnaryOp, ast.operator, ast.unaryop)
    if not all(isinstance(n, allowed) for n in ast.walk(ast.Expression(node))):
        raise CantRewrite(f"{ast.unparse(node)} isn't a number")
    value = eval(compile(ast.Expression(node), "<number>", "eval"))
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CantRewrite(f"{ast.unparse(node)} isn't a number")
    return value


def _written(value):
    """A number as the code should show it: no exponent, no trailing zeros."""
    text = format(Decimal(repr(float(value))) if not isinstance(value, int) else Decimal(value), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text if text not in ("-0", "") else "0"


def bounds(a, plus_or_minus=1e-5):
    """Short decimals (low, high) inside a ± t, t = plus_or_minus + 1e-5·|a|, keeping 9/10 of t."""
    t = plus_or_minus + 1e-5 * abs(a)
    for places in range(-15, 25):  # coarsest first, so the first that fits is the shortest
        scale = Decimal(10) ** places
        edge = t * (1 - 1e-6)  # just inside, so float rounding can't put a bound outside
        low = math.ceil(Decimal(repr(a - edge)) * scale) / scale
        high = math.floor(Decimal(repr(a + edge)) * scale) / scale
        if low <= Decimal(repr(a - KEEP * t)) and high >= Decimal(repr(a + KEEP * t)):
            return _written(low), _written(high)
    raise CantRewrite(f"no short bounds for approx({a}, {plus_or_minus})")


def _helper(node):
    """The helper a call makes (approx, between, ...), or None."""
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in HELPERS:
        return node.func.id
    return None


def _replacement(compare, source):
    """The chained comparison for one `x == approx(...)` or `x in between(...)`, or None."""
    if len(compare.ops) != 1:
        return None
    op, left, right = compare.ops[0], compare.left, compare.comparators[0]
    if isinstance(op, ast.Eq) and _helper(left) == "approx" and not _helper(right):
        left, right = right, left  # approx(a) == x
    kind = _helper(right)
    if kind is None:
        return None
    x = ast.get_source_segment(source, left)
    if kind == "approx" and isinstance(op, ast.Eq):
        if len(right.args) not in (1, 2) or any(k.arg != "plus_or_minus" for k in right.keywords):
            raise CantRewrite(f"approx with arguments {ast.unparse(right)}")
        a = _number(right.args[0])
        given = right.args[1:] + [k.value for k in right.keywords]
        low, high = bounds(a, _number(given[0]) if given else 1e-5)
        return f"{low} <= {x} <= {high}"
    if kind in ("between", "between_or_equal") and isinstance(op, ast.In):
        if len(right.args) != 2 or right.keywords:
            raise CantRewrite(f"{kind} with arguments {ast.unparse(right)}")
        low, high = (ast.get_source_segment(source, arg) for arg in right.args)
        for arg in right.args:
            _number(arg)
        return f"{low} <= {x} {'<' if kind == 'between' else '<='} {high}"
    raise CantRewrite(f"{ast.get_source_segment(source, compare)} uses {kind} in an unexpected way")


def _offsets(source):
    starts, total = [], 0
    for line in source.splitlines(keepends=True):
        starts.append(total)
        total += len(line)
    starts.append(total)
    return starts


def rewrite_cell(source):
    """(the cell's new source, [(old, new)], [problems])."""
    if not re.search(r"(?<![.\w])(approx|between|between_or_equal)\(", source):
        return source, [], []
    # A line of IPython (%, !) isn't Python: blank it so the rest parses, keeping the offsets.
    parsable = "\n".join(" " * len(line) if line.lstrip().startswith(("%", "!")) else line for line in source.split("\n"))
    try:
        tree = ast.parse(parsable)
    except SyntaxError as error:
        return source, [], [f"not Python ({error.msg}), so not rewritten"]
    starts = _offsets(source)
    edits, changes, problems = [], [], []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare):
            continue
        try:
            new = _replacement(node, parsable)
        except CantRewrite as problem:
            problems.append(str(problem))
            continue
        if new is not None:
            begin = starts[node.lineno - 1] + node.col_offset
            end = starts[node.end_lineno - 1] + node.end_col_offset
            edits.append((begin, end, new))
            changes.append((source[begin:end], new))
    for begin, end, new in sorted(edits, reverse=True):
        source = source[:begin] + new + source[end:]
    for name in HELPERS:
        if re.search(rf"(?<![.\w]){name}\(", source) and not any(name in p for p in problems):
            problems.append(f"{name}(...) left where it isn't one comparison")
    return source, changes, problems


def migrate(path, dry_run=False):
    """Rewrite one notebook; returns (changes, problems)."""
    with open(path) as f:
        notebook = json.load(f)
    all_changes, all_problems = [], []
    for cell in notebook["cells"]:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"]) if isinstance(cell["source"], list) else cell["source"]
        new, changes, problems = rewrite_cell(source)
        all_changes += changes
        all_problems += problems
        if changes:
            cell["source"] = new.splitlines(keepends=True) if isinstance(cell["source"], list) else new
    if all_changes and not dry_run:
        with open(path, "w") as f:
            json.dump(notebook, f, indent=1, ensure_ascii=False)
            f.write("\n")
    return all_changes, all_problems


def main(argv):
    dry_run = "--dry-run" in argv
    total, trouble = 0, 0
    for path in [a for a in argv if a != "--dry-run"]:
        changes, problems = migrate(path, dry_run)
        total += len(changes)
        trouble += len(problems)
        for old, new in changes:
            print(f"{path}: {old}  ->  {new}")
        for problem in problems:
            print(f"{path}: NOT REWRITTEN: {problem}")
    print(f"{total} rewritten, {trouble} to fix by hand{' (dry run)' if dry_run else ''}")
    return 1 if trouble else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
