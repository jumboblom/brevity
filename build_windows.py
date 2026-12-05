"""Build portable Brevity ZIP files with official Windows Python runtimes."""
import argparse
import hashlib
import io
from pathlib import Path
import urllib.request
from zipfile import ZIP_DEFLATED, ZipFile

PYTHON_VERSION = "3.15.1"
CHECKSUMS = {
    "amd64": "352e232f25b5120508f11a6dfc1bd9076d3e70c30977d552a63338838c2ae8fb",
    "arm64": "f652bba7398abbccbba28b60175c2f22587b3f205a2686998d68a06b2605f57c",
}
SOURCE = Path(__file__).resolve().parent
FILES = ("desktop.py", "updater.py", "release-version.txt", "server.py", "connections.py", "figures.py", "local_ai.py", "materials.py", "index.html", "README.md", "Start Brevity.cmd")


def build(architecture, destination, runtime):
    if runtime:
        data = runtime.read_bytes()
    else:
        filename = f"python-{PYTHON_VERSION}-embed-{architecture}.zip"
        url = f"https://www.python.org/ftp/python/{PYTHON_VERSION}/{filename}"
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != CHECKSUMS[architecture]:
        raise ValueError("The Python runtime does not match the official release checksum.")
    suffix = "x64" if architecture == "amd64" else "arm64"
    output = destination / f"Brevity-Windows-{suffix}.zip"
    with ZipFile(io.BytesIO(data)) as embedded, ZipFile(output, "w", ZIP_DEFLATED) as zip_file:
        for name in FILES:
            if name.endswith(".cmd"):
                command = (SOURCE / name).read_text(encoding="ascii")
                zip_file.writestr(f"Brevity/{name}", command.replace("\n", "\r\n"))
            else:
                zip_file.write(SOURCE / name, f"Brevity/{name}")
        for directory in ("assets", "docs"):
            for path in sorted((SOURCE / directory).rglob("*")):
                if path.is_file():
                    relative = path.relative_to(SOURCE).as_posix()
                    zip_file.write(path, f"Brevity/{relative}")
        for name in embedded.namelist():
            content = embedded.read(name)
            if name.endswith("._pth"):
                # Let the embedded interpreter import Brevity from the parent directory.
                content += b"\r\n..\r\n"
            zip_file.writestr(f"Brevity/runtime/{name}", content)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("architecture", choices=CHECKSUMS)
    parser.add_argument("--output", type=Path, default=Path("dist"))
    parser.add_argument("--runtime", type=Path, help="Use a previously downloaded official embed ZIP.")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    print(build(args.architecture, args.output, args.runtime))
