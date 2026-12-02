"""Build the Teams submission with automatic official-source first launch."""
import json
from datetime import date
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from scripts.package_local import delivery_files


def main():
    root = Path(__file__).resolve().parents[1]
    out = root / "dist/teams"
    out.mkdir(parents=True, exist_ok=True)
    final = out / "Streamlit_20000_TSAPI_ALEX_BDML2.zip"
    tmp = final.with_suffix(".tmp")
    with ZipFile(tmp, "w", ZIP_DEFLATED, compresslevel=3) as archive:
        for name in delivery_files(root):
            if not name.startswith("data/"):
                archive.write(root / name, name)
        archive.writestr("scripts/__init__.py", "")
        archive.write(Path(__file__), "scripts/package_teams.py")
        archive.writestr("official-download.json", json.dumps(dict(first_year=2007, last_year=date.today().year)))
    if tmp.stat().st_size >= 500_000_000:
        raise ValueError("Submission exceeds 500 MB.")
    tmp.replace(final)
    print(final, final.stat().st_size, flush=True)


if __name__ == "__main__":
    main()
