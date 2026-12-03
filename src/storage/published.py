"""Read compact releases offline and fetch a single detailed archive on demand."""
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from src.storage.locking import publication_lock

DATASET = "A1ex-C/fuel-analyser-data"


def published(root):
    root = Path(root)
    if not (root / "published/manifest.json").is_file():
        return False
    # Interrupted legacy downloads can leave a snapshot and a few years behind.
    if not (root / "data/cleaned/current.parquet").is_file() or not (root / "data/quality/current.json").is_file():
        return True
    return any(
        not (root / f"data/cleaned/historical/{year}.parquet").is_file()
        or not (root / f"data/quality/{year}.json").is_file()
        for year in manifest(root)["years"]
    )


def data_dir(root):
    return Path(root) / ("published" if published(root) else "data")


def manifest(root):
    return json.loads((Path(root) / "published/manifest.json").read_text(encoding="utf-8"))


def history_files(root):
    folder = Path(root) / "data/cleaned/historical"
    if published(root):
        return [folder / f"{year}.parquet" for year in sorted(manifest(root)["years"])]
    return sorted(folder.glob("[0-9][0-9][0-9][0-9].parquet"))


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def detailed_archive(root, year):
    root = Path(root)
    year = str(int(year))
    if not published(root):
        return root / "data/cleaned/historical" / f"{year}.parquet"
    entry = manifest(root)["years"].get(year)
    if not entry:
        raise ValueError(f"No archive for {year}.")
    revision = entry.get("revision")
    if not revision:
        raise ValueError(f"Station details for {year} are still being published.")
    folder = root / "data/analytics/details" / revision
    target = folder / f"{year}.parquet"
    if target.is_file():
        return target
    folder.mkdir(parents=True, exist_ok=True)
    with publication_lock(folder / f"{year}.lock"):
        if target.is_file():
            return target
        with TemporaryDirectory(dir=folder) as tmp:
            work = Path(tmp)
            url = f"https://huggingface.co/datasets/{DATASET}/resolve/{revision}/v2/{year}/history.parquet"
            source = work / "history.parquet"
            with urlopen(url, timeout=120) as response, source.open("wb") as output:
                shutil.copyfileobj(response, output)
            if sha256(source) != entry["sha256"]:
                raise ValueError(f"Incomplete download for {year}. Please retry.")
            source.replace(target)
    return target
