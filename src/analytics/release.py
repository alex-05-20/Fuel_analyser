"""Choose precomputed summaries or the original offline calculators."""
import json
from pathlib import Path
import pandas as pd
from src.analytics import home_data, overview_data
from src.storage.published import data_dir, manifest, published


def signature(root, path):
    if published(root):
        return json.dumps(manifest(root)["years"][Path(path).stem], sort_keys=True)
    return overview_data.signature(root, path)


def load_year(root, path):
    if published(root):
        file = data_dir(root) / "years" / Path(path).stem / "overview.json"
        return json.loads(file.read_text(encoding="utf-8"))
    return overview_data.load_year(root, path)


def year_data(root, year, stamp):
    if published(root):
        return pd.read_parquet(data_dir(root) / "years" / str(year) / "filters.parquet")
    return home_data.year_data(root, year, stamp)
