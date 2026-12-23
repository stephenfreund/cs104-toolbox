# CS104 foundation: assessment and plan

27 November 2026

## Goal

Three new repositories under `stephenfreund`, which together are the foundation for both CS104 and
the new AI course:

| New repository | What it is |
| --- | --- |
| `stephenfreund/cs104-datascience` | A fork of the current `data-8/datascience` with every CS104 change carried over, plus the Table mistake errors now in thinkai's wrapper. |
| `stephenfreund/cs104-otter-grader` | A fork of the current `ucbds-infra/otter-grader` with the CS104 changes carried over. |
| `stephenfreund/cs104-toolbox` | The `cs104` package, cleaned up, with thinkai's `check`, red error box, `interact`, and plot style moved down into it. |

thinkai then depends on these and deletes its own copies of what moved. The old repositories under
`cs104williams` stay as they are, so current installs keep working. First use by students is
Fall 2027; Spring 2027 runs on the old stack.

## Where we are

Measured on the four checkouts on 27 November 2026, against fresh clones of both upstreams.

### cs104-datascience

| | |
| --- | --- |
| Fork point | `67ff872`, 20 June 2022 (upstream version 0.17.5) |
| Our commits since | 57, the last in July 2026 |
| Upstream commits since | 105; upstream is now 0.18.1 (`8717257`, January 2026) |
| Files we changed | `tables.py` (1,074 lines added and 2,318 removed, ignoring whitespace), `maps.py` (14 lines), `setup.py`, `requirements.txt` (adds seaborn), two test notebooks |
| Trial merge of upstream into ours | Conflicts in 3 files: `tables.py` (6 hunks), `maps.py`, `tests/Maps.ipynb` |

What the fork did to `tables.py`:

