"""The course's maps: states, countries, and Hopkins Forest plots."""

import pytest
from datascience import Table, make_array

from cs104 import Countries, HopkinsForest, LibraryError, States

MAPS = [
    (States, make_array("MA", "NY")),
    (Countries, make_array("usa", "FRA")),
    (HopkinsForest, make_array("p00-1", "p1339")),
]


@pytest.mark.parametrize("kind,places", MAPS)
def test_a_map_of_values(kind, places):
    table = Table().with_columns("place", places, "count", make_array(3, 5))
    assert kind.map_table(table) is not None
    assert kind.map_table(table, palette="Greens") is not None


@pytest.mark.parametrize("kind,places", MAPS)
def test_map_table_explains_the_table_it_needs(kind, places):
    with pytest.raises(LibraryError, match="at least two columns"):
        kind.map_table(Table().with_columns("place", places))
    with pytest.raises(LibraryError, match="first column passed to map_table must contain strings"):
        kind.map_table(Table().with_columns("count", make_array(3, 5), "place", places))
    with pytest.raises(LibraryError, match="second column passed to map_table must contain numeric values"):
        kind.map_table(Table().with_columns("place", places, "name", places))


def test_map_table_is_a_static_method():
    table = Table().with_columns("place", make_array("MA"), "count", make_array(3))
    assert States().map_table(table) is not None
