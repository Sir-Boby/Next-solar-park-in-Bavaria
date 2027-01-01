"""Download the VG250 administrative boundaries (BKG) and return Bavaria and its municipalities."""
import zipfile

import geopandas as gpd

from download import RAW, check_md5, download

URL = (
    "https://daten.gdz.bkg.bund.de/produkte/vg/vg250_ebenen_0101/aktuell/"
    "vg250_01-01.utm32s.gpkg.ebenen.zip"
)
ZIP = RAW / "vg250.zip"
GPKG = RAW / "vg250_ebenen_0101" / "DE_VG250.gpkg"


def read_land_areas(layer):
    """Read one layer (EPSG:25832), without the parts in Lake Constance."""
    if not GPKG.exists():
        download(URL, ZIP)
        check_md5(ZIP, URL + ".md5")
        with zipfile.ZipFile(ZIP) as archive:
            archive.extractall(RAW)
    areas = gpd.read_file(GPKG, layer=layer)
    return areas[areas["GF"] == 4]


def bavaria():
    states = read_land_areas("vg250_lan")
    return states[states["GEN"] == "Bayern"]


def municipalities():
    """Municipalities of Bavaria, with their official key (AGS) as index."""
    areas = read_land_areas("vg250_gem")
    return areas[areas["AGS"].str.startswith("09")].set_index("AGS")


if __name__ == "__main__":
    outline = bavaria()
    print(f"Bavaria: {outline.area.sum() / 1e6:.0f} km2, {outline.crs}")
