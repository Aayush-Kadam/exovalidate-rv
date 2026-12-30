import hashlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request
import numpy as np
import expanded

NAME = "fixture_1_AAT.vels"
RAW = b"# value_units = M/S\r\n2 5 1\r\n1 4 1\r\n"
DIGEST = hashlib.sha256(RAW.decode().replace("\r\n", "\n").strip().encode()).hexdigest()
SPEC = {"url": expanded.SOURCE_ROOT + NAME, "sha256": DIGEST}


class Response(io.BytesIO):
    def __init__(self, data=RAW, url=SPEC["url"]):
        super().__init__(data)
        self.url = url

    def geturl(self):
        return self.url


class Acquisition(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = Path.cwd()
        os.chdir(self.tmp.name)
        self.addCleanup(self.restore)

    def restore(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def assert_absent(self):
        self.assertFalse((Path(".cache") / NAME).exists())
        self.assertEqual(list(Path(".cache").glob(".source-*")), [])

    def test_valid_normalized_fixture_and_cache(self):
        with patch("expanded.build_opener") as build:
            build.return_value.open.return_value = Response()
            result = expanded.retrieve(NAME, SPEC)
            self.assertEqual((Path(".cache") / NAME).read_bytes(), RAW)
            np.testing.assert_array_equal(result[0], [1, 2])
            np.testing.assert_array_equal(result[3], [4, 5])
            actual = expanded.retrieve(NAME, SPEC)
            build.return_value.open.assert_called_once_with(SPEC["url"], timeout=40)
            for x, y in zip(actual, result):
                np.testing.assert_array_equal(x, y)

    def test_rejects_path_traversal_and_mismatched_scope(self):
        bad = [("../escape.vels", SPEC), ("dir/fixture.vels", SPEC),
               ("..evil.vels", SPEC), (NAME, {**SPEC, "url": "file:///tmp/x"}),
               (NAME, {**SPEC, "url": SPEC["url"] + "?x=1"}),
               (NAME, {**SPEC, "url": SPEC["url"].replace("raw.githubusercontent.com", "example.org")}),
               (NAME, {**SPEC, "url": SPEC["url"].replace("Systemic2", "other")}),
               (NAME, {**SPEC, "url": SPEC["url"].replace("494eaf1f6aea910591e7b4c1b39391614063185f", "main")}),
               (NAME, {**SPEC, "sha256": "x"*64})]
        with patch("expanded.build_opener") as build:
            for name, spec in bad:
                with self.subTest(name=name, spec=spec), self.assertRaises(ValueError):
                    expanded.retrieve(name, spec)
            build.assert_not_called()
        self.assert_absent()

    def test_rejects_redirect_handler(self):
        for status in [301, 302, 303, 307, 308]:
            with self.subTest(status=status), self.assertRaises(HTTPError):
                expanded.NoRedirect().redirect_request(Request(SPEC["url"]), None, status,
                                                        "redirect", {}, "https://example.org/data")
        self.assert_absent()

    def test_rejects_unexpected_response_url(self):
        with patch("expanded.build_opener") as build:
            build.return_value.open.return_value = Response(url="https://example.org/data")
            with self.assertRaisesRegex(ValueError, "Unexpected source URL"):
                expanded.retrieve(NAME, SPEC)
        self.assert_absent()

    def test_rejects_oversized_response(self):
        with patch("expanded.build_opener") as build:
            build.return_value.open.return_value = Response(b"x" * (expanded.MAX_SOURCE_BYTES + 1))
            with self.assertRaisesRegex(ValueError, "size limit"):
                expanded.retrieve(NAME, SPEC)
        self.assert_absent()

    def test_rejects_wrong_hash_before_publishing(self):
        with patch("expanded.build_opener") as build:
            build.return_value.open.return_value = Response(RAW + b"bad")
            with self.assertRaisesRegex(ValueError, "Source mismatch"):
                expanded.retrieve(NAME, SPEC)
        self.assert_absent()

    def test_existing_wrong_cache_is_not_overwritten(self):
        p = Path(".cache") / NAME
        p.parent.mkdir()
        p.write_bytes(b"incorrect")
        with patch("expanded.build_opener") as build:
            with self.assertRaisesRegex(ValueError, "Source mismatch"):
                expanded.retrieve(NAME, SPEC)
            build.assert_not_called()
        self.assertEqual(p.read_bytes(), b"incorrect")

    def test_publish_failure_has_no_partial_file(self):
        with patch("expanded.build_opener") as build, patch("expanded.os.link", side_effect=OSError("failure")):
            build.return_value.open.return_value = Response()
            with self.assertRaises(OSError):
                expanded.retrieve(NAME, SPEC)
        self.assert_absent()

    def test_concurrent_valid_writer_is_verified(self):
        p = Path(".cache") / NAME
        def competitor(*args):
            p.write_bytes(RAW)
            raise FileExistsError()
        with patch("expanded.build_opener") as build, patch("expanded.os.link", side_effect=competitor):
            build.return_value.open.return_value = Response()
            expanded.retrieve(NAME, SPEC)
        self.assertEqual(p.read_bytes(), RAW)
        self.assertEqual(list(p.parent.glob(".source-*")), [])


class HistoricalReleaseIntegrity(unittest.TestCase):
    def test_preserve_historical_manifest_and_frozen_release_rows(self):
        root = Path(__file__).resolve().parent
        historic = (root / "SHA256SUMS.v2.1.0").read_bytes()
        self.assertEqual(hashlib.sha256(historic).hexdigest(),
                         "b335c8ca8ec00be347c2db5e3df2ceedca92b8954c6b0ae4b8fc9bb904958710")

        def entries(text):
            rows = [line.split("  ", 1) for line in text.splitlines()]
            result = {name: digest for digest, name in rows}
            self.assertEqual(len(rows), len(result))
            return result

        old = entries(historic.decode("utf-8"))
        current = entries((root / "SHA256SUMS").read_text(encoding="utf-8"))
        self.assertEqual(len(old), 59)
        self.assertEqual(set(current) - set(old),
                         {"SHA256SUMS.v2.1.0", "test_acquisition.py"})
        self.assertEqual(set(old) - set(current), set())
        modified = {"README.md", "expanded.py"}
        self.assertEqual({name for name in old if old[name] != current[name]}, modified)
        for name, digest in old.items():
            if name not in modified:
                with self.subTest(name=name):
                    self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(),
                                     digest)