- **Added**: the `Plot` and `Figure` classes (axes as context managers, getters and setters for
  title, labels, limits, scales, ticks, `_repr_html_`), `set_global_theme` (seaborn's `tab10` palette, kept: decided 27 November 2026),
  `dot`, `line`, `interval`, `y_interval`, `square`, `take_clean`, `take_messy`, `replace`, `unit=`
  on `hist`, and `fit_line` on log scales.
- **Removed**: every plotly method (`ibar`, `ibarh`, `igroup_bar`, `igroup_barh`, `ihist`, `iplot`,
  `iscatter`, `iscatter3d`, `scatter3d`, `interactive_plots`, `static_plots`), and `bar`,
  `group_bar`, `group_barh`, `pivot_hist`, `hist_of_counts`.

What upstream did since the fork is small: about 220 changed lines in `tables.py`, 70 in `maps.py`,
40 in `util.py`. The parts that matter are `Table.empty`, `column_labels`, a `seed` parameter for
sampling, `make_array` no longer turning booleans into integers, the removal of the deprecated
attribute-error function, the `pkg_resources` replacement (which we also did, differently), and
about 600 lines of new tests.

**Assessment: easy.** Upstream moved little, and the conflicts are few. The one lasting cost is the
decision to keep the plotly methods deleted: each future sync conflicts wherever upstream touches
them. The fork has no test of its own for `Plot`/`Figure` beyond notebooks, and I have not yet run
upstream's test suite against the fork.

### cs104-otter-grader

| | |
| --- | --- |
| Fork point | `ed42593`, 8 July 2023 (three commits past v4.4.1) |
| Our commits since | 39, the last in September 2026 |
| Upstream commits since | 698; upstream is now 7.0.0 (`6fdd986`, 14 November 2026) |
| Our change | 15 files, 257 lines added and 114 removed; a good share is reformatting |
| Upstream's change | 611 files, 26,402 lines added and 12,234 removed |
| Trial merge | Conflicts in 14 of our 15 files; 4 of them (`execute_log.py`, the environment template, `requirements.txt`, `setup.py`) no longer exist upstream |

Our changes, by feature:

| Feature | Files | In upstream 7.0.0? |
| --- | --- | --- |
| `submit_only` test cases (left out of the student's tests, run at submission) | `assign/tests_manager.py`, `test_files/abstract_test.py`, `ok_test.py` | No |
| `has_hidden` in test files, `show_hidden_before_published` | `assign/tests_manager.py`, `generate/__init__.py` | No |
| Results display: a tick or cross per test case, the checked statement as the default message, extended failure text | `test_files/abstract_test.py` | No |
| "exponential slowdown bug" fix (May 2023, `4c6db049`) | `assign/solutions.py` | Yes, fixed upstream (`f5d8d133`, v4.3.3); nothing to carry |
| `pkg_resources` replaced | `generate`, `grade/containers.py`, `export` | Not needed; upstream has none |
| `IPythonInputSplitter` removed | `execute/execute_log.py` | Not needed; file is gone |
| jupytext optional | `requirements.txt`, `rmarkdown_converter.py` | No; upstream requires it |
| `jupyter_server`, `nb_conda_kernels` in the generated environment | environment template | Template moved; must be redone |
| ipylab | `requirements.txt` | Yes, upstream depends on it |
| Version banner, "public test cases" wording | `version.py`, `check/notebook.py` | No |

**Assessment: a port, not a merge.** Upstream was restructured (poetry, no `setup.py`, moved
templates, a new major version three times over). Merging is the wrong tool. The real change is
about four features and 150 lines, to be re-applied by hand on 7.0.0, each with a test. The risk is
not the port but upstream's own behaviour changes between 4.4 and 7.0 in `otter assign`, the
Gradescope autograder image, and the test-file format, which CS104's assignments must be re-run
against.

### cs104-toolbox

1,761 lines of Python in 9 modules, 59 commits, no automated tests (the `tests/` folder is
notebooks run by hand), `setup.py` packaging, and a dependency on the old datascience fork by git
URL.

| Module | Lines | Plan |
| --- | --- | --- |
| `check.py` (`check`, `check_str`, `approx`, `between`, `between_or_equal`) | 378 | Replaced by thinkai's `checks.py` |
| `exceptions.py` (shortened tracebacks) | 162 | Replaced by thinkai's error box |
| `interaction.py` (`Slider`, `Choice`, `CheckBox`, `Fixed`, `interact`, `html_interact`) | 692 | Kept as the engine; thinkai's front end merged in |
| `inference.py` | 472 | Kept |
| `maps.py` (`States`, `Countries`, `HopkinsForest`) | 140 | Kept |
| `animation.py`, `docs.py`, `export.py`, `context.py` | 390 | Kept |

`__init__.py` also turns off all warnings and sets numpy's legacy print options on import, which is
worth a deliberate decision in a cleaned-up package.

### thinkai's versions

| thinkai module | Lines | Relation to the old stack |
| --- | --- | --- |
| `_table.py` | 795 | Its own `Table`, `Row`, `are` holding a `datascience.Table`; adds the mistake errors (unknown column with a suggestion, a `where` that cannot match, wrong method name) and a restricted surface |
| `_checks.py` | 120 | Argument checks in course vocabulary |
| `checks.py` | 629 | A full rewrite of `cs104.check`: a syntax-tree transformer so `check(accuracy > 0.5)` can say why it is not true |
| `_errors.py`, `_error_box.py` | 383 | `ThinkAIError`, translation of Python's errors, the red box |
| `_interact.py` | 220 | A simpler front end over `cs104.interaction` |
| `_plot.py` | 469 | Shared plot style and helpers |
| `_files.py`, `_config.py` | 236 | `find_file`, seeds; **not** being moved (decision 5) |

thinkai imports `cs104` in six places (`in_jupyter`, the four controls, `make_widgets`, `interact`)
and `datascience` in two.

## Decisions

From the interviews on 27 November 2026.

1. **Three repositories**, each new, under `stephenfreund`. The two forks are real GitHub forks of
   their upstreams so later releases can be merged.
2. **Plotly stays deleted** from the datascience fork. The course Table is the matplotlib
   `Plot`/`Figure` API only.
3. **Table mistake errors go into the fork's `Table` itself**, not a wrapper. CS104 notebooks get
   them with no change; thinkai's wrapper shrinks to restricting the surface.
4. **Backported into cs104-toolbox**: the `check` rewrite, the red error box, and the `interact`
   front end and plot style.
5. **Not backported**: `find_file` and the `seed=...` randomness. They stay in thinkai.
6. **One shared error class** defined in the foundation. `ThinkAIError` becomes a subclass, so
   thinkai's tests of wording still pass.
7. **Otter features to carry**: `submit_only`, the results display, the hidden-test handling, and
   the environment fixes.
8. **`check_str` is dropped.** Otter assign emits the new form and every assignment's tests are
   regenerated from the master notebooks.
9. **Kept in the toolbox**: `inference.py`, maps, animation, docs, export, and `html_interact`.
10. **thinkai sheds the code** that moves and keeps what is about AI: models, `Results`, images,
    text, the chatbot.
11. **Fall 2027** is first use. Spring 2027 stays on the `cs104williams` repositories untouched.

12. **The error class is defined in the datascience fork** (`datascience.errors`, name to be
    chosen). `cs104` re-exports it and adds the red box; `ThinkAIError` subclasses it. The fork
    works on its own.
13. **Regenerated otter tests are plain `check(...)` calls**, the same thing students write. The
    otter display shows the statement and `check`'s own explanation of a failure.
14. **Messages that move into the fork are reworded to be true in both courses.** Stephen reviews
    the full before-and-after list. thinkai keeps the messages about models.
15. **The fork warns, thinkai raises.** A `where` that cannot match, and the other quiet mistakes,
    produce a warning by default in the fork's `Table`; thinkai switches them to errors. So
    `cs104` can no longer silence every warning on import: it must let these through, shown in the
    course's own style.

16. **The shared error class is `LibraryError`**, defined in `datascience.errors`. (Renamed from
    `CS104Error` on 28 November 2026.)
17. **`from cs104 import *` shows the course's own warnings in the course style and silences every
    other library's.** It keeps setting numpy's legacy print options, so numbers print as they do
    in the current materials. (27 November 2026: the datascience fork now sets them itself, as
    upstream does, so `cs104` need not; its old `legacy=True` is not a value numpy 2 accepts.)
18. **Python 3.12 is the lowest version supported.** Tests run on 3.12 and 3.13.
19. **The fork keeps the name `datascience`.** `cs104` checks on import that the installed
    `datascience` is the fork and raises a `LibraryError` saying how to fix it if it is Berkeley's.
    The fork's marker is `datascience.__fork__ = 'cs104'` (chosen 28 November 2026).
20. **No one else signs off.** Stephen decides; other instructors are told when the stack is ready.
21. **The `cs104williams` repositories are frozen except for bug fixes needed in Spring 2027.**
    Each fix is listed in `SYNCING.md` of the matching new repository and carried over before
    Phase 5.

22. **The warn-or-raise switch** (decision 15) is `datascience.errors.set_mistakes('warn' |
    'raise')`, `'warn'` by default; thinkai calls `set_mistakes('raise')` on import. Every quiet
    mistake goes through one helper. A mistake that cannot be a warning (a wrong method name, an
    unknown column) raises in both courses.
23. **Quiet mistakes warn with `LibraryWarning`** (a `UserWarning`), shown as the message alone,
    without Python's file-and-line prefix; `cs104` restyles it. The quiet mistakes are the three
    `where`s that cannot match: wrong capitals or spaces, text against numbers, a number against
    text.
24. **A `LibraryError` is also the error raised there today** (`ValueError`, `IndexError`,
    `TypeError`, `AttributeError`), so `except ValueError` and `hasattr` keep working.
25. **The messages that move** are thinkai's, word for word, except `with_columns`' example, which
    uses `make_array` instead of lists. thinkai keeps the messages about its own features
    (`split(test=, train=)`, `with_word_counts`, `with_categories_as_numbers`, its `hist`, the model
    checks, the file readers) and the pointers for names that are real methods in CS104 (`.columns`,
    `.append`, `.with_column`) or are about models.
26. **`drop` of an unknown column raises**, like every other unknown column (it now returns the
    table unchanged). **`len(t)` stays** the number of columns in the fork, since a Table is a
    mapping; thinkai keeps its own error. **`group` with a function that cannot summarize text
    stays as it is** in the fork; thinkai keeps dropping the blank column.

27. **`approx`, `between`, and `between_or_equal` are dropped** from `cs104.check`. Phase 5
    rewrites their uses as chained comparisons, with the numbers written out, grading exactly as
    today (corrected 28 November 2026, at Stephen's word): `between(a, b)` as `a <= x < b` (it was
    half-open), `between_or_equal(a, b)` as `a <= x <= b`, and `approx(a, d)` as
    `a - t <= x <= a + t` with `t = d + 1e-5·|a|`, `d` being 1e-5 by default: the old `approx`
    used `np.isclose`, whose relative tolerance added `1e-5·|a|`. The bounds are written as short
    decimals inside that tolerance, keeping at least nine tenths of it on each side. In the 70
    notebooks of labs and lectures there are 115 uses (102 `approx`, 12 `between_or_equal`,
    1 `between`); the 378 counted every check helper.
28. **`from cs104 import *` turns on the red error box** for every error, Python's included, as
    thinkai does. It replaces `cs104.exceptions`' shortened tracebacks.
29. **Python's errors are translated in `cs104`** for any function (wrong number of arguments, an
    unknown keyword, text where numbers belong); thinkai adds its model-specific translations
    through a hook.
30. **A failed `check` prints its explanation and the cell goes on**, as CS104's does now; in an
    otter test, that explanation is the case's output.
31. **The messages that move into `cs104`** (`check`'s explanations, the error box, the
    translations) get the same full before-and-after review as the Table messages (decision 14).
32. **Each fork's `foundation` is merged into its `master`**, which becomes the fork's line;
    upstream merges go into a branch first.

33. **The messages moving into `cs104` are approved** as listed in `docs/phase3-messages.md`:
    examples say `check(x > 0.5)`, the percentage note says "it should be a proportion, between 0
    and 1", the error box is headed by the error's own class name, and test runs set
    `CS104_STRICT_CHECKS`. A passing `check` prints its ✅ line in both courses.

34. **Improvements to the old `cs104` code** (from a review of everything but `inference.py`,
    which stays as it is), each with tests: `interaction.py` (`html_interact`'s endless loop, its
    lost printed output, `Slider`'s arguments, a parameter named `f`, dead code, escaping);
    `animation.py` (the student's random state restored, the figure closed on an error, clear
    errors, docstring); `maps.py` (table checks that raise, `staticmethod`, "palette");
    `export.py` (no fixed wait and no hidden errors: every failure says what to do);
    `context.py` (`in_otter` deleted, `in_jupyter` fixed). New messages come for approval.
35. **`docs.py` no longer wraps** builtins, numpy, or Table methods; `doc_tag` stays as a
    decorator that does nothing, and the red box adds the course documentation link for the
    failing function.
36. **`distinguish` moves into `cs104`**: CS104's plots, too, tell groups apart by marker, hatch, or
    line style, not color alone. The rest of thinkai's `_plot.py` stays in thinkai, since the
    plot style itself is the datascience fork's.

37. **New messages approved**: `grader.export` says when it can't save (`This notebook can't be
    saved automatically here, ...`), when the save didn't finish (`..., so nothing was exported.
    ...`), and when saving is slow; `animate` names a parameter missing from a frame and refuses
    Figure settings with `fig=`; the red box adds `More about {function}: {link}`; `maps` raises
    its existing messages (`at least` spelled right).
38. **`cs104`'s `interact` works as thinkai's does**: the function runs into one display that each
    move replaces, sliders start in the middle, and without live widgets it shows the starting
    picture. One engine for both courses.

39. **Numbers print in numpy's 1.13 mode**, which the datascience fork sets, as Data 8 does: arrays
    print as in the current materials; `print` of one numpy number shows 12 digits (0.1 + 0.2
    prints 0.3, where it printed 0.30000000000000004). `cs104` no longer sets print options (its
    `legacy=True` was invalid in numpy 2).
40. **`import cs104` with Berkeley's datascience raises an ImportError**: "cs104 needs the course's
    version of datascience, but another one is installed. Install the course's version, then
    restart the kernel." No install address, since it will change.
41. **A course warning is a yellow box** in a notebook, like the red one, and the cell goes on;
    other libraries' warnings are silenced (decision 17).
42. **`distinguish` lives in the datascience fork's plot methods** (not `cs104`, as decision 36
    first said), so every course plot gets it without wrapping. The `interact` notice "Sliders need
    a live notebook, so here's the picture for the starting values." is approved.

43. **otter shows a failed `check` as `check`'s own report, trimmed**: `❌ q1.1: x == 2`, then
    `check`'s lines (`x is 3`, `it should be 2`), without its "Not yet" heading or a repeated
    statement; a passing case is `✅ q1.1: x == 2`.
44. **An instructor's failure message is shown above `check`'s report**, not instead of it.
45. **The test-cell directives** (`# HIDDEN`, `# SUBMIT_ONLY`, `# FAILURE:`, `# SUCCESS:`) **stay
    in CS104's build command**, `nbfreeze`'s successor in `cs104-toolbox`, which keeps writing
    otter's TEST CONFIG blocks; otter assign is unchanged for them. The build command no longer
    rewrites `check` into `check_str`, and writes messages only where the master gives one.
46. **Step 4**: the old test notebooks run in CI with nbmake; `inference.py` gets tests (and no
    changes); one CS104 lecture notebook per unit is chosen for the done-when check.

47. **thinkai keeps thin names of its own** for `check`, `interact`, `Slider`, `Choice`,
    `CheckBox`, and `Fixed`: small subclasses or calls of `cs104`'s, with thinkai's docstrings and
    module, so students still never see `cs104` (thinkai's rule) and no logic is duplicated.
48. *(Replaced by decision 67.)* **thinkai pins the forks by tag** (`v1.0.1`) **and the toolbox by its `main` branch** until
    the toolbox is tagged, in Phase 5.
49. **thinkai uses the fork's approved wording** for the Table mistakes (decisions 14, 25, 33),
    raised as `ThinkAIError` through `set_mistakes('raise', error=ThinkAIError)`; thinkai's tests
    change only where that wording did.
50. **Version floors stay at the versions tested** (numpy 2.5.5, pandas 3.1.1, matplotlib 3.11.2,
    scipy 1.18.1, IPython 9.19); thinkai's floors for the packages it shares match them.
51. **Phase 5 works on a branch `foundation` of the course repository**, in a separate worktree
    (`/Users/freund/other/cs104-foundation`), so the Spring checkout is untouched. Its home is the
    private `stephenfreund/cs104` (created 28 November 2026), as its `main` branch; the course
    repository `cs104williams/cs104` is not touched.
52. **Real submissions are stood in for by synthetic ones** made from each solution notebook: the
    blank notebook, one part wrong at a time, answers that raise errors, and answers just inside and
    just outside each rewritten tolerance. Each is graded on both stacks (the old one in the
    `cs104-hub` env, built from the course's lockfile) and the scores compared.
53. *(Its pins replaced by decision 67.)* **The toolbox is tagged `v1.0.0` when Phase 5 passes**; thinkai, the course configuration,
    and the wrap-up lecture then pin that tag.
54. *(Replaced by decision 57.)* **The site builds in its own venv.** jupyter-book 0.13.2 needs myst-nb 0.13, which requires
    ipywidgets < 8, and the course stack needs ipywidgets 8 (cs104-toolbox, and otter 7 through the
    fork), so they can't share an environment (found 28 November 2026; at first the plan was to
    try ipywidgets 8 with jupyter-book 0.13.2). `requirements-site.in` holds the book in
    `_site_venv` (`make site-env`), whose `python3` kernel is the course environment's Python, so
    the book runs the lectures on the new stack. Its lecture pages are compared with today's.
55. **The course environment moves to the new stack throughout**: the new repositories at their
    tags in `sitedata/config.yaml`, `requirements.in` (its hub-parity pins raised to the tested
    versions, then refrozen) and the new-semester checklist, and `python_version: 3.12` in every
    assignment's configuration.
56. **Assignments without solution notebooks are skipped** in Phase 5's grading (lab00, pre01,
    pre11, project2, the midterm, datacleaning).
57. *(Replaced by decision 63, except for one environment for everything.)* **The site moves to Jupyter Book 2** (jupyter-book 2.2, mystmd), started fresh rather than
    from July's attempt (commit `4651acee`), in **one environment for everything**: course stack,
    lab builds, and site. JB2 doesn't limit ipywidgets, so the split of decision 54 goes.
58. *(Replaced by decision 63.)* **The calendar is a MyST page**: `calendar.py` writes it from `calendar.yaml` as cards, one per
    class day, a row per week, with a "This week" link at the top to the current week, computed at
    build time from `upto_date`.
59. *(Replaced by decision 63.)* **Lectures are book pages**, executed and rendered by JB2 with the site's navigation;
    `nblecture` adds an "Open on JupyterHub" nbgitpuller link to each one's masthead.
60. *(Replaced by decision 63.)* **The myst book theme, with light touches**: the course logo, colors, and favicon.
61. *(Replaced by decision 63.)* **New URLs only**: JB2's folder-style addresses, with no redirects from the old `.html` ones.
62. **The site shows cs104's red error box** for a lecture's deliberate errors, as a notebook
    does; the old `CS104_DISABLE_EXC_FORMAT` switch is not carried over.
63. **The site stays the old one on jupyter-book 1.0.4** (Sphinx, sphinx-book-theme 1.1.3), in the
    one course environment, at Stephen's word after seeing the JB2 site (28 November 2026): the
    old pages, `toc.yaml`, calendar, library references, and lecture pages (`lectures/NN-x.html`),
    with only what the newer theme needs changed (it has no jQuery or Bootstrap 4). This replaces
    decisions 58-61; jupyter-book 1.0 takes ipywidgets 8, so decision 54's second environment
    stays gone.
64. **Hatching is a light tint of each bar's own color, with white outlines** (datascience
    `v1.0.3`, toolbox `v1.0.1`), at Stephen's word after comparing the charts: the dark outlines and
    hatching that `distinguish` brought from thinkai made overlapping histograms in CS104 muddy.
    Line styles and marker shapes are unchanged. thinkai's charts change the same way.
65. **Distinguishing series is off for now** (datascience `v1.0.4`, toolbox `v1.0.2`), at
    Stephen's word: charts in both courses tell series apart by color alone, as CS104's always have.
    `datascience.tables.distinguish_series(True)` turns line styles, tinted hatching, and markers
    back on.
66. **The error box's code is plain** (toolbox `v1.0.3`, `v1.0.4`), at Stephen's word: the line that went
    wrong is styled as its neighbors, marked only by a gray arrow (and caret, for a syntax error),
    and a box showing one piece of code has no "Line N of your cell" caption. Two pieces keep their
    captions, which say which code is which. The arrow is red (toolbox `v1.0.4`), and so is what goes
    under the line: the caret of a syntax error, or, for an error while the code runs, ^^^^ under
    the expression that was running, as Python's own tracebacks underline it.
67. **No pins: thinkai, the course, and the toolbox take the latest** cs104-datascience, cs104-toolbox,
    and cs104-otter-grader (each repository's default branch), at Stephen's word (28 November 2026).
    The tags stay as markers of releases. The course lockfile pins everything else, but not these
    three. The otter fork still names its own tag where it installs itself (`pip_requirement`).
68. **The site looks as it did on jupyter-book 0.13**, at Stephen's word: `_static/old-look.css`
    and `_static/old-pygments.css` restore sphinx-book-theme 0.3.3's look on 1.1, with the old
    themes' own values, compared page by page with the live site (home, calendar, syllabus, a
    lecture, the library reference, help hours). jupyter-book 0.13 itself would need its own
    environment (decision 54), so the look is restyled instead.
69. **thinkai distinguishes series; CS104 doesn't** (decision 65's switch): thinkai calls
    `datascience.tables.distinguish_series(True)` when it installs its handler, so its charts tell
    series apart by line style, tinted hatching, or marker; CS104's stay color-only.
