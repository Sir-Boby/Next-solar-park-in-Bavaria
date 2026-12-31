"""Download helpers shared by the data scripts."""
import hashlib
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

RAW = Path("data/raw")

# The BKG server sometimes drops connections for a few seconds.
session = requests.Session()
session.mount("https://", HTTPAdapter(max_retries=Retry(total=8, backoff_factor=1)))


def file_size(url):
    reply = session.head(url, allow_redirects=True, timeout=60)
    reply.raise_for_status()
    return int(reply.headers["Content-Length"])


def download(url, path):
    """Download url to path. An interrupted download continues where it stopped."""
    path.parent.mkdir(parents=True, exist_ok=True)
    done = path.stat().st_size if path.exists() else 0
    # Some servers answer a request beyond the end of the file with an error page.
    if done == file_size(url):
        return
    with session.get(url, headers={"Range": f"bytes={done}-"}, stream=True, timeout=60) as reply:
        reply.raise_for_status()
        mode = "ab" if reply.status_code == 206 else "wb"
        with open(path, mode) as file:
            for chunk in reply.iter_content(chunk_size=1 << 20):
                file.write(chunk)


def md5(path):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "md5").hexdigest()


def check_md5(path, md5_url):
    reply = session.get(md5_url, timeout=60)
    reply.raise_for_status()
    expected = reply.text.split()[0].lower()
    if md5(path) != expected:
        raise SystemExit(f"{path} does not match its md5. Delete it and run again.")
