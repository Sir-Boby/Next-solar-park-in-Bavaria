# Next solar park in Bavaria

Where will the next ground-mounted solar park in Bavaria be built, and does a model trained before the 2023 rule change still work after it?

Status: work in progress. The road, rail and power grid layers are ready. There are no model results yet.

The background of the question and the closest earlier studies are in [docs/question.md](docs/question.md).

## Method

1. Take solar parks of at least 750 kW in Bavaria from the official register (Marktstammdatenregister).
2. Compare them with random background points on farmland and grassland.
3. Describe every point with data from before construction: terrain, solar radiation, distances to roads, railways and the grid, and a satellite image from summer 2017.
4. Train on parks built from 2018 to 2022, with spatially separated validation.
5. Test on parks built from 2023 to 2025 and compare with a simple rule: closer to motorways and railways is better.

## Data

| Data | Source | Date | Licence |
|---|---|---|---|
| Roads, railways, power lines, substations | OpenStreetMap, [openstreetmap.fr extracts](https://download.openstreetmap.fr/extracts/europe/) of Germany, Austria, Czechia and Switzerland | 27 to 29 December 2026 | [ODbL 1.0](https://www.openstreetmap.org/copyright), © OpenStreetMap contributors |
| State boundary | [VG250](https://gdz.bkg.bund.de), © [BKG](https://www.bkg.bund.de) (2026) | 1 January 2026 | [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0) |

The data is not stored in this repository. The scripts download it.

## Run

Python 3.11 or newer. The first run downloads about 9 GB, needs about 10 GB of free disk space and takes 10 to 15 minutes after the download.

```
pip install -r requirements.txt
python scripts/osm_layers.py
```

The result is `data/osm/osm_bavaria.gpkg` with five layers: `motorway`, `main_road`, `railway`, `power_line` and `substation`.

## Design choices

- Roads, railways and grid are kept up to 50 km outside Bavaria, including the neighbouring countries. Leaving out features beyond the border makes distances too long ([Sadler et al. 2011](https://doi.org/10.1186/1476-072X-10-34)). There is no standard width, so the margin follows from the data: the longest distance from any place in Bavaria to its nearest motorway is about 46 km, and shorter for all other layers.

## Known limits so far

- The OSM data shows the network of 2026, not of the year each park was built. Some substations may have been built for a solar park.