70. **Values that differ only by rounding are equal** in `check`'s `==`, at Stephen's word, and nothing
    is said about it: `0.1 + 0.2 == 0.3`, and 0.62741 against 0.627. At least two decimals must
    match, and two whole numbers are never a rounding of each other.

Decisions 22-26 were made on 28 November 2026, 27-68 later that day, 69 on 29 November, and 70 on
23 December.

## Still to settle

- ~~CS104's `nbfreeze`~~: settled by decision 45; all of it becomes a build command in
  `cs104-toolbox`.

## Plan

### Phase 0: repositories (you, an hour)

1. On GitHub, fork `data-8/datascience` to `stephenfreund/cs104-datascience` and
   `ucbds-infra/otter-grader` to `stephenfreund/cs104-otter-grader`.
2. Create an empty `stephenfreund/cs104-toolbox`.
3. Give Claude Code access to all three. This plan moves into the new toolbox repository.

### Phase 1: cs104-datascience (about a week)

1. Start from upstream `master` at 0.18.1. Add `cs104williams/cs104-datascience` as a remote and
   merge its `master`, so the fork's 57 commits keep their history.
2. Resolve the three conflicted files. In `tables.py`, keep our deletions and our `Plot`/`Figure`
   code and take upstream's fixes around them. Keep upstream's `importlib.resources` change over
   ours.
