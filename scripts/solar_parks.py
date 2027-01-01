"""Merge solar units into parks and keep the large ones on former farmland or grassland."""
import argparse
from pathlib import Path

import geopandas as gpd
import pandas as pd
from sklearn.cluster import DBSCAN

from boundary import municipalities
from land_use import FARMLAND, land_use_at, read_land_use
from solar_units import FIRST_YEAR_OF_NEW_RULES, MIN_KW, STUDY_YEARS, award_group

# Kotthoff et al. (arXiv 2304.10581) accept the same distance when they check this register.
MAX_OUTSIDE_M = 1500
# Dunnett et al. 2020 (10.1038/s41597-020-0469-8) find 200 to 400 m and use 400 m.
MERGE_M = 400
# EEG § 24 (2): plants started within 24 consecutive calendar months count as one.
MERGE_MONTHS = 24


def read_units(path):
    """Units with coordinates as points in EPSG:25832."""
    units = pd.read_csv(path, dtype={"municipality_key": str}, parse_dates=["start_date"])
    units = units[units["lon"].notna()]
    points = gpd.points_from_xy(units["lon"], units["lat"], crs="EPSG:4326")
    return gpd.GeoDataFrame(units, geometry=points).to_crs("EPSG:25832")


def near_own_municipality(units, areas):
    """True if a unit lies in the municipality it is registered in, or close to it."""
    own_area = gpd.GeoSeries(areas.geometry.reindex(units["municipality_key"]).values, units.index)
    return units.distance(own_area) <= MAX_OUTSIDE_M


def building_phase(start_dates):
    """Number the building phases of one place. Needs sorted dates."""
    months = start_dates.dt.year * 12 + start_dates.dt.month
    first, phase, phases = months.iloc[0], 0, []
    for month in months:
        if month - first >= MERGE_MONTHS:
            first, phase = month, phase + 1
        phases.append(phase)
    return pd.Series(phases, start_dates.index)


def merge_units(units, distance_m=MERGE_M):
    """Units close to each other in space and time become one park."""
    units = units.sort_values(["start_date", "unit_id"])
    # With min_samples=1 every unit belongs to a place, also one without neighbours.
    place = DBSCAN(eps=distance_m, min_samples=1).fit_predict(units.get_coordinates())
    phase = units.groupby(place, group_keys=False)["start_date"].apply(building_phase)
    units = units.assign(place=place, phase=phase, awarded=units["award_group"] != "no award")

    # The park gets the coordinates of its largest unit, which is a place from the register.
    units = units.sort_values(["capacity_kw", "unit_id"], ascending=[False, True])
    parks = units.groupby(["place", "phase"]).agg(
        park_id=("unit_id", "first"),
        municipality=("municipality", "first"),
        lon=("lon", "first"),
        lat=("lat", "first"),
        former_use=("former_use", lambda values: values.iloc[0]),
        start_date=("start_date", "min"),
        capacity_kw=("capacity_kw", "sum"),
        units=("unit_id", "size"),
        awarded=("awarded", "any"),
        award_numbers=("award_number", lambda numbers: "; ".join(numbers.dropna().unique())),
        geometry=("geometry", "first"),
    )
    parks["award_group"] = [
        award_group(awarded, numbers)
        for awarded, numbers in zip(parks["awarded"], parks["award_numbers"])
    ]
    parks["year"] = parks["start_date"].dt.year
    parks = parks.drop(columns="awarded").sort_values(["start_date", "park_id"])
    return gpd.GeoDataFrame(parks, crs=units.crs).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--units", type=Path, default=Path("data/solar/solar_units.csv"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--merge-distance", type=float, default=MERGE_M)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    units = read_units(args.units)
    near = near_own_municipality(units, municipalities())
    parks = merge_units(units[near], args.merge_distance)
    study = parks[parks["year"].between(*STUDY_YEARS)]
    large = study[study["capacity_kw"] >= MIN_KW].copy()
    large["land_use"] = land_use_at(large, read_land_use(large.total_bounds))
    large["farmland"] = large["land_use"].isin(FARMLAND)
    kept = large[large["farmland"]].drop(columns=["geometry", "farmland"])
    kept.round({"capacity_kw": 1}).to_csv(args.out / "solar_parks.csv", index=False)

    wrong = units[~near & units["start_date"].dt.year.between(*STUDY_YEARS)]
    wrong = wrong[wrong["capacity_kw"] >= MIN_KW]
    wrong_training = (wrong["start_date"].dt.year < FIRST_YEAR_OF_NEW_RULES).sum()
    print(f"{len(wrong)} units of at least {MIN_KW} kW dropped, {wrong_training} from training years: "
          f"more than {MAX_OUTSIDE_M} m outside their municipality")
    small_share = 1 - large["capacity_kw"].sum() / study["capacity_kw"].sum()
    print(f"{len(study)} parks built from {STUDY_YEARS[0]} to {STUDY_YEARS[1]}, "
          f"{len(study) - len(large)} below {MIN_KW} kW with {small_share:.1%} of the capacity")
    print(f"{len(large)} large parks, {len(kept)} of them on former farmland or grassland")
    print(large["land_use"].value_counts().to_string())
    print(pd.crosstab(large["year"], large["farmland"], margins=True))
    print(pd.crosstab(kept["year"], kept["award_group"], margins=True))
    training = large[large["year"] < FIRST_YEAR_OF_NEW_RULES]
    print("Training parks: former use in the register, and on farmland in the map")
    print(pd.crosstab(training["former_use"].fillna("missing"), training["farmland"]))


if __name__ == "__main__":
    main()
