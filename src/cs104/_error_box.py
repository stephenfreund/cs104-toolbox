"""The red box a notebook shows for any error: what went wrong, the student's code with the line marked,
and Python's full report folded up underneath."""

import html
import linecache
import re

from cs104.errors import LibraryError, explain_python_error

AROUND = 2  # lines of code shown before and after the one that went wrong
LONGEST = 300  # lines of Python's own report
MONO = "font-family:var(--jp-code-font-family,Menlo,Consolas,monospace);font-size:13px;line-height:1.5;"


# What went wrong


def _said(evalue):
    """An error's own message, or nothing when it can't say."""
    try:
        return str(evalue.msg if isinstance(evalue, SyntaxError) else evalue)
    except Exception:
        return ""


def _messages(etype, evalue):
    """(the kind of error or None, what the box says, Python's own message when the box says it differently)."""
    said = _said(evalue)
    if issubclass(etype, LibraryError):
        return None, said, None
    if issubclass(etype, KeyboardInterrupt):
        return None, "This cell was stopped before it finished.", None
    try:
        explained = explain_python_error(etype, evalue)
    except Exception:
        explained = None
    if explained:
        return None, explained, f"{etype.__name__}: {said}"
    return etype.__name__, said, None


def _clearer(etype, evalue):
    """Jupyter calls an unclosed parenthesis "incomplete input". Python's own reading of the cell says which one."""
    if isinstance(evalue, SyntaxError) and evalue.msg == "incomplete input":
        source = "".join(linecache.getlines(evalue.filename or ""))
        try:
            compile(source, evalue.filename or "", "exec")
        except SyntaxError as better:
            return type(better), better.with_traceback(None)
    return etype, evalue


def _name(etype):
    """A course's error is named by its first public class: a private subclass such as thinkai's
    _NoSuchMethod is shown as ThinkAIError."""
    if issubclass(etype, LibraryError):
        for cls in etype.__mro__:
            if not cls.__name__.startswith("_"):
                return cls.__name__
    return etype.__name__


# Where it went wrong


class _Place:
    """A line of the student's code: which cell (a file name, to Python), and which function in it."""

    def __init__(self, filename, number, name=None, column=None, span=None):
        self.filename = filename
        self.number = number
        self.name = name
        self.column = column  # where a SyntaxError points, counting from 0
        self.span = span  # (start, end) of the part of the line that was running, when known


