"""
Prepare a CS104 master notebook for otter assign: the course's build step, moved here from the
course repository's util/nbfreezer/nbfreeze.py (decision 45).

It fills in the course config ($course_id, $requirements, ...), expands the shorthand (# BQ,
# ES;BT, ...), numbers questions and parts and shows their points, adds the house style and
the "Written Answer" prompts, inserts snippets, freezes the cells students shouldn't edit, and
turns each test cell's directives (# HIDDEN, # SUBMIT_ONLY, # FAILURE:, # SUCCESS:) into otter's
TEST CONFIG. Unlike nbfreeze, it leaves check(...) as it is, and writes a message only where the
master gives one, so that otter shows check's own explanation (decisions 8, 13, 43-45).

Usage: python -m cs104.freeze config.yaml master.ipynb output.ipynb
"""

import argparse
import ast
import json
from textwrap import *

import yaml


def newCell(source, cell_type="raw"):
    return {"cell_type": cell_type, "metadata": {}, "source": source}


def rawCell(line):
    return newCell([line], "raw")


def htmlCell(line):
    return newCell([line], "markdown")


def freezeNonSolutionCells(nb):
    inSolution = False
    for cell in nb["cells"]:
        if "metadata" not in cell:
            cell["metadata"] = {}
        metaData = cell["metadata"]
        metaData["deletable"] = False
        if not inSolution and "editable" not in metaData:
            metaData["editable"] = False

        source = cell["source"]
        firstLine = source[0].strip()
        if firstLine == "# BEGIN SOLUTION" or firstLine == "# BEGIN PROMPT":
            inSolution = True
        elif firstLine == "# END SOLUTION" or firstLine == "# END PROMPT":
            inSolution = False


# start is begin solution cell
def needsPrompt(start, nb):
    index = nb["cells"].index(start)
    for cell in nb["cells"][index + 1 :]:
        source = cell["source"]
        firstLine = source[0].strip()
        if firstLine == "# END SOLUTION":
            return False
        elif cell["cell_type"] == "markdown":
            return True


def insertPromptsForManualWritten(nb):
    nbb = nb.copy()
    newCells = []
    inManual = False
    hasPrompt = False
    needsPromptAtEnd = False

    def hr():
        return htmlCell('<hr style="margin:0; border: 1px solid #FFBE0A;"/>')

    def ans():
        return newCell(
            [
                "<hr style=\"margin:0; border: 1px solid #FFBE0A;\"/><font color='#FFBE0A'>Written Answer:</font>"
            ],
            cell_type="markdown",
        )

    for cell in nb["cells"]:
        source = cell["source"]
        firstLine = source[0].strip()
        if firstLine == "# BEGIN QUESTION":
            inManual = source[1].strip() == "manual: True"
            hasPrompt = False
            needsPromptAtEnd = False
        elif firstLine == "# BEGIN PROMPT":
            newCells += [ans()]
            hasPrompt = True
        elif firstLine == "# END PROMPT":
            newCells += [hr()]
        elif (
            firstLine == "# BEGIN SOLUTION" and needsPrompt(cell, nb) and not hasPrompt
        ):
            newCells += [
                ans(),
                rawCell("# BEGIN PROMPT"),
                htmlCell("_Type your answer here, replacing this text._\n"),
                rawCell("# END PROMPT"),
                hr(),
            ]

        newCells += [cell]

    nbb["cells"] = newCells
    return nbb


def countHidden(nb):
    print()
    print()
    print(f"  {'PART':>15s} | PUB. | HIDDEN")
    inTests = False
    currentQuestion = 0
    currentPart = 0
    tests = None
    hidden = None
    for cell in nb["cells"]:
        source = cell["source"]
        firstLine = source[0].strip()
        if firstLine.startswith("## "):
            currentQuestion += 1
            currentPart = 0
        elif firstLine.startswith("#### Part"):
            currentPart += 1
        elif firstLine == "# BEGIN TESTS":
            inTests = True
            tests = 0
            hidden = 0
        elif firstLine == "# END TESTS":
            name = f"p{currentQuestion}.{currentPart}"
            if tests == None or tests == 0:
                print(f"  {name:>15s} |      |")
            else:
                print(f"  {name:>15s} | {tests - hidden:>4d} | {hidden:>4d}")
            inTests = False
            tests = None
            hidden = None
        elif inTests:
            tests += 1
            if "hidden:          True\n" in source:
                hidden += 1


