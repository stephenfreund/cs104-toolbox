"""
Objects for creating interactive visualizations.

The key function is `interact`, which is modeled after the underlying
matplotlib function.  The `interact` function takes a function, and then
a list of keyword arges matching the parameter names for the function
to Control objects, each of which describes how the user may adjust
each parameter to the given function.
"""

__all__ = [
    "interact",
    "Fixed",
    "CheckBox",
    "Slider",
    "Choice",
    "html_interact",
]

import contextlib
import functools
import html
import io
from numbers import Integral, Real
import os
import json
import textwrap
from IPython.display import display, HTML
import ipywidgets
import numpy as np
import itertools
import matplotlib.pyplot as plt
from datascience import Table, Plot, Figure
from abc import ABC, abstractmethod


from datascience import errors as _errors

from .docs import doc_tag
import inspect

counter = 0

_style = """
    <style>
    .interact-inline {
        display: flex; /* Aligns children (label, slider, readout) in a row */
        align-items: center; /* Centers the items vertically */
        font-family: var(--jp-ui-font-family);
    }

    .interact-label {
        width: 120px;
        overflow: hidden; /* Prevents the text from spilling out */
        text-overflow: ellipsis; /* Adds ellipses if the text overflows */
        white-space: nowrap; /* Keeps the text on a single line */
        text-align: right;
        margin-right: 10px;            
    }

    .interact-readout {
        width: 100px;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        padding-left: 20px;
    }

    .interact-select {
        width: 200px;
        text-overflow: ellipsis;
    }

    .interact-output {
        margin-top: 10px;
        background-color: white !important;
    }
    </style>
    """


def _new_uid():
    """A new id for a control's HTML elements."""
    global counter
    counter += 1
    return f"i_{counter}"


class Control(ABC):
    def __init__(self):
        self._uid = _new_uid()

    def __str__(self):
        return str(self._v)

    @abstractmethod
    def _html(self, name):
        pass

    @abstractmethod
    def _script(self, name):
        pass

    @abstractmethod
    def _input_var(self, name):
        pass

    @abstractmethod
    def _values(self):
        pass

    @abstractmethod
    def _downsample(self):
        """Use fewer values, about half as many. Returns whether there are fewer now."""

    @abstractmethod
    def _format(self, v):
        pass


class Fixed(Control):
    """
    A paramater with a fixed value.
    """

    def __init__(self, value=None):
        super().__init__()
        self._value = value
        self._v = ipywidgets.interaction.fixed(value)

    def _html(self, name):
        return ""

    def _script(self):
        return ""

    def _input_var(self):
        return None

    def _values(self):
        return [self._value]

    def _downsample(self):
        return False

    def _format(self, v):
        return None


class CheckBox(Control):
    """
    An adjustable boolean parameter.  This parameter is
    displayed as a check box.
    """

    def __init__(self, initial=True):
        """
        initial is the beginning value for the parameter.
        The default is True.
        """
        super().__init__()
        self._v = initial

    def _html(self, name):
        uid = self._uid
        return f"""\
            <div class="interact-inline">
                <label class="interact-label" style=""></label>
                <label class="widget-label-basic">
                    <input type="checkbox" id="checkbox_{uid}" {'checked' if self._v else ''}>
                    <span title="{name}">{name}</span>
                </label>
            </div>
            """

    def _script(self):
        uid = self._uid
        return f"""
                var _checkbox_{uid} = document.getElementById('checkbox_{uid}');
                function {uid}_value() {{ return _checkbox_{uid}.checked; }}
                """

    def _input_var(self):
        return f"_checkbox_{self._uid}"

    def _values(self):
        return [True, False]

    def _downsample(self):
        return False

    def _format(self, v):
        return "true" if v else "false"


