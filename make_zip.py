"""Builds dist/border-wait.zip: the app, its ready-made data and every stored page, so it can also be rebuilt offline.

    python make_zip.py
"""
import pathlib
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
FILES = ["start.py", "app.py", "requirements-pipeline.txt", "README.md", "data/forecast_test.json"]
FOLDERS = ["app", "pipeline", "sql", "tests", "data/ref", "live/raw"]

files = [HERE / f for f in FILES]
for folder in FOLDERS:
    files += [p for p in sorted((HERE / folder).rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
out = HERE / "dist/border-wait.zip"
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in files:
        z.write(p, f"border-wait/{p.relative_to(HERE).as_posix()}")
print(f"{out} {out.stat().st_size / 2**20:.1f} MB, {len(files)} files")