def _as_otter_writes_it(lines):
    """
    A test's code as otter assign will write it into the test file (Python's own spelling, from
    ast.unparse), so that what check prints when the master runs, such as "✅ x == 2", is what it
    prints when the test is graded. Code that isn't valid Python is left for otter to report.
    """
    code = "".join(lines)
    try:
        spelled = ast.unparse(ast.parse(code))
    except SyntaxError:
        return lines
    return [line + "\n" for line in spelled.split("\n")]


def configTests(nb):
    inTests = False
    for cell in nb["cells"]:
        source = cell["source"]
        firstLine = source[0].strip()
        if firstLine == "# BEGIN TESTS":
            inTests = True
        elif firstLine == "# END TESTS":
            inTests = False
        elif inTests:
            if "# BEGIN TEST CONFIG" not in firstLine:
                test_config = dict()
                new_source = []
                for line in source:
                    if line.startswith("# HIDDEN"):
                        test_config["hidden"] = True
                    elif line.startswith("# SUBMIT_ONLY"):
                        test_config["submit_only"] = True
                    elif line.startswith("# FAILURE:") or line.startswith("# MESSAGE:"):
                        test_config["failure_message"] = line[
                            (line.index(":") + 1) :
                        ].strip()
                    elif line.startswith("# SUCCESS:"):
                        test_config["success_message"] = line[
                            (line.index(":") + 1) :
                        ].strip()
                    else:
                        new_source += [line]
                assert len(new_source) > 0, "Empty test cell"
                new_source = _as_otter_writes_it(new_source)

                # Messages only where the master gives one; otherwise otter shows check's own.
                messages = "".join(
                    f"{key}: {json.dumps(test_config[key])}\n"
                    for key in ("failure_message", "success_message")
                    if key in test_config
                )
                config_part = (
                    '""" # BEGIN TEST CONFIG\n'
                    f"hidden:          {test_config.get('hidden', False)}\n"
                    f"submit_only:     {test_config.get('submit_only', False)}\n"
                    + messages
                    + '""" # END TEST CONFIG'
                )
                cell["source"] = [
                    x + "\n" for x in config_part.split("\n")
                ] + new_source


macros = {
    "# EQ": "# END QUESTION",
    "# BS": "# BEGIN SOLUTION",
    "# ES": "# END SOLUTION",
    "# BT": "# BEGIN TESTS",
    "# ET": "# END TESTS",
}


def computePointsAndUpdateNumbering(nb, pointsPerPart):
    currentQuestion = 0
    currentPart = 0
    counts = {}
    inComment = False

    for cell in nb["cells"]:
        if len(cell["source"]) > 0:
            firstLine = cell["source"][0].strip()

            if inComment:
                if firstLine.startswith("# END COMMENT"):
                    inComment = False
                continue

            if firstLine.startswith("# BEGIN COMMENT"):
                inComment = True
                continue

            # if firstLine.startswith("## *"):
            #     newTitle = f"## {firstLine[4:]}"
            #     cell["source"][0] = newTitle
            if firstLine.startswith("## "):
                currentQuestion += 1
                currentPart = 0
                counts[currentQuestion] = 0
                if len(firstLine) < 4 or not firstLine[3].isnumeric():
                    newTitle = f"## {currentQuestion}. {firstLine[3:]}"
                    cell["source"][0] = newTitle
            elif firstLine.startswith("#### Part"):
                currentPart += 1
                if len(firstLine) < 11 or not firstLine[10].isnumeric():
                    cell["source"][
                        0
                    ] = f"#### Part {currentQuestion}.{currentPart} {firstLine[10:]}"
            elif firstLine.startswith("# BQ"):
                currentPoints = pointsPerPart
                parts = firstLine.split(" ")
                if len(parts) > 2:
                    currentPoints = int(parts[2])
                counts[currentQuestion] += currentPoints
    return counts