3. Run upstream's test suite. Delete the tests of methods we removed; every other failure is a bug
   in the merge.
4. Write tests for what the fork added, which has none: `Plot`, `Figure`, `dot`, `line`,
   `interval`, `take_clean`, `replace`, `hist(unit=)`.
5. Add the shared error class and move the mistake errors from thinkai's `_table.py` and
   `_checks.py` into `Table`, with thinkai's tests of them (`test_clearer_mistakes.py`,
   `test_foundation.py`) as the starting tests.
6. Move packaging to `pyproject.toml`, set a version that marks the fork (for example
   `0.18.1+cs104.1`), and add a `SYNCING.md` listing every deliberate difference from upstream.
   (28 November 2026: the version is the fork's own, 1.0.0; `pyproject.toml` replaces every other
   packaging file and requires at least the library versions tested; CI runs on 3.12 and 3.13 and
   no longer deploys docs.)

Progress, 27 November 2026 (branch `foundation`, not pushed; conda env `cs104-foundation`):

- Steps 1-3 done. The merge took the fork's side in all six `tables.py` hunks (each was an upstream
  fix to code the fork removed), upstream's `maps.py` resource code and `tests/Maps.ipynb`.
- Upstream's suite on the merge: 82 of 394 failed, against 5 on untouched upstream. None came
  from the merge. Fixed, each in its own commit: the fork's helper `split(keys_lists, kwargs)`
  had replaced the public `Table.split(k)` (renamed `_split_kwargs`); the fork had dropped
  upstream's `np.set_printoptions(legacy='1.13')` (restored); and upstream's own 5 failures on
  matplotlib 3.11, folium 1.0, and pandas 3 (matplotlib now `>=3.9`). Deleted: the tests of plotly
  methods and `hist_of_counts`, the scratch `test-2.ipynb`, and the `plotly` dependency.
