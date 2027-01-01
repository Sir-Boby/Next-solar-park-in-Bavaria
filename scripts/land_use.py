"""Download the land use map CLC5 2015 (BKG) and look up the land use of points."""
import zipfile

import geopandas as gpd
import pandas as pd

from download import RAW, check_md5, download

URL = (
    "https://daten.gdz.bkg.bund.de/produkte/dlm/clc5_2015/aktuell/"
    "clc5_2015.utm32s.shape.zip"
)
ZIP = RAW / "clc5_2015.zip"
FOLDER = RAW / "clc5_2015.utm32s.shape"

# The renewable energy act (EEG § 37) names arable land and grassland. CLC5 calls them
# "non-irrigated arable land" and "pastures, meadows and other permanent grasslands".
FARMLAND = ["211", "231"]


def read_land_use(bounds):
    """Land use polygons (EPSG:25832) that touch the box given by bounds."""
    if not FOLDER.exists():
        download(URL, ZIP)
        check_md5(ZIP, URL + ".md5")
        with zipfile.ZipFile(ZIP) as archive:
            archive.extractall(RAW)
    files = sorted(FOLDER.glob("clc5/*.shp"))
    parts = [gpd.read_file(file, bbox=tuple(bounds), columns=["CLC15"]) for file in files]
    return pd.concat(parts, ignore_index=True).rename(columns={"CLC15": "land_use"})


def land_use_at(points, land_use):
    """Land use class of each point."""
    return gpd.sjoin(points[["geometry"]], land_use, predicate="within", how="left")["land_use"]
