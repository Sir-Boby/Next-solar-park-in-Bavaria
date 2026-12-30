"""Cut roads, railways and power grid around Bavaria out of the OSM country files.

The nearest motorway or substation of a point at the border can lie on the other
side of it. So the files of the neighbouring countries are included, and the
margin is larger than the longest nearest distance found inside Bavaria.
"""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import osmium
import pandas as pd
from osmium.filter import GeoInterfaceFilter, TagFilter

from boundary import bavaria
from download import RAW, check_md5, download

URL = "https://download.openstreetmap.fr/extracts/europe"
COUNTRIES = ["germany", "austria", "czech_republic", "switzerland"]
MARGIN_M = 50_000

LAYERS = {
    "motorway": [("highway", "motorway")],
    "main_road": [("highway", "trunk"), ("highway", "primary")],
    "railway": [("railway", "rail")],
    "power_line": [("power", "line")],
    "substation": [("power", "substation")],
}
COLUMNS = {
    "motorway": ["ref"],
    "main_road": ["highway", "ref"],
    "railway": ["usage", "service", "tracks", "electrified"],
    "power_line": ["voltage", "operator"],
    "substation": ["substation", "voltage", "operator", "start_date"],
}


class SkipCutWays:
    """Drop ways that lose nodes because an OSM country file ends at the border."""

    def way(self, way):
        return not all(node.location.valid() for node in way.nodes)


def keep_wanted_tags(source, target):
    """Copy only the objects of our layers, plus the nodes they are drawn with."""
    wanted = TagFilter(*[tag for tags in LAYERS.values() for tag in tags])
    with osmium.BackReferenceWriter(str(target), ref_src=str(source), overwrite=True) as writer:
        for obj in osmium.FileProcessor(str(source)).with_filter(wanted):
            writer.add(obj)


def read_layer(name, source):
    """Read one layer as a table in EPSG:25832, the metric system used by BKG."""
    wanted = TagFilter(*LAYERS[name])
    objects = osmium.FileProcessor(str(source)).with_locations()
    if name == "substation":
        objects = objects.with_areas(wanted)
    objects = objects.with_filter(wanted).with_filter(SkipCutWays())
    objects = objects.with_filter(GeoInterfaceFilter(tags=COLUMNS[name]))
    layer = gpd.GeoDataFrame.from_features(objects, crs="EPSG:4326")
    layer = layer.reindex(columns=[*COLUMNS[name], "geometry"]).to_crs("EPSG:25832")
    if name == "substation":
        layer = one_point_per_substation(layer)
    return layer


def one_point_per_substation(layer):
    """A fenced substation comes as an area and as its outline. Keep the area, as a point."""
    layer = layer[layer.geom_type != "LineString"].copy()
    layer["geometry"] = layer.centroid
    return layer


def clip_to(layer, area):
    return layer[layer.intersects(area)].clip(area).explode(ignore_index=True)


def prepare_country(country):
    """Download one country and reduce it to our layers. Returns the small file and its date."""
    full = RAW / f"{country}.osm.pbf"
    small = RAW / f"{country}_layers.osm.pbf"
    download(f"{URL}/{country}.osm.pbf", full)
    check_md5(full, f"{URL}/{country}.osm.pbf.md5")
    keep_wanted_tags(full, small)
    with osmium.io.Reader(str(full)) as reader:
        return small, reader.header().get("osmosis_replication_timestamp")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("data/osm"))
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)

    prepared = {country: prepare_country(country) for country in COUNTRIES}
    area = bavaria().union_all().buffer(MARGIN_M)
    counts = {}
    for name in LAYERS:
        parts = [clip_to(read_layer(name, small), area) for small, _ in prepared.values()]
        # Objects that cross a border are in the files of both countries.
        layer = pd.concat(parts, ignore_index=True).drop_duplicates("geometry")
        layer.to_file(out / "osm_bavaria.gpkg", layer=name)
        counts[name] = len(layer)
        print(f"{name}: {len(layer)} objects, {layer.length.sum() / 1000:.0f} km")

    info = {
        "source": f"{URL}/",
        "data_date": {country: date for country, (_, date) in prepared.items()},
        "licence": "ODbL 1.0, (c) OpenStreetMap contributors",
        "area": f"Bavaria (VG250) plus {MARGIN_M // 1000} km",
        "crs": "EPSG:25832",
        "objects": counts,
    }
    (out / "osm_bavaria.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main()