class Slider(Control):
    """
    An adjustable numerical parameter.  This parameter is
    displayed as a slider.
    """

    @doc_tag("interact")
    def __init__(self, *args):
        """
        The initializer takes two or three parameters.  The first two
        are the lo and hi values for the range.  The optional third is
        the step size.

        Alternatively, pass in an array of two or three values with the
        same meaning as above.
        """
        super().__init__()
        if len(args) == 1 and np.shape(args[0]) in ((2,), (3,)):
            args = args[0]  # an array of the two or three values
        args = tuple(v.item() if isinstance(v, np.generic) else v for v in args)
        if len(args) not in (2, 3):
            raise _errors._error(f"{args} is not a valid range for a Slider.", ValueError)
        for name, value in zip(("low", "high", "step"), args):
            if not isinstance(value, Real) or isinstance(value, bool):
                raise _errors._error(
                    f"A Slider's {name} must be a number, not {value!r}. Example: Slider(0, 10).", TypeError)
        low, high = args[:2]
        if low >= high:
            raise _errors._error(
                f"A Slider goes from low to high, so {low} should be less than {high}.", ValueError)
        if len(args) == 2:
            if all(isinstance(_, Integral) for _ in args):
                args += (1,)  # default step of 1 -- see ipywidgets code
            else:
                args += (0.1,)  # default step of 0.1
        if args[2] <= 0:
            raise _errors._error(f"A Slider's step must be more than 0, not {args[2]}.", ValueError)

        self._v = args

    def _html(self, name):
        uid = self._uid
        params = f'min="{self._v[0]}" max="{self._v[1]}" step="{self._v[2]}"'

        return f"""\
            <div class="interact-inline">
                <label class="interact-label">{name}</label>
                <div>
                    <input type="range" id="slider_{uid}" {params}>
                </div>
                <div class="interact-readout" id="sliderValue_{uid}"></div>
            </div>
        """

    def _script(self):
        uid = self._uid
        return f"""\
            var _slider_{uid} = document.getElementById('slider_{uid}');
            function {uid}_value() {{ return Number(_slider_{uid}.value).toFixed(6); }}

            var _sliderValue_{uid} = document.getElementById('sliderValue_{uid}');
            _sliderValue_{uid}.textContent = _slider_{uid}.value;

            _slider_{uid}.addEventListener("input", function() {{
                _sliderValue_{uid}.textContent = this.value;
            }})
        """

    def _input_var(self):
        return f"_slider_{self._uid}"

    def _values(self):
        start, stop, step = self._v
        values = np.arange(start, stop + step, step)
        if values[-1] > stop:
            values = values[:-1]
        return values

    def _downsample(self):
        start, end, step = self._v
        # About half as many points, keeping both ends; a Slider keeps at least two.
        new_num_points = len(self._values()) // 2
        if new_num_points < 2:
            return False
        new_step = (end - start) / (new_num_points - 1)
        if isinstance(step, int):
            new_step = max(1, int(new_step))
        if new_step <= step:
            return False
        self._v = (start, end, new_step)
        return True


    def _format(self, v):
        str_value = f"{v:.6f}"
        if str_value == "-0.000000":
            str_value = "0.000000"
        return str_value


class Choice(Control):
    """
    A parameter with discrete (non-numeric) values.  This parameter is
    displayed as a popup menu.
    """

    @doc_tag("interact")
    def __init__(self, *args):
        """
        The initializer takes any number of values to use in the menu,
        or a single value containing and array of values to use.
        """
        super().__init__()
        if len(args) == 1 and np.shape(args[0]) != ():
            args = args[0]
        self._v = list(args)
        if not self._v:
            raise _errors._error(
                "A Choice needs at least one value to pick from: Choice('a', 'b').", ValueError)

    def _html(self, name):
        uid = self._uid
        options = "".join(
            [f'<option data-value="{html.escape(str(v))}" value="{html.escape(str(v))}">{html.escape(str(v))}</option>'
             for v in self._v]
        )
        return textwrap.dedent(
            f"""\
            <div class="interact-inline">
                <label class="interact-label" for="choice_{uid}">{name}</label>
                    <select id="choice_{uid}" class="custom-select interact-select">
                        {options}
                    </select>
            </div>
            """
        )

    def _script(self):
        uid = self._uid
        return f"""
                var _choice_{uid} = document.getElementById('choice_{uid}');
                function {uid}_value() {{ return String(_choice_{uid}.value); }}
                """

    def _input_var(self):
        return f"_choice_{self._uid}"

    def _values(self):
        return self._v

    def _downsample(self):
        indices = np.linspace(
            0, len(self._v) - 1, len(self._v) // 2 + 1, endpoint=True, dtype=int
        )
        fewer = [self._v[i] for i in dict.fromkeys(indices)]
        if len(fewer) >= len(self._v):
            return False
        self._v = fewer
        return True

    def _format(self, v):
        return str(v)


