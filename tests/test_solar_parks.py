"""Merging and the two location checks are tested on a few made-up units."""
import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point, box

from land_use import land_use_at
from solar_parks import merge_units, near_own_municipality


def make_units(*rows):
    """Each row: distance in metres from the first unit, start date, capacity, award number."""
    table = pd.DataFrame(rows, columns=["x", "start_date", "capacity_kw", "award_number"])
    table["start_date"] = pd.to_datetime(table["start_date"])
    table["unit_id"] = [f"unit{number}" for number in range(len(table))]
    table["award_group"] = table["award_number"].map(lambda number: "old" if number else "no award")
    table[["municipality", "former_use", "lon", "lat"]] = ["Town", "arable", 11.0, 49.0]
    points = gpd.points_from_xy(600_000 + table["x"], [5_400_000] * len(table))
    return gpd.GeoDataFrame(table, geometry=points, crs="EPSG:25832")


@pytest.mark.parametrize("distance, parks", [(400, 1), (401, 2)])
def test_units_up_to_400_m_apart_are_one_park(distance, parks):
    units = make_units([0, "2020-01-01", 600, None], [distance, "2020-01-01", 600, None])
    assert len(merge_units(units)) == parks


@pytest.mark.parametrize("second_start, parks", [("2021-12-31", 1), ("2022-01-01", 2)])
def test_units_within_24_calendar_months_are_one_park(second_start, parks):
    units = make_units([0, "2020-01-15", 600, None], [50, second_start, 600, None])
    assert len(merge_units(units)) == parks


def test_park_has_summed_capacity_first_date_and_largest_unit():
    units = make_units([0, "2020-05-01", 400, None], [100, "2020-03-01", 700, "SOL19-1/001"])
    park = merge_units(units).iloc[0]
    assert (park["capacity_kw"], park["units"], park["park_id"]) == (1100, 2, "unit1")
    assert park["start_date"] == pd.Timestamp("2020-03-01")
    assert park["geometry"] == Point(600_100, 5_400_000)
    assert park["award_group"] == "old rules"


def test_park_with_old_and_new_awards_is_marked():
    units = make_units([0, "2023-05-01", 900, "SOL22-1/1"], [9, "2024-03-01", 900, "SOL23-1/1"])
    assert merge_units(units)["award_group"].tolist() == ["both"]


def test_unit_far_from_its_municipality_is_found():
    units = make_units([0, "2020-01-01", 1, None], [2400, "2020-01-01", 1, None],
                       [2600, "2020-01-01", 1, None])
    units["municipality_key"] = "09000001"
    square = box(599_000, 5_399_000, 601_000, 5_401_000)
    areas = gpd.GeoDataFrame(geometry=[square], index=["09000001"], crs="EPSG:25832")
    assert near_own_municipality(units, areas).tolist() == [True, True, False]


def test_land_use_outside_the_map_is_empty():
    units = make_units([0, "2020-01-01", 1, None], [500, "2020-01-01", 1, None])
    field = box(599_900, 5_399_900, 600_100, 5_400_100)
    land_use = gpd.GeoDataFrame({"land_use": ["211"]}, geometry=[field], crs="EPSG:25832")
    found = land_use_at(units, land_use)
    assert found[0] == "211" and pd.isna(found[1])
