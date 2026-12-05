"""Stage verified Brevity release payloads for the next desktop launch."""
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import tempfile
import threading
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import BadZipFile, ZipFile

REPOSITORY = "jumboblom/brevity"
ASSET = "Brevity-update.zip"
LIMIT = 16 * 1024 * 1024
CORE = frozenset({"index.html", "server.py", "connections.py", "figures.py", "local_ai.py", "materials.py"})
VERSION = "release-version.txt"
HOSTS = {"api.github.com", "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"}
VERSION_PATTERN = re.compile(r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


def version(value):
    match = VERSION_PATTERN.fullmatch(value.strip())
    return tuple(map(int, match.groups())) if match else None


def allowed_url(url):
    address = urlsplit(url)
    return address.scheme == "https" and address.netloc in HOSTS


class ReleaseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed_url(newurl):
            raise ValueError("Unexpected update redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, limit):
    if not allowed_url(url):
        raise ValueError("Unexpected update URL")
    req = Request(url, headers={"User-Agent": "Brevity desktop updater", "Accept": "application/vnd.github+json"})
    with build_opener(ReleaseRedirect()).open(req, timeout=8) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Update exceeds the download limit")
    return data


def archive_path(name):
    path = PurePosixPath(name)
    if str(path) != name or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", name):
        raise ValueError("Invalid update path")
    if any(part in (".", "..") for part in path.parts):
        raise ValueError("Invalid update path")
    if name not in CORE | {VERSION} and (
        path.parts[0] != "assets" or len(path.parts) < 2
        or (path.suffix not in {".css", ".js", ".woff2", ".png", ".ico", ".icns", ".md"} and path.name != "LICENSE")
    ):
        raise ValueError("Unexpected update file")
    return path


def stage(payload, digest, expected, destination):
    if hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError("Update checksum mismatch")
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / (".".join(map(str, expected)))
    if (target / VERSION).is_file():
        return target
    temporary = Path(tempfile.mkdtemp(prefix=".incoming-", dir=destination))
    try:
        with ZipFile(io.BytesIO(payload)) as package:
            names = package.namelist()
            if not CORE | {VERSION} <= set(names) or len(set(map(str.casefold, names))) != len(names):
                raise ValueError("Incomplete or ambiguous update")
            if sum(item.file_size for item in package.infolist()) > LIMIT:
                raise ValueError("Update exceeds the extraction limit")
            if version(package.read(VERSION).decode("ascii")) != expected:
                raise ValueError("Update version mismatch")
            for item in package.infolist():
                path = archive_path(item.filename)
                if item.is_dir() or stat.S_ISLNK(item.external_attr >> 16):
                    raise ValueError("Unexpected archive entry")
                content = package.read(item)
                if path.suffix == ".py":
                    compile(content, path.name, "exec")
                out = temporary.joinpath(*path.parts)
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(content)
        try:
            temporary.rename(target)
        except OSError:
            if not (target / VERSION).is_file():
                raise
        return target
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def newest_local(destination, bundled):
    if not destination.is_dir():
        return bundled, None
    candidates = [(bundled, None)]
    for folder in destination.iterdir():
        candidate = version(folder.name)
        if candidate and candidate > bundled and (folder / VERSION).is_file():
            candidates.append((candidate, folder))
    return max(candidates, key=lambda item: item[0])


def download_latest(destination, current):
    release = json.loads(fetch(f"https://api.github.com/repos/{REPOSITORY}/releases/latest", 512 * 1024))
    tag = release.get("tag_name", "")
    candidate = version(tag)
    if not candidate or candidate <= current or release.get("draft") or release.get("prerelease"):
        return False
    asset = next((item for item in release.get("assets", []) if item.get("name") == ASSET), None)
    checksum = re.fullmatch(r"sha256:([a-f0-9]{64})", (asset or {}).get("digest") or "")
    if not checksum:
        return False
    payload = fetch(f"https://github.com/{REPOSITORY}/releases/download/{tag}/{ASSET}", LIMIT)
    stage(payload, checksum[1], candidate, destination)
    return True


def background_updates(destination, bundled):
    stop = threading.Event()
    def check():
        while not stop.is_set():
            try:
                staged, _ = newest_local(destination, bundled)
                download_latest(destination, staged)
            except (OSError, URLError, ValueError, BadZipFile, SyntaxError):
                pass  # A failed check never stops local practice.
            stop.wait(3600)
    threading.Thread(target=check, name="Brevity updater", daemon=True).start()
