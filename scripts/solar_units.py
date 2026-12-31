"""Clean the ground-mounted solar units and sort them by the tender rules they were awarded under."""
import argparse
import re
from pathlib import Path

import pandas as pd

from register_export import UNITS

MIN_KW = 1000
STUDY_YEARS = (2018, 2025)
FIRST_YEAR_OF_NEW_RULES = 2023

# An award number names the tender and its year, for example SOL23-1/012. We found no
# official description of this format, so main() counts the units that contradict it.
AWARD_NUMBER = re.compile(r"\b(?:SOL|FFA|SDA|GEM|INN) ?(\d\d)-\d", re.IGNORECASE)

COLUMNS = {
    "EinheitMastrNummer": "unit_id",
    "NameDesSolarparks": "park_name",
    "Gemeinde": "municipality",
    "Gemeindeschluessel": "municipality_key",
    "Laengengrad": "lon",
    "Breitengrad": "lat",
    "Inbetriebnahmedatum": "start_date",
    "DatumEndgueltigeStilllegung": "end_date",
    "EinheitBetriebsstatus": "status",
    "Bruttoleistung": "capacity_kw",
    "GroesseDerInAnspruchGenommenenFlaecheInHektar": "area_ha",
    "VorherigerNutzungsartenbereichDerFlaeche": "former_use_group",
    "UeberwiegendeNutzungsartDerFlaecheVorErrichtung": "former_use",
    "Zuschlagsnummer": "award_number",
}


def award_years(number):
    return [2000 + int(year) for year in AWARD_NUMBER.findall(number)]


def award_group(has_award, number):
    """Sort a unit by the year of its award, not by the year it was built."""
    years = award_years(number)
    if not years:
        return "unclear award" if has_award or number else "no award"
    if min(years) >= FIRST_YEAR_OF_NEW_RULES:
        return "new rules"
    if max(years) < FIRST_YEAR_OF_NEW_RULES:
        return "old rules"
    return "both"


def clean(raw):
    """Keep units that were built and give the columns English names."""
    built = raw[raw["Inbetriebnahmedatum"].notna()]
    units = built[list(COLUMNS)].rename(columns=COLUMNS)
    units["award_group"] = [
        award_group(flag == "1", number)
        for flag, number in zip(built["AusschreibungZuschlag"], built["Zuschlagsnummer"].fillna(""))
    ]
    units["start_date"] = pd.to_datetime(units["start_date"])
    for column in ["lon", "lat", "capacity_kw", "area_ha"]:
        units[column] = units[column].astype(float)
    return units.sort_values(["start_date", "unit_id"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("data/solar"))
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(UNITS, dtype=str)
    units = clean(raw)
    units.to_csv(out / "solar_units.csv", index=False)

    print(f"{len(raw)} units, {len(units)} of them built")

    year = units["start_date"].dt.year.rename("year")
    awards = units["award_number"].dropna().map(award_years)
    awards = awards[awards.str.len() > 0]
    too_early = (year[awards.index] < awards.map(min)).sum()
    print(f"{too_early} of {len(awards)} units with an award started before the year in its number")

    study = units[year.between(*STUDY_YEARS)]
    large = study[study["capacity_kw"] >= MIN_KW]
    small_share = 1 - large["capacity_kw"].sum() / study["capacity_kw"].sum()
    print(f"{len(study)} built from {STUDY_YEARS[0]} to {STUDY_YEARS[1]}")
    print(f"{len(study) - len(large)} of these below {MIN_KW} kW, with {small_share:.1%} of the capacity")
    print(f"{large['lon'].isna().sum()} of the {len(large)} large units have no coordinates")
    print(f"{large['former_use'].isna().sum()} of the {len(large)} large units have no former land use")
    print(pd.crosstab(year, large["award_group"], margins=True))


if __name__ == "__main__":
    main()
