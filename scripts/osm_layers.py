"""Cut roads, railways and power grid out of the OSM file of Germany.

Keeps Bavaria plus a 20 km margin, because the nearest motorway or substation
of a point at the border can lie on the other side of it.
"""
import argparse
import json
from pathlib import Path

import geopandas as gpd
import osmium
from osmium.filter import GeoInterfaceFilter, TagFilter

from boundary import bavaria
from download import RAW, check_md5, download

URL = "https://download.openstreetmap.fr/extracts/europe/germany"
GERMANY = RAW / "germany.osm.pbf"
SMALL = RAW / "germany_layers.osm.pbf"
MARGIN_M = 20_000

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
    """Drop ways that lose nodes because the OSM file ends at the German border."""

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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("data/osm"))
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)

    download(f"{URL}.osm.pbf", GERMANY)
    check_md5(GERMANY, f"{URL}.osm.pbf.md5")
    keep_wanted_tags(GERMANY, SMALL)

    area = bavaria().union_all().buffer(MARGIN_M)
    counts = {}
    for name in LAYERS:
        layer = clip_to(read_layer(name, SMALL), area)
        layer.to_file(out / "osm_bavaria.gpkg", layer=name)
        counts[name] = len(layer)
        print(f"{name}: {len(layer)} objects, {layer.length.sum() / 1000:.0f} km")

    with osmium.io.Reader(str(GERMANY)) as reader:
        data_date = reader.header().get("osmosis_replication_timestamp")
    info = {
        "source": f"{URL}.osm.pbf",
        "data_date": data_date,
        "licence": "ODbL 1.0, (c) OpenStreetMap contributors",
        "area": f"Bavaria (VG250) plus {MARGIN_M // 1000} km, Germany only",
        "crs": "EPSG:25832",
        "objects": counts,
    }
    (out / "osm_bavaria.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main()