def expandMacros(nb):
    print()
    print(f"  {'PART':>15s} | AUTO | MANUAL")
    pointsPerPart = yaml.load(
        "".join(nb["cells"][0]["source"]), Loader=yaml.FullLoader
    )["generate"].get("points", 1)
    pointsForQuestions = computePointsAndUpdateNumbering(nb, pointsPerPart)
    totalAutoPoints = 0
    totalManualPoints = 0
    nbb = nb.copy()
    newCells = []
    currentQuestion = 0
    currentPart = 0
    inEditable = False
    inComment = False

    for cell in nb["cells"]:
        if len(cell["source"]) == 0:
            continue

        firstLine = cell["source"][0].strip()

        if inComment:
            if firstLine.startswith("# END COMMENT"):
                inComment = False
            continue

        if firstLine.startswith("# BQ"):
            source = ["# BEGIN QUESTION\n"]
            manual = firstLine.startswith("# BQM")
            if manual:
                source.append("manual: True\n")
            parts = firstLine.split(" ")
            currentPoints = pointsPerPart
            if manual:
                source.append(f"points: 0\n")
                if len(parts) > 2:
                    currentPoints = int(parts[2])
            else:
                if len(parts) > 2:
                    currentPoints = int(parts[2])
                    source.append(f"points: {parts[2]}\n")
                else:
                    source.append(f"points: {pointsPerPart}\n")
            name = f"p{currentQuestion}.{currentPart}"
            source.append(f"name: {name}\n")
            newCell = cell | {"source": source}
            newCells += [newCell]
            if manual:
                print(f"  {name:>15s} |      | {currentPoints:>4d}")
                totalManualPoints += currentPoints
            else:
                print(f"  {name:>15s} | {currentPoints:>4d} | ")
                totalAutoPoints += currentPoints
        elif firstLine.startswith("# ES;BT"):
            newCells += [rawCell("# END SOLUTION"), rawCell("# BEGIN TESTS")]
        elif firstLine.startswith("# ES;EQ"):
            newCells += [rawCell("# END SOLUTION"), rawCell("# END QUESTION")]
        elif firstLine.startswith("# ET;EQ"):
            newCells += [rawCell("# END TESTS"), rawCell("# END QUESTION")]
        elif firstLine.startswith("# BEGIN EDITABLE"):
            inEditable = True
        elif firstLine.startswith("# END EDITABLE"):
            inEditable = False
        elif firstLine.startswith("# BEGIN COMMENT"):
            inComment = True
        elif firstLine[:4] in macros:
            newCell = cell | {"source": [macros[firstLine[:4]] + "\n"]}
            newCells += [newCell]
        elif firstLine.startswith("## "):
            currentQuestion += 1
            currentPart = 1
            newCell = cell.copy()
            if firstLine[3].isdigit():
                if currentQuestion in pointsForQuestions:
                    pts = pointsForQuestions[currentQuestion]
                else:
                    pts = pointsPerPart
                newCell["source"][0] = (
                    newCell["source"][0].strip()
                    + (f" ({pts} pts)\n" if pts > 0 else "")
                    + "\n"
                )
            newCells += [
                htmlCell(
                    '<hr style="margin-bottom: 0px; padding:0; border: 2px solid #500082;"/>\n'
                ),
                newCell,
            ]
        elif firstLine.startswith("#### Part"):
            currentPart += 1
            newCell = cell.copy()
            newCell["source"][0] = (
                newCell["source"][0].strip() + f" ({currentPoints} pts)\n"
            )
            newCells += [newCell]
        else:
            newCell = cell.copy()
            if inEditable:
                newCell["metadata"]["editable"] = True
            newCells += [newCell]

    nbb["cells"] = newCells
    # print(json.dumps(nbb,indent=2))
    print(f"  {'Total':>15s} | {totalAutoPoints:>4d} | {totalManualPoints:>4d}")
    print("   " + ("-" * 28))
    print(f"  {'Combined Total':>15s} | {(totalAutoPoints+totalManualPoints):>4d} | ")
    print()
    return nbb


def insertSnippets(nb, snippets):
    for cell in nb["cells"]:
        if cell["cell_type"] == "raw":
            source = cell["source"]
            firstLine = source[0].strip()
            if firstLine.startswith("#"):
                firstLine = firstLine[1:].strip()
                if firstLine in snippets:
                    snippet = snippets[firstLine]
                    cell["cell_type"] = snippet["cell_type"]
                    cell["source"] = [
                        x + "\n" for x in dedent(snippet["source"].rstrip()).split("\n")
                    ]
                    if snippet["cell_type"] == "code":
                        cell["outputs"] = []
                        cell["execution_count"] = 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Prepare a CS104 master notebook for otter assign.")
    parser.add_argument("config")
    parser.add_argument("input")
    parser.add_argument("output")

    args = parser.parse_args(argv)

    with open(args.config, "r") as stream:
        config = yaml.safe_load(stream)

    nb = json.load(open(args.input))
    configSource = nb["cells"][0]["source"]
    for i in range(0, len(configSource)):
        for key, value in config["gradescope"].items():
            configSource[i] = configSource[i].replace("$" + key, str(value))

    nb = expandMacros(nb)
    nb = insertPromptsForManualWritten(nb)
    insertSnippets(nb, config["labs"])
    freezeNonSolutionCells(nb)
    configTests(nb)
    countHidden(nb)

    with open(args.output, "w") as outfile:
        outfile.write(json.dumps(nb, indent=2))


if __name__ == "__main__":
    main()