def create_csv_line(values):
    def escape_and_quote(value):
        # Convert value to string just in case it's not
        str_value = str(value)

        # print(type(value), str_value)
        # Escape double quotes by doubling them
        str_value = str_value.replace('"', '""')
        # Enclose in double quotes if the value contains a comma, newline, or double quote
        if "," in str_value or "\n" in str_value or '"' in str_value:
            str_value = f'"{str_value}"'
        return str_value

    # Apply the escape and quote function to each value and join with commas
    return ",".join(escape_and_quote(value) for value in values)


def _permutations(f, kwargs):
    def htmlify(v, printed):
        """What the function showed for one setting: its plot, its value, or what it printed."""
        if (v is None and plt.get_fignums()) or type(v) == Plot or type(v) == Figure:
            fig = plt.gcf()
            fig.set_layout_engine("tight")
            fid = _new_uid()

            os.makedirs("images", exist_ok=True)
            prefix = os.getenv("LECTURE_NAME", "ex")
            filename = f"images/{prefix}-image-{fid}.png"

            with open(filename, "wb") as f:
                plt.savefig(f, format="png")
            size = fig.get_size_inches() * fig.dpi  # size in pixels

            plt.close("all")
            return filename, size[1]

        shown = f"<pre>{html.escape(printed)}</pre>" if printed else ""
        if v is None:
            return shown or "<pre>None</pre>", None
        if hasattr(v, "_repr_html_"):
            return shown + v._repr_html_(), None  # yep, fancy format!
        return shown + f"<pre>{html.escape(str(v))}</pre>", None

    def precompute(f, fixed, params):
        keys = [(x, v) for (x, (_, v)) in params]
        values = [(x, v) for (x, (v, _)) in params]
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            result = f(**(dict(values) | dict(fixed)))
        key = create_csv_line((list(zip(*keys))[1]))
        shown, iheight = htmlify(result, printed.getvalue())
        return (key, shown), iheight

    lists = [
        [(param, (v, control._format(v))) for v in control._values()]
        for param, control in kwargs.items()
        if not isinstance(control, Fixed)
    ]

    fixed = [
        (param, control._value)
        for param, control in kwargs.items()
        if isinstance(control, Fixed)
    ]

    # Turn off plotting and make tables bigger while computing the function.
    # Add any other special cases about displaying output here.

    with plt.ioff():
        res = list(itertools.product(*lists))
        max_str_rows = Table.max_str_rows
        iheight = None
        try:
            Table.max_str_rows = 30

            (key, shown), iheight = precompute(f, fixed, res[0])
            precomputed = [(key, shown)]
            for params in res[1:]:
                (key, shown), _ = precompute(f, fixed, params)
                precomputed.append((key, shown))
            return dict(precomputed), iheight
        finally:
            Table.max_str_rows = max_str_rows


def _script_json(data):
    """JSON to put inside a <script>, where the text </script> would end it."""
    return json.dumps(data, indent=2).replace("</", "<\\/")


