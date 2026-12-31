"""The OSM layers are tested on a tiny map file with one object per tag."""
import pandas as pd
import pytest

from osm_layers import LAYERS, read_layer

WAYS = [
    # id, nodes, tags
    (10, [1, 2], {"highway": "motorway", "ref": "A 9"}),
    (11, [1, 2], {"highway": "motorway_link"}),
    (12, [1, 3], {"highway": "trunk"}),
    (13, [2, 3], {"highway": "primary"}),
    (14, [1, 2], {"highway": "secondary"}),
    (15, [1, 2], {"railway": "rail"}),
    (16, [1, 2], {"railway": "tram"}),
    (17, [1, 2], {"power": "line"}),
    (18, [1, 2], {"power": "minor_line"}),
    (19, [1, 2, 3, 1], {"power": "substation"}),
    (20, [1, 99], {"highway": "motorway"}),  # node 99 is missing, as at a border
]


@pytest.fixture
def osm_file(tmp_path):
    nodes = [(1, 48.0, 11.0), (2, 48.0, 11.01), (3, 48.01, 11.01)]
    xml = '<osm version="0.6">'
    for number, lat, lon in nodes:
        xml += f'<node id="{number}" version="1" lat="{lat}" lon="{lon}"/>'
    for number, refs, tags in WAYS:
        xml += f'<way id="{number}" version="1">'
        xml += "".join(f'<nd ref="{ref}"/>' for ref in refs)
        xml += "".join(f'<tag k="{key}" v="{value}"/>' for key, value in tags.items())
        xml += "</way>"
    path = tmp_path / "tiny.osm"
    path.write_text(xml + "</osm>")
    return path


def test_each_layer_has_only_its_own_objects(osm_file):
    counts = {name: len(read_layer(name, osm_file)) for name in LAYERS}
    assert counts == {
        "motorway": 1,  # without the motorway_link and the cut way
        "main_road": 2,
        "railway": 1,
        "power_line": 1,
        "substation": 1,
    }


def test_fenced_substation_is_one_point(osm_file):
    assert list(read_layer("substation", osm_file).geom_type) == ["Point"]


def test_object_in_two_country_files_counts_once(osm_file):
    twice = pd.concat([read_layer("motorway", osm_file)] * 2)
    assert len(twice.drop_duplicates("geometry")) == 1