- Now: 314 tests pass, with plotly not installed.
- Step 4 done (28 November 2026): `tests/test_cs104_plots.py` covers `Plot`, `Figure`, the
  annotations, `hist(unit=)`, `fit_line` on log scales, `take_clean`, `take_messy`, and `replace`.
  It found and fixed: `Plot.set` (failed always, and never raised on an unknown name),
  `_repr_html_` showing the current figure instead of its own, `y_interval(low, high)`, `with
  Figure() as fig`, `Figure.__eq__`, `take_clean()` of no columns, and `set_tight_layout`.
- Step 5 done in the fork (28 November 2026): `datascience.errors` (decisions 22-24) and the
  mistakes, in six commits, tested in `tests/test_cs104_mistakes.py` with small tables. Two
  changes beyond the approved list: the label and row messages name the method called
  (`with_column`, `append_column`, `append`, not always `with_columns`/`with_row`), and
  `with_columns('ab')`, which made a column `'a'` holding `'b'`, is the missing-values mistake.
  `get_coordinates` in `maps.py` now drops only the columns it has. Still to do: thinkai's own
  suite against the fork (Phase 1's done-when).
- For `SYNCING.md` (step 6): the six resolved hunks, `SCALE` in `maps.py`, `_split_kwargs`,
  `tick_labels`, the `test_maps` and `to_df` doctest changes, plotly's removal, the Plot fixes,
  `datascience.errors` and `__fork__`, every mistake message and the docstrings changed for them,
  and `get_coordinates`' drop. Upstream pins pytest 7.1.2, which warns on Python 3.12; raise it.
- Step 6 done (28 November 2026): `pyproject.toml` (version 1.0.0), the new CI workflow, and
  `SYNCING.md`. 443 tests pass on Python 3.12 and 3.13.
- **Phase 1 done (28 November 2026).** thinkai's suite, unchanged, against the fork (env
  `cs104-foundation`, with the old `cs104` toolbox): 812 passed, 1 skipped, 1 failed. The failure
  is `test_pages_can_be_finished`, which needs Node's `playwright`, not installed on this machine;
  it fails the same way on the old stack, where every other test passes too. (The `thinkai` env
  has thinkai installed in editable mode from another checkout, `~/other/thinkai`; run it with
  `PYTHONPATH` set to this checkout's `src`.)

Done when: upstream's remaining tests pass, the new tests pass, and thinkai's test suite passes
with its dependency pointed at the new fork.

### Phase 2: cs104-otter-grader (one to two weeks)

1. Start from current upstream `master` (`6fdd986`, 20 commits past the `v7.0.0` tag, with the
   numpy 2 fixes; chosen 27 November 2026). Do not merge the old fork.
2. ~~Find the "exponential slowdown" fix in the old history and check whether 7.0.0 still has the bug.~~
   Done 27 November 2026: 7.0.0 does not have it (see Open questions).
3. Re-apply each feature as its own commit with a test in upstream's test layout: `submit_only`,
   `has_hidden` and `show_hidden_before_published`, the results display, the environment additions,
   jupytext as optional, the version banner.
4. Leave out the reformatting; upstream now runs black itself.
5. Run one real CS104 assignment end to end: `otter assign` on the master notebook, the student
   notebook's checks, `otter generate`, and the autograder zip on Gradescope.

Done when: upstream's tests pass, the feature tests pass, and that assignment grades the same as
it does today.

Findings and choices, 28 November 2026 (branch `foundation` from upstream `master`, `6fdd986`):

- **`show_hidden_before_published` is not in the old fork's final code**: added in `35aa68f6` and
  `fc3ec3b9`, removed in `8e5a2fe6`. The hidden-test feature left is `has_hidden`: a test file
  records that it has hidden cases, and the results say so.
- **The environment fixes are already upstream**: `jupyter_server` is in the generated
  environment, and `setup.sh` installs `nb_conda_kernels`. Nothing to carry.
- **To carry**: `submit_only`, `has_hidden`, the results display, jupytext as optional, the
  "public test cases" wording, and the `cs104` banner.
- **The results display is ported as it is** (a tick or cross per case, the checked statement as
  the default message, the output under a failure, the hidden-tests line), without the
  `check_str` case (decision 8); Phase 3 changes it to show `check`'s explanation (decision 13).
  Test cases keep the name `q1.1:`.
- **The autograder installs the fork by default**, from its git tag, not `otter-grader` from PyPI.
- **Version 1.0.0**, the fork's own numbering, as for datascience.
- No Docker or R on Stephen's laptop: upstream's tests marked `docker` and those needing R are
  left to CI.
- **Steps 1-4 done, step 5 done locally (28 November 2026).** Twelve commits on `foundation`, each
  feature with its tests; `SYNCING.md` lists them. Also fixed: upstream's points pairing when
  hidden cases are left out; the HTML of the results is escaped. Python 3.12 and 3.13 only, CI on
  `foundation`, and `release.yml` removed. Upstream's suite without Docker: 169 pass; the 14
  failures need R or are pandas 3 naming its class (CI pins pandas 2.3.3).
- **Lab 0 end to end** (`nbfreeze`, executed, `otter assign --no-pdfs`, `otter run` locally, and the
  student notebook's checks), against today's stack (env `cs104`): the same student and autograder
  notebooks, the same scores for the solved and the unanswered notebook, and the same text, apart
  from Python 3.12's wording of one SyntaxError that a Lab 0 test records as its expected output.
  Not done here: the PDFs (need Chromium), the Docker image, and Gradescope.
- **PDFs**: students' `otter export`, the autograder's submission PDF, and `otter assign`'s
  template PDF all go through LaTeX (`xelatex`, `pandoc`), as in the old fork, so students need
  nothing new. Only `otter assign`'s solutions PDF changed: the old fork made it with `wkhtmltopdf`
  and fell back to LaTeX; upstream now makes it with Playwright's own Chromium (not an installed
  Chrome), with no fallback.
- **For Phase 5**: CS104's `nbfreeze` turns each `check(...)` into `check_str(...)` with messages
  from `# FAILURE:` lines, so decision 8 means changing `nbfreeze`; the course config's
  `python_version: 3.9` must become 3.12; its requirements must name the three new repositories.

### Phase 3: cs104-toolbox (two to three weeks)

1. New repository with `pyproject.toml`, a `src` layout, and pytest. Bring the old history in.
2. Move in from thinkai: `checks.py`, `_error_box.py`, the error translation in `_errors.py`,
   `_interact.py` (merged with `interaction.py` into one module), and the shared parts of
   `_plot.py`, each with its tests (`test_check.py`, `test_error_box.py`).
3. Delete `check.py` and `exceptions.py`. Decide the new form otter test files use, and change the
   otter fork's display and `otter assign` to match.
4. Turn the test notebooks into tests that run (nbmake), and write tests for `inference.py`.
5. Decide the import-time side effects: silencing warnings and numpy's print options.

Done when: the test suite passes on Python 3.12 and 3.13 and a CS104 lecture notebook from each unit
runs unchanged apart from regenerated tests.

Progress, 28 November 2026 (branch `foundation` = `main`, pushed):

- **Step 1 done**: the old history merged (118 commits), `pyproject.toml` (1.0.0.dev0), a `src`
  layout, pytest, CI on 3.12 and 3.13.
- **Step 2 done**: `cs104.checks`, `cs104.errors` (translations with hooks for thinkai), and
  `cs104._error_box` from thinkai, with the approved wording (decision 33) and thinkai's tests;
  `interact` works as thinkai's (decision 38); the plot style was already the fork's, and
  `distinguish` moved into the fork (decision 42).
- **Step 3 half done**: `check.py` and `exceptions.py` deleted. Still to decide: the new form of
  otter test files, and CS104's `nbfreeze` (see "Still to settle").
- **Step 5 done**: decisions 17, 19, 39-41.
- **Decision 34's fixes done**: interaction, animation, maps, export (live JupyterLab check still to
  do), context; `docs.py` no longer wraps (decision 35).
