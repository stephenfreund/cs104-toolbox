# Phase 3: the messages that move from thinkai into cs104

28 November 2026. For review under decision 31: every message that moves, before (thinkai's
wording today) and after (proposed for `cs104`, true in both courses). Nothing moves until this
is approved. Changes are marked **Changed**; everything else moves word for word.

**Approved by Stephen on 28 November 2026**, as written here, including every **Changed** item.
A passing `check` prints its ✅ line, as thinkai's does (CS104's printed nothing).

## 1. `check`

### What a student sees (thinkai's `check` in a notebook, today)

```
check(x == 3)                          check(x > 0, x > 5, hint='x is the number of rows.')
  ✅ x == 3                            Not yet: 1 of 2 checks passed.

check(x == 4)                            ✅ x > 0
Not yet: 0 of 1 check passed.            ❌ x > 5
                                               x                       is   3
  ❌ x == 4                                    it should be more than       5
        x             is   3
        it should be       4           Hint: x is the number of rows.

check(4 <= x <= 5)                     check(name == 'Adelie')
  ❌ 4 <= x <= 5                         ❌ name == 'Adelie'
        x                     is   3           name          is   'adelie'
        it should be between       4 and 5     it should be       'Adelie'
                                               These differ only in capital letters.
```

For comparison, CS104's `check` today prints nothing when it passes, and when it fails:

```
🐝 check(x == 4)
      `x == 4` is false because
        `x` is 3 and 3 != 4
```

### The lines `check` writes

