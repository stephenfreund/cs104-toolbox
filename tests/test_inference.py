"""cs104.inference: simulation, permutation tests, bootstrapping, and linear regression.

Tests only: inference.py itself is kept as it is (decision 46)."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest
from datascience import Plot, Table, make_array

from cs104 import (
    abs_difference_of_means, bootstrap_statistic, confidence_interval, empirical_pvalue,
    line_predictions, linear_regression, mean_squared_error, pearson_correlation, permutation_sample,
    plot_regression_and_residuals, plot_regression_line_and_mse_heat, plot_residuals,
    plot_scatter_with_line, r2_score, residuals, simulate, simulate_permutation_statistic,
    simulate_sample_statistic,
)


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


@pytest.fixture
def line():
    """Points exactly on y = 2x + 1."""
    x = make_array(0.0, 1, 2, 3, 4)
    return Table().with_columns("x", x, "y", 2 * x + 1)


@pytest.fixture
def groups():
    return Table().with_columns(
        "group", make_array("a", "a", "b", "b"),
        "value", make_array(1.0, 3, 10, 14),
    )


# Simulation


def test_simulate_calls_the_function_each_trial():
    calls = []

    def one_outcome():
        calls.append(1)
        return len(calls)

    assert list(simulate(one_outcome, 4)) == [1, 2, 3, 4]


def test_simulate_sample_statistic():
    outcomes = simulate_sample_statistic(lambda n: np.arange(n), 5, np.sum, 3)
    assert list(outcomes) == [10, 10, 10]


def test_empirical_pvalue_counts_at_least_as_large():
    assert empirical_pvalue(make_array(1, 2, 3, 4), 3) == 0.5
    assert empirical_pvalue(make_array(1, 2, 3, 4), 5) == 0


# Permutation tests


def test_permutation_sample_shuffles_the_group_labels(groups):
    np.random.seed(0)
    shuffled = permutation_sample(groups, "group")
    assert shuffled.labels == ("group", "value", "Shuffled Label")
    assert sorted(shuffled.column("Shuffled Label")) == ["a", "a", "b", "b"]
    assert list(shuffled.column("value")) == [1, 3, 10, 14]


def test_abs_difference_of_means(groups):
    assert abs_difference_of_means(groups, "group", "value") == 10  # |2 - 12|
    with pytest.raises(ValueError, match='The column "values" is not in the table'):
        abs_difference_of_means(groups, "group", "values")


def test_simulate_permutation_statistic(groups):
    np.random.seed(0)
    statistics = simulate_permutation_statistic(groups, "group", "value", 20)
    assert len(statistics) == 20
    # Every way to split the four values into two pairs differs by one of these.
    assert set(statistics) <= {10.0, 1.0, 3.0}


# Bootstrapping


def test_confidence_interval_takes_the_middle():
    assert list(confidence_interval(95, np.arange(1, 101))) == [3, 98]
    assert list(confidence_interval(50, np.arange(1, 101))) == [25, 75]


def test_bootstrap_statistic_resamples():
    np.random.seed(0)
    assert list(bootstrap_statistic(make_array(5, 5, 5), np.mean, 4)) == [5, 5, 5, 5]
    sample = make_array(1, 2, 3, 4)
    statistics = bootstrap_statistic(sample, np.max, 50)
    assert len(statistics) == 50 and set(statistics) <= {1, 2, 3, 4}


def test_bootstrap_statistic_needs_an_array():
    with pytest.raises(ValueError, match="must be a sample represented as an array, not a value of type list"):
        bootstrap_statistic([1, 2, 3], np.mean, 3)


# Linear regression


def test_pearson_correlation(line):
    assert pearson_correlation(line, "x", "y") == pytest.approx(1)
    flipped = line.with_columns("y", -line.column("y"))
    assert pearson_correlation(flipped, "x", "y") == pytest.approx(-1)


def test_line_predictions():
    assert list(line_predictions(2, 1, make_array(0, 1, 2))) == [1, 3, 5]


def test_mean_squared_error_and_residuals(line):
    assert mean_squared_error(line, "x", "y", 2, 1) == 0
    assert mean_squared_error(line, "x", "y", 2, 2) == 1  # every prediction one too high
    assert list(residuals(line, "x", "y", 2, 2)) == [-1, -1, -1, -1, -1]


def test_linear_regression_finds_the_line(line):
    a, b = linear_regression(line, "x", "y")
    assert (a, b) == (pytest.approx(2, abs=1e-4), pytest.approx(1, abs=1e-4))


def test_r2_score(line):
    assert r2_score(line, "x", "y", 2, 1) == pytest.approx(1)
    assert r2_score(line, "x", "y", 0, line.column("y").mean()) == pytest.approx(0)


# Plots


def test_the_plots_return_plots(line):
    assert isinstance(plot_scatter_with_line(line, "x", "y", 2, 1), Plot)
    assert isinstance(plot_residuals(line, "x", "y", 2, 1), Plot)
    assert isinstance(plot_regression_and_residuals(line, "x", "y", 2, 1), Plot)


@pytest.mark.parametrize("show_mse", [None, "2d", "3d"])
def test_the_mse_picture(line, show_mse):
    spaces = dict(a_space=np.linspace(0, 4, 9), b_space=np.linspace(-1, 3, 9))
    assert isinstance(plot_regression_line_and_mse_heat(line, "x", "y", 2, 1, show_mse=show_mse, **spaces), Plot)
