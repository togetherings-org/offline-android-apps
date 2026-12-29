"""Unit tests, without the internet: python3 -m unittest discover -s tests -p 'test_*.py'"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import build  # noqa: E402

OURS, OTHER = "a" * 64, "b" * 64


def version(code, processors=(), channels=(), signer=OURS):
    return {"manifest": {"versionCode": code, "nativecode": list(processors), "signer": {"sha256": [signer]}},
            "releaseChannels": list(channels)}


def codes(*versions):
    return [(code, processor) for code, (processor, _) in
            build.newest({"versions": dict(enumerate(versions))}, OURS).items()]


class Newest(unittest.TestCase):
    def test_one_file_for_every_phone(self):
        self.assertEqual(codes(version(6), version(7)), [(7, "armeabi-v7a")])

    def test_a_file_for_each_processor(self):
        self.assertEqual(codes(version(61, ["armeabi-v7a"]), version(62, ["arm64-v8a"]), version(63, ["x86_64"]),
                               version(51, ["armeabi-v7a"])), [(61, "armeabi-v7a"), (62, "arm64-v8a")])

    def test_leaves_out_test_versions_and_other_signers(self):
        self.assertEqual(codes(version(7), version(8, channels=["Beta"]), version(9, signer=OTHER)), [(7, "armeabi-v7a")])

    def test_nothing_fits(self):
        self.assertEqual(codes(version(9, signer=OTHER)), [])


class Files(unittest.TestCase):
    def test_page(self):
        app = {"id": "org.example", "title": "This & that", "what": "An app.", "picture": None, "source": None, "files": [
            {"name": "a.apk", "label": "Download", "size": 1000, "version": "1", "min_sdk": 24}]}
        page = build.page([app])
        self.assertIn("This &amp; that", page)
        self.assertIn("For Android 7 and newer", page)
        self.assertIn('href="/fdroid/repo/a.apk"', page)
        self.assertNotIn("{{", page)

    def test_a_list_cannot_write_outside_the_folder(self):
        with self.assertRaises(SystemExit):
            build.get("/../../outside", Path("/tmp/store/repo"))

    def test_apps_json(self):
        for app in build.LIST["apps"]:
            self.assertRegex(app["signer"], "^[0-9a-f]{64}$")
        self.assertRegex(build.VERSION, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
