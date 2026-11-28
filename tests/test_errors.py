"""Python's errors in plain words, for any function, and the hooks a course package adds."""

import pytest
from datascience import Table

from cs104 import errors
from cs104.errors import explain_python_error


def raised(call):
    with pytest.raises(TypeError) as error:
        call()
    return explain_python_error(TypeError, error.value)


def test_a_table_method_given_too_few_values():
    message = raised(lambda: Table().relabeled("a"))
    assert message == "relabeled also needs: new_label. Call it like this: relabeled(label, new_label)."


def half(amount):
    """A function as a student writes one, in a notebook's namespace."""
    return amount / 2


def test_a_students_own_function(monkeypatch):
    import __main__

    monkeypatch.setattr(__main__, "half", half, raising=False)
    assert raised(lambda: half(1, 2)) == "half was given 2 values, which is too many. Call it like this: half(amount)."
    assert raised(lambda: half(size=2)) == "half has no option called size=. Call it like this: half(amount)."


def test_an_unknown_function_is_left_to_python():
    def nobody_knows_me(x):
        return x

    assert raised(lambda: nobody_knows_me()) is None


def test_a_course_package_adds_its_own(monkeypatch):
    monkeypatch.setattr(errors, "_signature_sources", [])
    monkeypatch.setattr(errors, "_explanations", [])

    errors.add_signatures(lambda owner, name: "Model(table, target)" if name == "Model" else None)
    errors.add_explanations(
        lambda etype, evalue: "Course words." if "special" in str(evalue) else None)
    error = TypeError("Model() missing 2 required positional arguments: 'table' and 'target'")
    assert explain_python_error(TypeError, error) == (
        "Model also needs: table, target. Call it like this: Model(table, target).")
    assert explain_python_error(ValueError, ValueError("something special")) == "Course words."
    errors.add_explanations(errors._explanations[0])  # adding twice keeps one
    assert len(errors._explanations) == 1
