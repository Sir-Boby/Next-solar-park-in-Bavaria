"""Download the VG250 administrative boundaries (BKG) and return the outline of Bavaria."""
import zipfile

import geopandas as gpd

from download import RAW, check_md5, download

URL = (
    "https://daten.gdz.bkg.bund.de/produkte/vg/vg250_ebenen_0101/aktuell/"
    "vg250_01-01.utm32s.gpkg.ebenen.zip"
)
ZIP = RAW / "vg250.zip"
GPKG = RAW / "vg250_ebenen_0101" / "DE_VG250.gpkg"


def bavaria():
    """Land area of Bavaria (EPSG:25832), without its part of Lake Constance."""
    if not GPKG.exists():
        download(URL, ZIP)
        check_md5(ZIP, URL + ".md5")
        with zipfile.ZipFile(ZIP) as archive:
            archive.extractall(RAW)
    states = gpd.read_file(GPKG, layer="vg250_lan")
    return states[(states["GEN"] == "Bayern") & (states["GF"] == 4)]


if __name__ == "__main__":
    outline = bavaria()
    print(f"Bavaria: {outline.area.sum() / 1e6:.0f} km2, {outline.crs}")
