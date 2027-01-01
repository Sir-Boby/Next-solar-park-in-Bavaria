# Next solar park in Bavaria

Where will the next ground-mounted solar park in Bavaria be built, and does a model trained before the 2023 rule change still work after it?

Status: work in progress. The road, rail and power grid layers and the list of solar parks are ready. There are no model results yet.

The background of the question and the closest earlier studies are in [docs/question.md](docs/question.md).

## Method

1. Take solar parks of at least 1,000 kW on former farmland or grassland in Bavaria from the official register (Marktstammdatenregister).
2. Compare them with random background points on farmland and grassland.
3. Describe every point with data from before construction: terrain, solar radiation, distances to roads, railways and the grid, and a satellite image from summer 2016.
4. Train on parks built from 2018 to 2022, with spatially separated validation.
5. Test on parks built from 2023 to 2025 and compare with a simple rule: closer to motorways and railways is better.

## Data

| Data | Source | Date | Licence |
|---|---|---|---|
| Roads, railways, power lines, substations | OpenStreetMap, [openstreetmap.fr extracts](https://download.openstreetmap.fr/extracts/europe/) of Germany, Austria, Czechia and Switzerland | 27 to 29 December 2026 | [ODbL 1.0](https://www.openstreetmap.org/copyright), © OpenStreetMap contributors |
| Solar units and tender awards | [Marktstammdatenregister](https://www.marktstammdatenregister.de/MaStR/Datendownload), © Bundesnetzagentur | export of 1 October 2026 | [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) |
| Land use 2015 | [CLC5](https://daten.gdz.bkg.bund.de/produkte/dlm/clc5_2015/aktuell/), © GeoBasis-DE / [BKG](https://www.bkg.bund.de) (2026) | growing season of 2015 | [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) |
| State and municipality boundaries | [VG250](https://gdz.bkg.bund.de), © [BKG](https://www.bkg.bund.de) (2026) | 1 January 2026 | [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) |

The source data is not stored in this repository. The scripts download it. The list of parks in [results/solar_parks.csv](results/solar_parks.csv) is a changed extract of the register and the land use map.

## Run

Python 3.11 or newer.

```
pip install -r requirements.txt
python scripts/osm_layers.py
python scripts/register_export.py
python scripts/solar_units.py
python scripts/solar_parks.py
python scripts/plot_parks.py
```

- `osm_layers.py` downloads about 9 GB, needs about 10 GB of free disk space and takes 10 to 15 minutes after the download. The result is `data/osm/osm_bavaria.gpkg` with five layers: `motorway`, `main_road`, `railway`, `power_line` and `substation`.
- `register_export.py` downloads 3.2 GB. The server is slow (about 1 MB per second), so this takes about an hour, plus 5 minutes to read the file. An interrupted download continues when the script is started again. It keeps the ground-mounted units in Bavaria.
- `solar_units.py` writes `data/solar/solar_units.csv`, one row per unit that was built.
- `solar_parks.py` downloads 1.3 GB, needs about 6.5 GB of free disk space and writes `results/solar_parks.csv`, one row per park. It prints the counts below.
- `plot_parks.py` draws the figure below.

The tests need no data: `pip install pytest`, then `pytest`.

## Solar parks

![Map of the training parks and number of parks per year](figures/solar_parks.png)

The register lists units, and a park can have several. Units close to each other in space and time are merged. Of 2,005 parks built in Bavaria from 2018 to 2025, 1,303 have at least 1,000 kW, and 1,209 of these are on former farmland or grassland: 434 for training and 775 for testing. The map shows only the training parks, because the places of the test parks stay unseen until the final test.

| First unit | New rules (award from 2023) | Old rules (award up to 2022) | Both | No award | Award without a number | All |
|---|---|---|---|---|---|---|
| 2018 to 2022 | 0 | 369 | 9 | 53 | 3 | 434 |
| 2023 | 36 | 118 | 13 | 22 | 0 | 189 |
| 2024 | 166 | 45 | 12 | 36 | 0 | 259 |
| 2025 | 279 | 3 | 4 | 39 | 2 | 327 |

As a check, all ground-mounted units in operation on 30 June 2026 add up to 13.82 GW. [Fachagentur Wind und Solar](https://www.fachagentur-wind-solar.de/fileadmin/Veroeffentlichungen/Solar/Daten/FA_Wind_Solar_Photovoltaik-Situation_H1_2026.pdf) (p. 8) gives 13.80 GW for Bavaria, from the same register.

## Design choices and their limits

| Choice | Why | Limit |
|---|---|---|
| Roads, railways and grid up to 50 km outside Bavaria | Without them, distances near the border are too long ([Sadler et al. 2011](https://doi.org/10.1186/1476-072X-10-34)). The longest distance to a motorway is about 46 km | There is no standard width. It follows from our own data |
| Road, rail and grid data of December 2026 for all years | OpenStreetMap has a building date for almost no substation (37 of 23,921) | Some substations may be newer than the park, or built for it. The model can then see something that did not exist yet |
| Register export of 1 October 2026 | It is a fixed file, so the result can be repeated. New units must be registered within one month ([MaStRV § 5](https://www.gesetze-im-internet.de/mastrv/__5.html)) | Owners enter the data themselves. Late or wrong entries are possible |
| Only parks of at least 1,000 kW | Similar studies start at about 1 MW ([Wu et al. 2026](https://doi.org/10.1088/1748-9326/ae5faa)) | The results say nothing about smaller parks. This leaves out 702 of the 2,005 parks built from 2018 to 2025, with 4.5 % of the capacity |
| Capacity is the sum of the modules, not of the inverters | The renewable energy act counts it this way ([Bundesnetzagentur](https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/ErneuerbareEnergien/Solaranlagen/weitereFragen_table.html)) | The same limit on inverter capacity would select different parks |
| Old or new tender rules by the year in the award number | The year of construction is not enough: 166 of the 775 test parks have only awards from before 2023 | No official description of the number was found. It fits our data: none of the 1,982 units with an award started before the year in its number |
| Parks from innovation tenders count like other tender parks | They combine solar with storage or another source, but must meet the same land rules ([InnAusV § 6](https://www.gesetze-im-internet.de/innausv/__6.html), [EEG § 37](https://www.gesetze-im-internet.de/eeg_2014/__37.html)) | Storage may change which place a developer chooses. 31 of the 481 test parks with only new awards have an innovation award |
| Units up to 400 m apart are one park | One park often has several units. [Dunnett et al. 2020](https://doi.org/10.1038/s41597-020-0469-8) find a suitable distance of 200 to 400 m for solar farms and use 400 m | There is no single best distance. With 200 m there are 464 training parks, not 434. Two neighbouring parks can become one |
| They must also start within 24 calendar months | The renewable energy act counts plants as one under this condition ([EEG § 24 (2)](https://www.gesetze-im-internet.de/eeg_2014/__24.html)) | A later extension counts as a new park, although its place follows from the old one. The act also allows up to 2 km and asks for the same municipality, which is not used here |
| The size limit applies to the merged park | The same rule of the act is used for the size of a plant | It depends on the merging distance |
| A unit may lie at most 1,500 m outside its registered municipality | [Kotthoff et al. 2023](https://arxiv.org/abs/2304.10581) use this distance to check the same register | 63 units of at least 1,000 kW are dropped, 43 of them from the training years. Wrong coordinates inside the municipality are not found |
| A park is one point, the coordinates of its largest unit | The register has one coordinate per unit and no area | Distances are measured from one point of a large area |
| Only parks on former farmland or grassland (CLC5 classes 211 and 231) | Parks and background points then come from the same kind of land. The renewable energy act names these two uses ([EEG § 37](https://www.gesetze-im-internet.de/eeg_2014/__37.html)) | The results say nothing about parks on former military, landfill, industrial or commercial land. This leaves out 94 of 1,303 parks. The filter is not perfect: the register names another former use for 19 training parks, and the map still keeps 10 of them |
| Land use map of 2015 for all points | It shows the land before every park in the study | Later changes are not seen. Areas under about 5 ha are not mapped separately, and the 2015 map was calculated back from the 2018 map |