- Tests: 157 in `tests/`, and the 11 old test notebooks run in CI with nbmake. thinkai's suite,
  unchanged, passes against this `cs104`.
- **Step 3 done**: otter shows a `check` test by `check`'s report (decisions 43, 44, otter 1.0.1),
  and `cs104.freeze` replaces `nbfreeze` (decision 45).
- **Step 4 done**: `inference.py` tests; the notebooks in CI; the lectures for the done-when check
  are `07-charts`, `10-groups`, `16-sampling`, `22-permutation-tests`, `25-confidence-intervals`,
  and `28-linear-regression`, which all run unchanged on the new stack (`31-kmeans` was left out
  at Stephen's word).
- **Lab 0 rehearsal** (`cs104.freeze`, `otter assign`, `otter run`): the same scores as today's
  stack, 4.375 solved and 1.25 blank. It found, and the fixes are in: otter writes test code as
  `ast.unparse` spells it, so `cs104.freeze` writes it that way too, or a passing `check(x==2)`
  failed when graded; doctest's `<BLANKLINE>` in trimmed reports. For Phase 5: Lab 0's demo test
  `check((numbers.item(0) == 1)` is invalid Python, which only `check_str` had hidden. Lab 0's
  `check(len(numbers))`, with no comparison, is another for Phase 5.
- **Fixed, 28 November 2026: a blank answer in grading.** A test such as
  `check(len(numbers) == 3)`, with `numbers` still `...`, showed Python's `TypeError` when graded,
  since a doctest evaluates the statement before `check` sees it. Now `check.rewrite` (cs104)
  rewrites a piece of code as the notebook does, into `check.statements('len(numbers) == 3')`,
  and otter 1.0.2 applies the graded `check`'s `rewrite`, when it has one, to each doctest
  example. The rehearsal now says "numbers is still ... : replace the ... in your answer", with
  the same scores. The toolbox's `otter` extra pins `v1.0.2`.

### Phase 4: thinkai on the foundation (one week)

1. Point `pyproject.toml` at the three new repositories.
2. Delete what moved, import it from `cs104`, and make `ThinkAIError` a subclass of the shared class.
3. Reduce `_table.py` to the restricted surface over the fork's `Table`.
4. Every thinkai test, the solved notebooks, lectures, and textbook build must pass with no change
   in output. Update `CLAUDE.md` and the design artifact where the layout notes change.

Progress, 28 November 2026 (thinkai branch `foundation`, not pushed):

- **Done, steps 1–4.** `pyproject.toml` pins `cs104-datascience@v1.0.1` and `cs104-toolbox@main`
  and requires Python 3.12 (decision 48). `ThinkAIError` is a `LibraryError`, and
  `install_handler` calls `set_mistakes('raise', error=ThinkAIError)` and adds thinkai's
  signatures and explanations to cs104's translations. `check` is `copy_of_check` under thinkai's
  name. `interact` and its controls are thin subclasses of `cs104.interaction` (decision 47).
  `_table.py` lets the fork raise its Table mistakes in the fork's wording (decision 49), and
  `distinguish` is the fork's. Removed from thinkai: `_error_box.py` and its tests, `test_check.py`,
  `_Count`, `_takes`, `HATCHES`, and `LINESTYLES`.
- **The red box has no documentation link in thinkai.** Students never see cs104, so cs104 gained
  `docs.show_links(False)` (`3be4e06`), and thinkai turns the links off.
- **Checks.** 736 of thinkai's tests pass. The one failure, `test_pages_can_be_finished`, needs
  node's `playwright`, which this machine lacks; it fails the same way before the change. The 26
  solved notebooks and 34 lectures pass under nbmake. The textbook rebuilds all 58 sections; their
  text outputs match the committed ones, except for torch's dated warning line, one `seed=None`
  sample meant to differ, and 7th-digit float noise in 9.4. The committed textbook is left as it
  was.
- **Updated:** thinkai's `CLAUDE.md`, and the design doc's notes on dependencies, `_errors.py`,
  `cs104`'s role, `check`, and Table mistakes.
- **Pushed** (28 November 2026).

Friction between thinkai and the new stack, assessed 28 November 2026 against thinkai before
Phase 4 (`d02c024`):

- **Same:** import time (1.33 s), the heavy libraries loaded, warnings (other libraries' were
  already silenced), and every error's message.
- **Fixed, three regressions:**
  - A scatter of large numbers gained ticks beyond the data and a wider axis. The merge had added
    `set_xticks` to `_vertical_x`; it now sets only the ticks in view (datascience `v1.0.2`). This
    affected CS104's charts too.
  - A misspelled method was headed `_NoSuchMethod`. cs104's box now names a course error by its
    first public class.
  - Full Details showed steps and file paths inside datascience and cs104. cs104 gained
    `_error_box.hide_frames(...)`, and thinkai hides both (decision 47).
- **Checked after the fixes:** the whole textbook rebuilt, every chart compared pixel by pixel.
  The only differences are noise: torch's dated warning, a `seed=None` sample, a 7th-digit float in
  9.4, and one dot moved by a pixel in 12.1.
- **Settled:** the floors stay at the versions tested (numpy 2.5.5, pandas 3.1.1, matplotlib
  3.11.2, scipy 1.18.1, IPython 9.19), at Stephen's word; thinkai's own floors for the packages it
  shares were raised to match. And thinkai checks the fork's marker before importing cs104, so the
  message for the wrong datascience names thinkai: "thinkai needs the course's version of
  datascience, but another one is installed. Install thinkai again, then restart the kernel."

### Phase 5: CS104 materials (Spring and Summer 2027)

1. Regenerate every lab, prelab, and project's tests with the new otter and `check`.
2. Run every solved notebook and lecture against the new stack and fix what differs.
3. Build the Gradescope autograder for each assignment and grade a saved set of real submissions,
   comparing scores with the originals.
4. Update the course's conda environment file to the three new URLs.

Progress, 28 November 2026 (course branch `foundation`, `main` of `stephenfreund/cs104`):

- **Step 1.** `tools/migrate_checks.py` rewrote all 115 uses of `approx` and `between` (decision 27,
  as corrected). The Makefile and `util/verify-solutions.py` freeze with `cs104.freeze`, and
  `util/nbfreezer` is gone. Lab 0's two broken tests are fixed; lab01 imports numpy (the old cs104
  exported `np` by accident).