def _span(tb):
    """The columns of the expression a traceback step was running, when it lies on its own line,
    as Python's own tracebacks underline it; otherwise None."""
    code = tb.tb_frame.f_code
    try:
        line, end_line, start, end = list(code.co_positions())[tb.tb_lasti // 2]
    except Exception:
        return None
    if None in (line, end_line, start, end) or line != end_line or line != tb.tb_lineno:
        return None
    text = linecache.getline(code.co_filename, line).encode()
    # Python counts in bytes of UTF-8; the box counts characters.
    start, end = len(text[:start].decode(errors="ignore")), len(text[:end].decode(errors="ignore"))
    return (start, end) if end > start else None


def _steps(tb):
    """The student's lines that Python was running. Cells, and functions made in them, run in __main__."""
    found = []
    while tb is not None:
        code = tb.tb_frame.f_code
        if tb.tb_frame.f_globals.get("__name__") == "__main__" and linecache.getline(code.co_filename, tb.tb_lineno).strip():
            found.append(_Place(code.co_filename, tb.tb_lineno, None if code.co_name.startswith("<") else code.co_name,
                                span=_span(tb)))
        tb = tb.tb_next
    return found


def _places(etype, evalue, tb):
    """The line of the cell that ran, and the line inside the student's function that it led to, if it did."""
    if etype.__name__ == "UsageError":
        return []  # a mistake in a % command, which isn't Python
    steps = _steps(tb)
    if not steps and isinstance(evalue, SyntaxError) and evalue.lineno and evalue.filename:
        # Python couldn't read the cell, so nothing ran.
        return [_Place(evalue.filename, evalue.lineno, column=(evalue.offset or 0) - 1)]
    return steps[:1] + steps[-1:] if len(steps) > 1 else steps


class _Panel:
    """Some lines of one cell, with the ones that matter marked: (line number, source, marked) for each."""

    def __init__(self, places, caption):
        self.caption = caption
        self.column = places[0].column
        self.spans = {place.number: place.span for place in places if place.span}
        marked = [place.number for place in places]
        source = [line.rstrip("\n") for line in linecache.getlines(places[0].filename)]
        first, last = max(1, min(marked) - AROUND), min(len(source), max(marked) + AROUND)
        while first < min(marked) and not source[first - 1].strip():
            first += 1
        while last > max(marked) and not source[last - 1].strip():
            last -= 1
        self.lines = [(n, source[n - 1], n in marked) for n in range(first, last + 1)]


def _panels(places):
    """One panel of code for each cell involved, or for each end of a long cell."""
    if not places:
        return []
    first, last = places[0], places[-1]
    caption = f"Line {first.number} of your cell"
    if len(places) == 1:
        return [_Panel(places, "")]  # one piece of code needs no caption; the arrow marks the line
    inside = f", inside {last.name}" if last.name else ""
    if first.filename != last.filename:
        maker = f"the cell that makes {last.name}" if last.name else "an earlier cell"
        return [_Panel([first], caption), _Panel([last], f"Line {last.number} of {maker}")]
    if abs(first.number - last.number) <= 2 * AROUND:
        return [_Panel(places, f"{caption}, then line {last.number}{inside}")]
    return [_Panel([first], caption), _Panel([last], f"Line {last.number} of your cell{inside}")]


# Drawing it


def _colored(source):
    """Lines of code as HTML, colored as in a cell."""
    try:
        from pygments import highlight
        from pygments.formatters import HtmlFormatter
        from pygments.lexers import PythonLexer

        return highlight("\n".join(source), PythonLexer(stripnl=False, ensurenl=False),
                         HtmlFormatter(noclasses=True, nowrap=True)).split("\n")[: len(source)]
    except Exception:
        return [html.escape(line) for line in source]


def _code_html(panel):
    lines = panel.lines
    width = len(str(lines[-1][0]))
    rows = []
    for (number, source, here), shown in zip(lines, _colored([source for _, source, _ in lines])):
        # The line that went wrong is styled as the others, with only a red arrow beside it (and a
        # red caret under a syntax error).
        arrow = '<span style="color:#c00;">➤</span>' if here else " "
        gutter = f"  {number:>{width}}  "
        rows.append(f'<div style="padding:0 10px;"><span style="color:#999;user-select:none;">{arrow}{gutter[1:]}'
                    f'</span>{shown or " "}</div>')
        under = _underline(panel, number, source) if here else None
        if under:
            rows.append(f'<div style="padding:0 10px;color:#c00;">{" " * len(gutter)}{under}</div>')
    caption = (f'<div style="margin-top:10px;color:#777;font-size:12px;">{html.escape(panel.caption)}</div>'
               if panel.caption else "")
    return (caption +
            f'<div style="margin-top:{3 if panel.caption else 10}px;padding:5px 0;background:#fff;border:1px solid #f0d0d0;border-radius:4px;'
            f'{MONO}white-space:pre;overflow-x:auto;">{"".join(rows)}</div>')


def _underline(panel, number, source):
    """What goes under a marked line: a caret where a syntax error points, or ^^^^ under the part
    that was running when the error happened; None when neither is known."""
    if panel.column is not None and 0 <= panel.column <= len(source):
        return " " * panel.column + "^"
    span = panel.spans.get(number)
    if span and span[1] <= len(source):
        return " " * span[0] + "^" * (span[1] - span[0])
    return None


def _code_text(panel):
    rows = [f"{panel.caption}:"] if panel.caption else []
    width = len(str(panel.lines[-1][0]))
    for number, source, here in panel.lines:
        rows.append(f"{'---->' if here else '     '} {number:>{width}}  {source}".rstrip())
        under = _underline(panel, number, source) if here else None
        if under:
            rows.append(" " * (8 + width) + under)
    return "\n".join(rows)


_hidden = set()  # packages whose steps Full Details leaves out


def hide_frames(*packages):
    """Leave the steps inside these packages out of Full Details. A course package whose students
    never see the libraries under it, such as thinkai, hides them; CS104 hides nothing."""
    _hidden.update(packages)


def _shown(tb):
    """The traceback without the steps inside hidden packages; the first step always stays."""
    if not _hidden or tb is None:
        return tb
    steps = []
    while tb is not None:
        package = (tb.tb_frame.f_globals.get("__name__") or "").split(".")[0]
        if not steps or package not in _hidden:
            steps.append(tb)
        tb = tb.tb_next
    import types

    shown = None
    for step in reversed(steps):
        shown = types.TracebackType(shown, step.tb_frame, step.tb_lasti, step.tb_lineno)
    return shown


def _full_details(shell, etype, evalue, tb):
    """Python's own report, with every step it took, as HTML that keeps its colors."""
    tb = _shown(tb)
    if isinstance(evalue, SyntaxError) and not _steps(tb):
        lines = shell.SyntaxTB.structured_traceback(etype, evalue, [])
    else:
        lines = shell.InteractiveTB.structured_traceback(etype, evalue, tb)
    report = shell.InteractiveTB.stb2text(lines).split("\n")
    if len(report) > LONGEST:
        # A function that calls itself forever has thousands of lines, nearly all the same.
        left_out = len(report) - LONGEST
        report[LONGEST // 2: -(LONGEST // 2)] = ["", f"... {left_out} lines left out ...", ""]
    text = "\n".join(report)
    try:
        from ansi2html import Ansi2HTMLConverter

        # inline, because Jupyter drops <style> from a notebook it doesn't trust yet.
        colored = Ansi2HTMLConverter(inline=True, dark_bg=False).convert(text, full=False)
        return colored.replace("background-color: #aa5500", "background-color: #fdeab8")
    except ImportError:
        return html.escape(re.sub(r"\x1b\[[0-9;]*m", "", text))


def show_error(shell, etype, evalue, tb):
    """Display the box."""
    from IPython.display import display

    etype, evalue = _clearer(etype, evalue)
    kind, message, original = _messages(etype, evalue)
    try:
        panels = _panels(_places(etype, evalue, tb))
        code_text = [_code_text(panel) for panel in panels]
        code_html = [_code_html(panel) for panel in panels]
    except Exception:
        code_text, code_html = [], []  # the message matters more than the code
    try:
        details = _full_details(shell, etype, evalue, tb)
    except Exception:
        details = None
    try:
        from cs104.docs import doc_link

        link = doc_link(tb, _said(evalue))
    except Exception:
        link = None  # the message matters more than the link

    # A course's error is headed by its own name: LibraryError, or a course's subclass of it.
    label = kind or ("" if issubclass(etype, KeyboardInterrupt) else _name(etype))
    heading = ": ".join(part for part in (label, message) if part)
    more = [f"More about {link[0]}: {link[1]}"] if link else []
    text = "\n\n".join([heading] + ([f"(Python's own message: {original})"] if original else []) + more + code_text)

    parts = ['<div style="font-size:14px;line-height:1.45;white-space:pre-wrap;">'
             + (f'<span style="color:#b00020;font-weight:bold;{MONO}font-size:14px;">{html.escape(kind)}'
                f'{":" if message else ""}</span> ' if kind else "")
             + f'<strong>{html.escape(message)}</strong></div>']
    if original:
        parts.append('<div style="margin-top:4px;font-size:12px;color:#777;">Python\'s own message: '
                     f'<span style="{MONO}font-size:12px;">{html.escape(original)}</span></div>')
    if link:
        name, url = (html.escape(part) for part in link)
        parts.append(f'<div style="margin-top:4px;font-size:13px;">More about {name}: '
                     f'<a href="{url}" target="_blank">{url}</a></div>')
    parts += code_html
    if details:
        parts.append(
            '<details style="margin-top:8px;"><summary style="cursor:pointer;font-size:12px;color:#777;">'
            'Full Details</summary>'
            '<pre style="margin:6px 0 0;padding:8px 10px;background:#fff;border:1px solid #f0d0d0;border-radius:4px;'
            f'color:#333;{MONO}font-size:12px;white-space:pre;overflow:auto;max-height:420px;">{details}</pre></details>')
    markup = ('<div style="background:#fdecec;color:#222;border:1px solid #f3c6c6;border-left:4px solid #c62828;'
              'border-radius:4px;padding:10px 14px;">' + "".join(parts) + "</div>")
    display({"text/plain": text, "text/html": markup}, raw=True)


# The yellow box: a course warning (decision 41)


def show_warning(message, filename, lineno):
    """Display a course warning as a yellow box: the message, and the student's line marked."""
    from IPython.display import display

    message = str(message)
    try:
        panels = _panels([_Place(filename, lineno)]) if linecache.getline(filename, lineno).strip() else []
        code_text = [_code_text(panel) for panel in panels]
        code_html = [_code_html(panel) for panel in panels]
    except Exception:
        code_text, code_html = [], []
    text = "\n\n".join([message] + code_text)
    markup = ('<div style="background:#fff8e1;color:#222;border:1px solid #f3dfa2;border-left:4px solid #f9a825;'
              'border-radius:4px;padding:10px 14px;">'
              f'<div style="font-size:14px;line-height:1.45;white-space:pre-wrap;"><strong>{html.escape(message)}</strong></div>'
              + "".join(code_html).replace("#fff0f0", "#fff3cd").replace("#d33", "#f9a825").replace("#f0d0d0", "#f3dfa2")
              + "</div>")
    display({"text/plain": text, "text/html": markup}, raw=True)