def check_parameters(f, kwargs):
    """Explain a call to interact that can't work, in the wording of docs/phase3-messages.md."""
    if not callable(f):
        raise _errors._error(
            f"interact needs a function to rerun, but got {f!r}. "
            "Define one with def, then pass its name without parentheses: interact(my_function, ...).",
            TypeError)
    name = getattr(f, "__name__", "the function")
    inputs = list(inspect.signature(f).parameters)
    missing = [p for p in inputs if p not in kwargs]
    if missing:
        listed = ", ".join(missing)
        raise _errors._error(
            f"{name} needs a control for each of its inputs, and these have none: {listed}. "
            f"Add one, such as {missing[0]}=Slider(0, 10), or {missing[0]}=Fixed(value) to keep it the same.",
            ValueError)
    extra = [c for c in kwargs if c not in inputs]
    if extra:
        raise _errors._error(
            f"{name} has no input called '{extra[0]}'. Its inputs are: {', '.join(inputs) or 'none'}.",
            ValueError)
    for key, control in kwargs.items():
        if not isinstance(control, Control):
            raise _errors._error(
                f"{key}={control!r} isn't a control. Use Slider(low, high), Choice(...), or CheckBox(), "
                f"or Fixed({control!r}) to keep it the same.",
                ValueError)


def make_widgets(f, kwargs):
    check_parameters(f, kwargs)
    widgets = dict()

    for param, value in kwargs.items():
        widgets[param] = value._v

    return widgets


def html_interact(f, /, max_choices=256, **kwargs):
    uid = _new_uid()
    check_parameters(f, kwargs)

    # no control gets more than 32 steps
    for _, x in kwargs.items():
        while len(x._values()) > 32 and x._downsample():
            pass

    # total state space < max_choices, as far as the controls can shrink
    if max_choices is not None:
        shrinkable = dict(kwargs)
        while shrinkable and np.prod([len(x._values()) for x in kwargs.values()]) > max_choices:
            biggest_key = max(shrinkable, key=lambda key: len(shrinkable[key]._values()))
            if not shrinkable[biggest_key]._downsample():
                del shrinkable[biggest_key]

    htmls = [value._html(param) for (param, value) in kwargs.items()]
    scripts = [value._script() for (_, value) in kwargs.items()]
    inputs = [value._input_var() for (_, value) in kwargs.items()]

    full_scripts = "\n".join(scripts)

    listeners = "\n".join(
        [
            f"{name}.oninput = function() {{ update_{uid}(); }}"
            for name in inputs
            if name
        ]
    )

    data, iheight = _permutations(f, kwargs)

    if iheight:
        full_html = textwrap.dedent(
            f"""\
                    <div>
                        {"  ".join(htmls)}
                        <div class="interact-output" style="display: flex; align-items: top;">
                            <img src=""  id="output_{uid}" style="object-fit: contain;"/>
                        </div>
                    </div>
            """
        )

        updater = textwrap.dedent(
            f"""\
            var _img_{uid} = document.getElementById('output_{uid}');
            var _cache_{uid} = {_script_json(data)};

            function update_{uid}() {{
                var text = createCSVLine([{", ".join([ f"{control._uid}_value()" for _, control in kwargs.items() if not isinstance(control, Fixed)])}]);
                _img_{uid}.src = _cache_{uid}[text];
            }} 
            update_{uid}();
        """
        )
    else:
        full_html = textwrap.dedent(
            f"""\
                    <div>
                        {"  ".join(htmls)}
                        <div class="interact-output" id="output_{uid}">
                        </div>
                    </div>
            """
        )

        updater = textwrap.dedent(
            f"""\
            var _output_{uid} = document.getElementById('output_{uid}');
            var _cache_{uid} = {_script_json(data)};

            function update_{uid}() {{
                var text = createCSVLine([{", ".join([ f"{control._uid}_value()" for _, control in kwargs.items() if not isinstance(control, Fixed)])}]);
                _output_{uid}.innerHTML = _cache_{uid}[text];
            }} 
            update_{uid}();
        """
        )


    display(
        HTML(
            textwrap.dedent(
                f"""\
        {_style}
        {full_html}
        <script>
        {full_scripts}

        function createCSVLine(values) {{
            return values.map(value => {{
                let stringValue = ""
                if (typeof value === "number") {{
                    stringValue = value.toFixed(6);
                }} else {{
                    stringValue = value.toString();
                }}
                // Escape existing double quotes
                stringValue = stringValue.replace(/"/g, '""');
                // If the value contains a comma, newline or double quote, enclose it in double quotes
                if (stringValue.includes(',') || stringValue.includes('\\n') || stringValue.includes('"')) {{
                    stringValue = `"${{stringValue}}"`;
                }}
                return stringValue;
            }}).join(',');
        }}
                            
        {updater}
        {listeners}
        </script>
    """
            )
        )
    )