- **Step 2.** Every solution notebook grades in full on both stacks (17 of 17, old stack in the
  `cs104-hub` env built from the course lockfile). The lectures run, apart from
  `11-student-survey` (no setup cell, as before), `31-kmeans` (left out), and `31-wrap-up` (its
  `!pip install` cells replace the environment's packages, so it is kept out of automated runs).
- **Step 3** (synthetic submissions, decision 52, `util/compare-stacks.py`): 481 submissions; 474
  score the same on both stacks. Of the other 7, five are chance in simulation questions (lab06,
  lab07, lab08: the old stack disagrees with itself when regraded), and two (pre07, pre09) are an
  old-otter quirk the new one fixes: otter 4 ran a notebook twice, dropping cells that raised, so a
  question could be graded against a later cell's value of the same name.
- **Found and fixed in cs104's `check`:** a chain over an array (`-200 <= gains <= 200`) raised;
  `check(x != ...)`, the labs' test that an answer was filled in, always failed.
- **Step 4.** `sitedata/config.yaml`, `requirements.in` (one environment, decision 57), the
  new-semester checklist, and the wrap-up lecture name the new repositories; every assignment's
  `python_version` is 3.12. The toolbox is still `@main` until `v1.0.0` (decision 53).
- **The site** was built with Jupyter Book 2 (decisions 57-62), then put back to the old site on
  jupyter-book 1.0.4 (decision 63). The JB2 build found two things that stay fixed: `animate(f, gen)` with a generator function had
  broken in Phase 3 (fixed in cs104), and mystmd stops at an unmarked error where jupyter-book
  0.13 allowed every error, so four teaching errors are marked `# RAISES_EXCEPTION`; a scan by
  execution status finds no other error in any lecture. The in-class and public versions
  `nblecture` makes are byte for byte as before.
- **The toolbox is tagged `v1.0.0`** (decision 53); thinkai, the course configuration, and the
  wrap-up lecture pin it, and the course lockfile is refrozen from the tagged packages.

### Keeping current afterwards

Once a year, in early summer: merge upstream into each fork, run the tests, and re-read
`SYNCING.md`. The datascience sync will conflict in the plot code each time (decision 2); the otter
sync should be clean if the features stay in their own small commits.

## Open questions

1. ~~Is the "exponential slowdown bug" (old fork commit `4c6db049`) still present in otter 7.0.0?~~
   **No.** The bug was catastrophic backtracking in `solution_assignment_regex`
   (`otter/assign/solutions.py`), which blanks the right side of `x = ...  # SOLUTION`. On a
   `# SOLUTION` line with a long name and no `=`, matching time grew about fourfold per two
   characters (0.6 s for a 20-character name). Our fix added the lookahead `(?=[^\w.])`.
   Upstream made the same change in `f5d8d133` ("fix #634", 15 June 2023, released in v4.3.3), so
   the old fork had been running upstream's version since its July 2023 fork point, and 7.0.0 has
   it too. Timed on 7.0.0's regex: 0.01 ms for a 20-character name, 33 ms for 2,000. It matches
   the fork's results on ordinary lines and also blanks `d[k] = 5  # SOLUTION`, which ours did not.
2. ~~The exact mechanism of the warn-or-raise switch.~~ Settled by decision 22.
