"""Draw the map of the training parks and the yearly number of all parks."""
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

from boundary import bavaria
from solar_units import FIRST_YEAR_OF_NEW_RULES

PARKS = Path("results/solar_parks.csv")
FIGURE = Path("figures/solar_parks.png")
TRAINING_COLOR, TEST_COLOR = "#1F5A94", "#D9730D"


def draw_map(axis, training):
    bavaria().plot(ax=axis, color="#F2F2F2", edgecolor="#808080", linewidth=0.8)
    points = gpd.points_from_xy(training["lon"], training["lat"], crs="EPSG:4326")
    points = gpd.GeoSeries(points).to_crs("EPSG:25832")
    points.plot(ax=axis, color=TRAINING_COLOR, markersize=10, alpha=0.7, linewidth=0)
    # A 50 km scale bar. The map is in metres.
    x, y = axis.get_xlim()[0] + 15_000, axis.get_ylim()[0] + 15_000
    axis.plot([x, x + 50_000], [y, y], color="black", linewidth=2)
    axis.text(x + 25_000, y + 5_000, "50 km", ha="center")
    axis.set_axis_off()
    axis.set_title(f"{len(training)} training parks, built 2018 to 2022", loc="left")


def draw_years(axis, training, test):
    groups = [(training, TRAINING_COLOR, None, "training"), (test, TEST_COLOR, "//", "test")]
    for parks, color, hatch, label in groups:
        years = parks["year"].value_counts().sort_index()
        bars = axis.bar(years.index, years, color=color, hatch=hatch, edgecolor="white", label=label)
        axis.bar_label(bars)
    axis.set_title("Parks by year of the first unit", loc="left")
    axis.set_ylabel("Number of parks")
    axis.legend(frameon=False, loc="upper left")


def main():
    parks = pd.read_csv(PARKS)
    is_training = parks["year"] < FIRST_YEAR_OF_NEW_RULES
    training, test = parks[is_training], parks[~is_training]

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, (map_axis, year_axis) = plt.subplots(1, 2, figsize=(10, 5), layout="constrained")
    # The places of the test parks stay unseen until the final test.
    draw_map(map_axis, training)
    draw_years(year_axis, training, test)
    fig.supxlabel("Data: Marktstammdatenregister © Bundesnetzagentur; CLC5 2015 and VG250 "
                  "© GeoBasis-DE / BKG (2026), data changed; dl-de/by-2-0", fontsize=8)
    FIGURE.parent.mkdir(exist_ok=True)
    fig.savefig(FIGURE, dpi=200)


if __name__ == "__main__":
    main()