| Where | Wording | |
| --- | --- | --- |
| Heading when any fails | `Not yet: {k} of {n} check(s) passed.` | |
| Each statement | `✅ {statement}` / `❌ {statement}` / `– {statement}    (not reached)` (after a failed part of `a and b`) | |
| A value | `{name}  is  {value}` | |
| What it should be | `it should be {value}`, `it should not be`, `it should be more than`, `at least`, `less than`, `at most`, `it should contain`, `it should not contain`, `it should be in`, `it should not be in` | |
| A range | `it should be between {low} and {high}` (`<=` both sides); otherwise `it should be more than {low} and less than {high}`, and so on | |
| Not yet answered | `{name} is still ... : replace the ... in your answer`, or `it still has ... : replace the ... in your answer` | |
| Not yet defined | `{name} isn't defined yet: run the cell that makes it` | |
| Stopped | `it stopped with an error: {message}` (Python's message, translated when §2 can) | |
| `a or b` | `neither part is True` / `none of the {n} parts is True` | |
| `not a` | `{a} is True, and it should be False` | |
| A function that doesn't answer | `{call}  is  {value}` / `it should be  True`, then `Make sure the function returns True or False.` (for `None`) or `Compare it with something, or make sure the function returns True or False.` | |
| Arrays | `{k} of {n} values differ; the first is item {i}: {has}, should be {expected}` (or `values don't fit`, `value doesn't fit`); `{k} of {n} values are False; the first is item {i}`; `{text} has {n} values; it should have {m}` | |
| Values described | `a Table with {n} rows and {m} columns`, `a Row with {m} columns`, `an array of {n} values: 1, 2, 3, 4, 5, ...`, `an array of {r} by {c} values` | |
| Near misses | `These differ only in capital letters.` / `... only in spaces.` / `... only in capital letters and spaces.` / `One is text and the other is a number.` | **Changed**: `These differ only by rounding.` is gone, since such values are equal (decision 70) |
| A hint | `Hint: {hint}` | |
| Percentages | before: `This looks like a percentage; the course uses proportions.` | **Changed** |
| | after: `This looks like a percentage, but it should be a proportion, between 0 and 1.` | CS104 also uses percentages (`hist` shows percent per unit), so "the course uses proportions" isn't true there. |

### Errors `check` raises

| Before (thinkai) | After (cs104) | |
| --- | --- | --- |
| `check needs a comparison, which is True or False, such as check(accuracy > 0.5). {text} is {value}, which is neither.` | `check needs a comparison, which is True or False, such as check(x > 0.5). {text} is {value}, which is neither.` When {text} names a function: ` To use its answer, call it with parentheses, such as {text}().` | **Changed**: `accuracy` is thinkai's vocabulary. A function, class, or plain object is named in words (`the function accuracy`), never by its address |
| `check needs a comparison to test, such as check(accuracy > 0.5).` | `check needs a comparison to test, such as check(x > 0.5).` | **Changed** |
| `Remove the quotes: write check(accuracy > 0.5), not check('accuracy > 0.5'). Text in quotes isn't compared with anything. Here the quotes are around {text}.` | `Remove the quotes: write check(x > 0.5), not check('x > 0.5'). Text in quotes isn't compared with anything. Here the quotes are around {text}.` | **Changed** |
| `A check failed: {statement}` (only when `THINKAI_STRICT_CHECKS` is set, for the test runs of solved notebooks) | the same, when `CS104_STRICT_CHECKS` is set; thinkai's test setup sets it | **Changed**: the setting's name |

## 2. Python's errors, translated (decision 29)

These move to `cs104`, for any function: the student's own (made in the notebook) and the
course libraries'. thinkai adds its models' names through a hook.

| Error | Wording | |
| --- | --- | --- |
| Too many values | `{name} was given {n} value(s), which is too many. Call it like this: {usage}.` | |
| Too few | `{name} also needs: {names}. Call it like this: {usage}.` | |
| Unknown keyword | `{name} has no option called {keyword}=. Call it like this: {usage}.` | |
| `check(x = 3)` | `To compare two values, use two equals signs: check(x == ...). One equals sign gives a name a value.` | |
| Text where numbers belong | `That column holds text, so it can't be averaged, added, or compared with a number. Check which column you chose, and whether its values are in quotes.` | |

Staying in thinkai: `{name} has no option called label=. The column to predict is its target. ...`,
the three data-file messages (`There's no load in thinkai. ...`), and `need_extra`'s
`This feature needs extra software that isn't installed. Run: pip install "thinkai[...]"`.

## 3. The red error box (decision 28)

| Part | Wording | |
| --- | --- | --- |
| Heading | before: `ThinkAIError: {message}` for a course error, `{PythonError}: {message}` for Python's | **Changed** |
| | after: the error's own class name, `LibraryError: ...` in CS104 and `ThinkAIError: ...` in thinkai; Python's as before | |
| A translated Python error | the translation, then `Python's own message: {PythonError}: {message}` | |
| Stopped cell | `This cell was stopped before it finished.` | |
| Where | `Line {n} of your cell`, `Line {n} of your cell, inside {function}`, `..., then line {m}`, `Line {m} of the cell that makes {function}`, `Line {m} of an earlier cell` | |
| Long reports | `... {n} lines left out ...` | |
| Folded report | `Full Details` | |

## 4. `interact` and its controls

All move word for word; they name no course.

| Wording |
| --- |
| `A Slider's {low/high} must be a number, not {value}. Example: Slider(0, 10).` |
| `A Slider goes from low to high, so {low} should be less than {high}.` |
| `A Slider's step must be more than 0, not {step}.` |
| `A Choice needs at least one value to pick from: Choice('a', 'b').` |
| `interact needs a function to rerun, but got {value}. Define one with def, then pass its name without parentheses: interact(my_function, ...).` |
| `{name} needs a control for each of its inputs, and these have none: {names}. Add one, such as {first}=Slider(0, 10), or {first}=Fixed(value) to keep it the same.` |
| `{name} has no input called '{key}'. Its inputs are: {inputs}.` |
| `{key}={value} isn't a control. Use Slider(low, high), Choice(...), or CheckBox(), or Fixed({value}) to keep it the same.` |

## 5. Plots

Only `_plot.py`'s shared style moves. Its one message belongs to thinkai's own `Plot` wrapper,
which stays in thinkai: `line needs exactly one of x= or y=: plot.line(x=70) or plot.line(y=0.5).`
The datascience fork's `Plot.line`, which CS104 uses, keeps its own message (`You must supply: x to
create a vertical line; y to create a horizontal line; or either x/y or slope/intercept for any
other line`), since it also draws segments and slopes.
