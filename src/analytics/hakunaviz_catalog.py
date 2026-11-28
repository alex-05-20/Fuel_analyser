"""Discover locally available fields without reading station or price records."""
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


class FieldCatalog:
    def __init__(self, root):
        self.directory = Path(root) / "data" / "cleaned"

    def path(self, source, year=None):
        if source == "current" and year is None:
            return self.directory / "current.parquet"
        if source == "historical" and type(year) is int and 1000 <= year <= 9999:
            return self.directory / "historical" / f"{year}.parquet"
        raise ValueError("Select the current snapshot or a four-digit archive year.")

    def fields(self, source, year=None):
        path = self.path(source, year)
        label = source if year is None else f"{source} {year}"
        try:
            schema = pq.read_schema(path)
        except (OSError, pa.ArrowInvalid) as error:
            raise ValueError(f"Local dataset unavailable: {label}.") from error
        return {field.name: str(field.type) for field in schema}

    def require(self, source, year, names):
        fields = self.fields(source, year)
        missing = sorted(set(names).difference(fields))
        if missing:
            label = source if year is None else f"{source} {year}"
            raise ValueError(f"Fields unavailable: {', '.join(missing)} ({label}).")
        return {name: fields[name] for name in names}


def decode_nested(value):
    """Keep valid empty containers distinct from missing or malformed data."""
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str):
        return None
    try:
        parsed = json.loads(value)
    except ValueError:
        return None
    return parsed if isinstance(parsed, (list, dict)) else None
