"""Build the compact GitHub release and publish detailed annual files separately."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from scripts.download_annual import fetch_year
from scripts.refresh_prices import download_snapshot
from src.analytics.home_data import year_data
from src.analytics.home_view import annual_station_coverage
from src.analytics.overview_data import load_year, signature
from src.pipeline import publish_snapshot
from src.processing.annual import prepare_year
from src.storage.published import DATASET, sha256


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def export_year(root, output, year):
    name = str(year)
    archive = root / f"data/cleaned/historical/{name}.parquet"
    stamp = signature(root, archive)
    summary = load_year(root, archive).copy()
    summary.pop("signature")
    filters = year_data(root, name, stamp)
    coverage = annual_station_coverage(root, name, stamp)
    if not summary["monthly"] or filters.empty or coverage.empty:
        raise ValueError(f"Missing indicators for {year}")
    folder = output / "years" / name
    write_json(folder / "overview.json", summary)
    filters.to_parquet(folder / "filters.parquet", index=False, compression="zstd")
    coverage.to_parquet(folder / "coverage.parquet", index=False, compression="zstd")
    report = output / "quality" / f"{name}.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / f"data/quality/{name}.json", report)
    return {"sha256": sha256(archive), "revision": None}


def export_current(root, output):
    for name in ("cleaned/current.parquet", "quality/current.json"):
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / "data" / name, destination)


def publish_year(api, root, output, year, current):
    from huggingface_hub import CommitOperationAdd

    raw = root / "data/raw/annual"
    raw.mkdir(parents=True, exist_ok=True)
    fetch_year(year, current, raw)
    archive = root / f"data/cleaned/historical/{year}.parquet"
    prepare_year(raw / f"{year}.zip", archive)
    entry = export_year(root, output, year)
    prefix = f"v2/{year}"
    files = {"history.parquet": archive, "quality.json": output / f"quality/{year}.json"}
    files.update({p.name: p for p in (output / f"years/{year}").iterdir() if p.name in {"overview.json", "filters.parquet", "coverage.parquet"}})
    operations = [CommitOperationAdd(path_in_repo=f"{prefix}/{name}", path_or_fileobj=path)
                  for name, path in files.items()]
    commit = api.create_commit(repo_id=DATASET, repo_type="dataset", operations=operations,
                               commit_message=f"Publish official fuel archive and summaries for {year}")
    entry["revision"] = commit.oid
    entry["final"] = year < current
    return entry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true", help="Seed summaries from prepared local files")
    parser.add_argument("--year", type=int, help="Publish one year on the Actions runner")
    parser.add_argument("--snapshot", action="store_true", help="Refresh the official snapshot")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = root / "published"
    current = datetime.now(timezone.utc).year
    if args.local:
        if (output / "manifest.json").exists():
            raise ValueError("A release already exists.")
        years = {}
        for year in range(2007, current + 1):
            print(f"Exporting {year}", flush=True)
            years[str(year)] = export_year(root, output, year)
        export_current(root, output)
        write_json(output / "manifest.json", {"years": years})
    elif args.year is not None:
        from huggingface_hub import HfApi
        year = args.year
        if not 2007 <= year <= current:
            raise ValueError("Invalid archive year")
        # Generate in a clean workspace even if a release is checked out.
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            for folder in ("src", "assets/maps"):
                shutil.copytree(root / folder, work / folder)
            entry = publish_year(HfApi(), work, output, year, current)
            write_json(output / f"years/{year}/entry.json", entry)
    elif args.snapshot:
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            download_snapshot(work / "current.csv")
            publish_snapshot(work / "current.csv", work)
            export_current(work, output)
        years = {}
        for year in range(2007, current + 1):
            folder = output / f"years/{year}"
            entry = json.loads((folder / "entry.json").read_text(encoding="utf-8"))
            if not entry["revision"] or not (output / f"quality/{year}.json").is_file():
                raise ValueError(f"Incomplete release for {year}")
            for name in ("overview.json", "filters.parquet", "coverage.parquet"):
                if not (folder / name).is_file():
                    raise ValueError(f"Missing {name} for {year}")
            years[str(year)] = entry
        write_json(output / "manifest.json", {"years": years})
    else:
        parser.error("Choose --local, --year or --snapshot")


if __name__ == "__main__":
    main()
