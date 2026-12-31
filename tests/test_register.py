"""The register scripts are tested on a few made-up units."""
import io

import pandas as pd
import pytest

from register_export import UNIT_COLUMNS, is_wanted_unit, read_rows
from solar_units import award_group, clean

XML = """<?xml version="1.0"?><EinheitenSolar>
<EinheitSolar><EinheitMastrNummer>A</EinheitMastrNummer><Bundesland>1403</Bundesland>
<ArtDerSolaranlage>852</ArtDerSolaranlage></EinheitSolar>
<EinheitSolar><EinheitMastrNummer>B</EinheitMastrNummer><Bundesland>1403</Bundesland>
<ArtDerSolaranlage>853</ArtDerSolaranlage></EinheitSolar>
<EinheitSolar><EinheitMastrNummer>C</EinheitMastrNummer><Bundesland>1409</Bundesland>
<ArtDerSolaranlage>852</ArtDerSolaranlage></EinheitSolar>
</EinheitenSolar>"""


def test_only_ground_mounted_units_in_bavaria_are_kept():
    rows = read_rows(io.BytesIO(XML.encode()), "EinheitSolar", UNIT_COLUMNS, is_wanted_unit)
    assert [row["EinheitMastrNummer"] for row in rows] == ["A"]


@pytest.mark.parametrize(
    "has_award, number, group",
    [
        (True, "SOL22-3/001", "old rules"),
        (True, "SOL23-1/001", "new rules"),
        (True, "sol 23-1/001", "new rules"),
        (True, "SOL20-7/011; SOL21-1/002", "old rules"),
        (True, "SOL22-3/001; SOL23-1/001", "both"),
        (True, "", "unclear award"),
        (True, "xxx11-1/111", "unclear award"),
        (False, "", "no award"),
    ],
)
def test_award_group_follows_the_year_of_the_award(has_award, number, group):
    assert award_group(has_award, number) == group


def test_planned_units_are_dropped():
    raw = pd.DataFrame(
        {name: [None, None] for name in [*UNIT_COLUMNS, "AusschreibungZuschlag", "Zuschlagsnummer"]}
    )
    raw["EinheitMastrNummer"] = ["built", "planned"]
    raw["Inbetriebnahmedatum"] = ["2021-05-01", None]
    assert list(clean(raw)["unit_id"]) == ["built"]