# The wording of thinkai's interact, which this one is (decision 38).
NO_WIDGETS = "Sliders need a live notebook, so here's the picture for the starting values."


def _start(control):
    """The value a control starts at: the middle of a Slider, the first Choice."""
    if isinstance(control, Slider):
        low, high, step = control._v
        return low + round((high - low) / 2 / step) * step
    if isinstance(control, Choice):
        return control._v[0]
    if isinstance(control, CheckBox):
        return control._v
    return control._value


def _widgets_available():
    """Whether interactive widgets can actually appear: a live notebook."""
    from .context import in_jupyter

    return in_jupyter()


def _as_html(captured):
    """Printed text, then each table or chart, as HTML text."""
    parts = []
    if captured.stdout:
        parts.append(f"<pre>{html.escape(captured.stdout)}</pre>")
    for output in captured.outputs:
        data, metadata = output.data, output.metadata or {}
        if "image/png" in data:
            size = metadata.get("image/png", {})
            width = f' width="{size["width"]}"' if "width" in size else ""
            parts.append(f'<img src="data:image/png;base64,{data["image/png"]}"{width}>')
        elif "text/html" in data:
            parts.append(data["text/html"])
        elif "text/plain" in data:
            parts.append(f"<pre>{html.escape(data['text/plain'])}</pre>")
    return "\n".join(parts)


def _picture(f, values):
    """Run the function and gather everything it shows, printed text, tables, and charts, as one
    piece of HTML."""
    from IPython.display import display as show  # captured below
    from IPython.utils.capture import capture_output

    before = set(plt.get_fignums())
    with capture_output() as captured:
        result = f(**values)
        # Charts would otherwise appear only when the cell finishes.
        for number in plt.get_fignums():
            if number not in before:
                show(plt.figure(number))
                plt.close(number)
        if result is not None:
            show(result)
    return HTML(_as_html(captured))


@doc_tag("interact")
def interact(f, /, **kwargs):
    """
    Create an interactive visualization: rerun a function each time you move a slider or pick
    from a menu, to watch its picture change.

    Parameters:
    - f: the function to visualize.  Most likely, f will create a plot
         or print some text.
    - kwargs: a list of parameters with the same names as f's parameters,
              each of which is set to a Control object.

    Example:

    def mult(x,y,z):
        print(x * y * z)

    interact(mult, x=Slider(0,10,0.5), y=Choice(1,2,4), z=Fixed(5))
    """
    check_parameters(f, kwargs)
    starts = {key: _start(control) for key, control in kwargs.items()}
    if not _widgets_available():
        print(NO_WIDGETS)
        display(_picture(f, starts))
        return None

    # The controls become widgets. The function's output goes into one display that each move
    # replaces through its handle. (An Output widget would also work in Jupyter, but it can stall
    # tools that run notebooks without a browser, such as nbconvert.)
    @functools.wraps(f)
    def same_inputs(**values):
        """Stands in for the function, so the widgets are built without running it."""

    built = ipywidgets.interactive(same_inputs, **make_widgets(same_inputs, kwargs))
    shown = [w for w in built.kwargs_widgets if isinstance(w, ipywidgets.DOMWidget)]  # not Fixed values
    for widget in shown:
        widget.value = starts[widget.description]
    display(ipywidgets.VBox(shown))
    handle = display(_picture(f, built.kwargs), display_id=True)

    def moved(change):
        handle.update(_picture(f, built.kwargs))

    for widget in shown:
        widget.observe(moved, names="value")
    return None
