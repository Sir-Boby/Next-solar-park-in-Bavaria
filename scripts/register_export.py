"""Take the ground-mounted solar units in Bavaria out of the official register (MaStR)."""
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd

from download import RAW, download

# A fixed quarterly export, because the daily export is replaced every day.
URL = "https://download.marktstammdatenregister.de/Stichtag/Gesamtdatenexport_20261001_26.1.zip"
ZIP = RAW / "mastr_20261001.zip"
UNITS = RAW / "register_units.csv"

# Codes from Katalogwerte.xml in the export.
BAVARIA = "1403"
GROUND_MOUNTED = "852"

UNIT_COLUMNS = [
    "EinheitMastrNummer",
    "EegMaStRNummer",
    "NameDesSolarparks",
    "Gemeinde",
    "Gemeindeschluessel",
    "Laengengrad",
    "Breitengrad",
    "Inbetriebnahmedatum",
    "InbetriebnahmedatumAmAktuellenStandort",
    "DatumEndgueltigeStilllegung",
    "EinheitBetriebsstatus",
    "Bruttoleistung",
    "GroesseDerInAnspruchGenommenenFlaecheInHektar",
    "VorherigerNutzungsartenbereichDerFlaeche",
    "UeberwiegendeNutzungsartDerFlaecheVorErrichtung",
    "ZusaetzlicheMerkmaleDerFlaecheUndDerAktuellenFlaechennutzung",
]
# These columns hold a code number. The export has a list with the text for each code.
CODED_COLUMNS = [
    "EinheitBetriebsstatus",
    "VorherigerNutzungsartenbereichDerFlaeche",
    "UeberwiegendeNutzungsartDerFlaecheVorErrichtung",
]
AWARD_COLUMNS = ["EegMaStRNummer", "AusschreibungZuschlag", "Zuschlagsnummer"]


def read_rows(file, tag, columns, wanted):
    """Read one large XML file entry by entry and keep the entries we want."""
    rows = []
    events = ET.iterparse(file, events=("start", "end"))
    _, root = next(events)
    for event, element in events:
        if event == "end" and element.tag == tag:
            if wanted(element):
                rows.append({name: element.findtext(name) for name in columns})
            root.clear()  # otherwise the whole file stays in memory
    return rows


def read_table(archive, table, tag, columns, wanted):
    """A table is split into numbered files, for example EinheitenSolar_1.xml."""
    rows = []
    for name in archive.namelist():
        if name.startswith(table + "_"):
            with archive.open(name) as file:
                rows += read_rows(file, tag, columns, wanted)
    return pd.DataFrame(rows, columns=columns)


def read_code_texts(archive):
    with archive.open("Katalogwerte.xml") as file:
        return {row.findtext("Id"): row.findtext("Wert") for row in ET.parse(file).getroot()}


def is_wanted_unit(unit):
    return (
        unit.findtext("Bundesland") == BAVARIA
        and unit.findtext("ArtDerSolaranlage") == GROUND_MOUNTED
    )


def main():
    download(URL, ZIP)
    with zipfile.ZipFile(ZIP) as archive:
        units = read_table(archive, "EinheitenSolar", "EinheitSolar", UNIT_COLUMNS, is_wanted_unit)
        plants = set(units["EegMaStRNummer"].dropna())
        awards = read_table(
            archive,
            "AnlagenEegSolar",
            "AnlageEegSolar",
            AWARD_COLUMNS,
            lambda plant: plant.findtext("EegMaStRNummer") in plants,
        )
        texts = read_code_texts(archive)
    for column in CODED_COLUMNS:
        units[column] = units[column].map(texts)
    units = units.merge(awards, on="EegMaStRNummer", how="left", validate="many_to_one")
    units.to_csv(UNITS, index=False)
    print(f"{len(units)} ground-mounted units in Bavaria, saved to {UNITS}")


if __name__ == "__main__":
    main()
