"""Download the source file (once), verify its checksum, and read it."""
from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

import pandas as pd

from . import config


def file_hash(path: Path, algorithm: str = "sha256") -> str:
    digest = hashlib.new(algorithm)
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(dest: Path = config.RAW_FILE, url: str = config.SOURCE_URL) -> Path:
    """Download the file if it is missing, then verify its checksum."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        print(f"Downloading {url}")
        tmp = dest.with_suffix(".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.replace(dest)
    actual = file_hash(dest)
    if actual != config.SOURCE_SHA256:
        raise ValueError(
            f"Checksum mismatch for {dest.name}: expected {config.SOURCE_SHA256}, got {actual}. "
            "Delete the file and run again."
        )
    return dest


def read_raw(path: Path = config.RAW_FILE) -> pd.DataFrame:
    # Read everything as text first; transform.py decides the real types.
    return pd.read_csv(path, dtype=str, keep_default_na=False)
