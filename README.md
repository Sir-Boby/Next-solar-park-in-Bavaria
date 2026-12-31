# Next solar park in Bavaria

Where will the next ground-mounted solar park in Bavaria be built, and does a model trained before the 2023 rule change still work after it?

Status: work in progress. The road, rail and power grid layers and the list of ground-mounted solar units are ready. There are no model results yet.

The background of the question and the closest earlier studies are in [docs/question.md](docs/question.md).

## Method

1. Take solar parks of at least 1,000 kW in Bavaria from the official register (Marktstammdatenregister).
2. Compare them with random background points on farmland and grassland.
3. Describe every point with data from before construction: terrain, solar radiation, distances to roads, railways and the grid, and a satellite image from summer 2016.
4. Train on parks built from 2018 to 2022, with spatially separated validation.
5. Test on parks built from 2023 to 2025 and compare with a simple rule: closer to motorways and railways is better.

## Data

| Data | Source | Date | Licence |
|---|---|---|---|
| Roads, railways, power lines, substations | OpenStreetMap, [openstreetmap.fr extracts](https://download.openstreetmap.fr/extracts/europe/) of Germany, Austria, Czechia and Switzerland | 27 to 29 December 2026 | [ODbL 1.0](https://www.openstreetmap.org/copyright), © OpenStreetMap contributors |
| Solar units and tender awards | [Marktstammdatenregister](https://www.marktstammdatenregister.de/MaStR/Datendownload), © Bundesnetzagentur | export of 1 October 2026 | [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) |
| State boundary | [VG250](https://gdz.bkg.bund.de), © [BKG](https://www.bkg.bund.de) (2026) | 1 January 2026 | [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) |

The data is not stored in this repository. The scripts download it.

## Run

Python 3.11 or newer.

```
pip install -r requirements.txt
python scripts/osm_layers.py
python scripts/register_export.py
python scripts/solar_units.py
```

- `osm_layers.py` downloads about 9 GB, needs about 10 GB of free disk space and takes 10 to 15 minutes after the download. The result is `data/osm/osm_bavaria.gpkg` with five layers: `motorway`, `main_road`, `railway`, `power_line` and `substation`.
- `register_export.py` downloads 3.2 GB. The server is slow (about 1 MB per second), so this takes about an hour, plus 5 minutes to read the file. An interrupted download continues when the script is started again. It keeps the ground-mounted units in Bavaria.
- `solar_units.py` writes `data/solar/solar_units.csv`, one row per unit that was built, and prints the counts below.

The tests need no data: `pip install pytest`, then `pytest`.

## Solar units so far

A unit is one entry in the register. A park can have several entries, and these are not merged yet. Of 6,968 ground-mounted units built in Bavaria up to September 2026, 3,390 were built from 2018 to 2025, and 1,558 of these have at least 1,000 kW:

| Built | New rules (award from 2023) | Old rules (award up to 2022) | No award | Award without a number |
|---|---|---|---|---|
| 2018 to 2022 | 0 | 483 | 61 | 6 |
| 2023 | 62 | 167 | 31 | 0 |
| 2024 | 214 | 58 | 53 | 0 |
| 2025 | 352 | 5 | 64 | 2 |

All ground-mounted units in operation on 30 June 2026 add up to 13.82 GW, 7.7 % more than at the end of 2025. [Fachagentur Wind und Solar](https://www.fachagentur-wind-solar.de/fileadmin/Veroeffentlichungen/Solar/Daten/FA_Wind_Solar_Photovoltaik-Situation_H1_2026.pdf) (p. 8) gives 13.80 GW and 7.7 % for Bavaria, from the same register.

## Design choices and their limits

| Choice | Why | Limit |
|---|---|---|
| Roads, railways and grid up to 50 km outside Bavaria | Without them, distances near the border are too long ([Sadler et al. 2011](https://doi.org/10.1186/1476-072X-10-34)). The longest distance to a motorway is about 46 km | There is no standard width. It follows from our own data |
| Road, rail and grid data of December 2026 for all years | OpenStreetMap has a building date for almost no substation (37 of 23,921) | Some substations may be newer than the park, or built for it. The model can then see something that did not exist yet |
| Register export of 1 October 2026 | It is a fixed file, so the result can be repeated. New units must be registered within one month ([MaStRV § 5](https://www.gesetze-im-internet.de/mastrv/__5.html)) | Owners enter the data themselves. Late or wrong entries are possible |
| Only parks of at least 1,000 kW | Similar studies start at about 1 MW ([Wu et al. 2026](https://doi.org/10.1088/1748-9326/ae5faa)) | The results say nothing about smaller parks. Of the units built from 2018 to 2025, 1,832 are below 1,000 kW, with 10.5 % of the capacity. Some of them can be parts of larger parks |
| Capacity is the sum of the modules, not of the inverters | The renewable energy act counts it this way ([Bundesnetzagentur](https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/ErneuerbareEnergien/Solaranlagen/weitereFragen_table.html)) | The same limit on inverter capacity would select different parks |
| Old or new tender rules by the year in the award number | The year of construction is not enough: 230 units of at least 1,000 kW built from 2023 to 2025 have an award from before 2023 | No official description of the number was found. It fits our data: none of the 1,982 units with an award started before the year in its number |
