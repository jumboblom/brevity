"""Build the platform-independent payload used by the desktop updater."""
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from updater import ASSET, CORE, VERSION, archive_path, version

ROOT = Path(__file__).resolve().parent


def build(directory, tag):
    parsed = version(tag)
    if not parsed:
        raise ValueError("Expected a release version like v0.1.1")
    directory.mkdir(parents=True, exist_ok=True)
    output = directory / ASSET
    with ZipFile(output, "w", ZIP_DEFLATED) as package:
        for name in sorted(CORE):
            package.write(ROOT / name, name)
        for path in sorted((ROOT / "assets").rglob("*")):
            if path.is_file():
                name = path.relative_to(ROOT).as_posix()
                archive_path(name)
                package.write(path, name)
        package.writestr(VERSION, ".".join(map(str, parsed)) + "\n")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("--output", type=Path, default=Path("dist"))
    options = parser.parse_args()
    print(build(options.output, options.version))
