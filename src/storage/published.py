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
    return (root / "published/manifest.json").is_file() and not (
        root / "data/cleaned/current.parquet"
    ).is_file()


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
    folder = root / "data/analytics/details" / (revision or "official")
    target = folder / f"{year}.parquet"
    if target.is_file():
        return target
    folder.mkdir(parents=True, exist_ok=True)
    with publication_lock(folder / f"{year}.lock"):
        if target.is_file():
            return target
        with TemporaryDirectory(dir=folder) as tmp:
            work = Path(tmp)
            if revision:
                url = f"https://huggingface.co/datasets/{DATASET}/resolve/{revision}/v2/{year}/history.parquet"
                source = work / "history.parquet"
                with urlopen(url, timeout=120) as response, source.open("wb") as output:
                    shutil.copyfileobj(response, output)
                if sha256(source) != entry["sha256"]:
                    raise ValueError(f"Incomplete download for {year}. Please retry.")
            else:
                # Only needed until the first publication of this year on the Hub.
                from datetime import date
                from scripts.download_annual import fetch_year
                from src.processing.annual import prepare_year

                fetch_year(int(year), date.today().year, work)
                source = work / "cleaned/historical" / f"{year}.parquet"
                prepare_year(work / f"{year}.zip", source)
            source.replace(target)
    return target
