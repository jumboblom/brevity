import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import updater


def package(extra=None, tag="0.1.1"):
    result = io.BytesIO()
    with ZipFile(result, "w") as archive:
        archive.writestr(updater.VERSION, tag)
        for name in updater.CORE:
            archive.writestr(name, "pass")
        if extra:
            archive.writestr(extra, "bad entry")
    return result.getvalue()


def checksum(data):
    return hashlib.sha256(data).hexdigest()


class UpdaterTests(unittest.TestCase):
    def test_download_stages_only_a_newer_release(self):
        data = package()
        latest = {
            "tag_name": "v0.1.1",
            "assets": [{"name": updater.ASSET, "digest": "sha256:" + checksum(data)}],
        }
        with tempfile.TemporaryDirectory() as folder, patch("updater.fetch") as fetch:
            root = Path(folder) / "updates"
            fetch.side_effect = [json.dumps(latest).encode(), data, json.dumps(latest).encode()]
            self.assertTrue(updater.download_latest(root, (0, 0, 0)))
            self.assertEqual(updater.newest_local(root, (0, 0, 0)), ((0, 1, 1), root / "0.1.1"))
            self.assertFalse(updater.download_latest(root, (0, 1, 1)))
            self.assertEqual(fetch.call_count, 3)

    def test_rejects_bad_update_without_writing_outside_cache(self):
        attempts = [(package(), "0" * 64), (package("assets/../../escape"), None),
                    (package("assets\\escape.js"), None), (package(tag="0.1.0"), None)]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "updates"
            for data, digest in attempts:
                with self.assertRaises(ValueError):
                    updater.stage(data, digest or checksum(data), (0, 1, 1), root)
            self.assertEqual(list(root.iterdir()), [])

    def test_urls_allow_only_https_release_hosts(self):
        self.assertTrue(updater.allowed_url("https://release-assets.githubusercontent.com/file"))
        self.assertFalse(updater.allowed_url("https://github.com.example.com/file"))
        self.assertFalse(updater.allowed_url("http://github.com/file"))


if __name__ == "__main__":
    unittest.main()
