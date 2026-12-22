"""Check the published project, the numeric replay and all relative page references."""

import csv
import hashlib
import re
import unittest
from html.parser import HTMLParser
from urllib.parse import urlsplit

from build_site import DOCS, PAIRS, ROOT, output
from replay import check_enabler, replay, rows, supplemental


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(path.read_text(encoding="utf8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise ValueError("Duplicate HTML id " + attrs["id"])
            self.ids.add(attrs["id"])
        for key in ("href", "src"):
            if key in attrs:
                self.links.append(attrs[key])
        if tag == "option" and "data-a" in attrs:
            self.links.extend("images/" + attrs[k] + ".webp" for k in ("data-a", "data-b"))
        if tag == "img" and not attrs.get("alt") and not attrs.get("src", "").endswith("mark.svg"):
            raise ValueError("Image has no text alternative")


class SiteTests(unittest.TestCase):
    def test_pages_in_sync_and_all_local_links_resolve(self):
        generated = dict(output())
        self.assertEqual(set(generated), set(DOCS.rglob("*.html")))
        pages = {file: Page(file) for file in generated}
        for file, text in generated.items():
            self.assertEqual(file.read_text(), text)
            for link in pages[file].links:
                url = urlsplit(link)
                if url.scheme:
                    self.assertEqual(url.scheme, "https")
                    continue
                self.assertFalse(link.startswith("/"), "Keep Pages project URLs relative")
                dest = (file.parent / url.path).resolve() if url.path else file
                self.assertTrue(dest.is_relative_to(DOCS))
                if dest.is_dir():
                    dest = dest / "index.html"
                self.assertTrue(dest.is_file(), f"{file} -> {link}")
                if url.fragment:
                    self.assertIn(url.fragment, pages[dest].ids, f"{file} -> {link}")
        self.assertEqual(len(PAIRS), 6)
        css = DOCS / "assets/site.css"
        for path in re.findall(r"url\(([^)]+)\)", css.read_text()):
            self.assertTrue((css.parent / path).is_file())

    def test_repository_documentation_links_resolve(self):
        for name in ROOT.glob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", name.read_text()):
                if not urlsplit(link).scheme:
                    self.assertTrue((ROOT / urlsplit(link).path).exists(), f"{name} -> {link}")

    def test_no_sidecar_metadata_or_unrecorded_screenshots(self):
        records = {r["capture"]: r for r in rows("captures")}
        self.assertEqual(len(records), 40)
        self.assertEqual(set(records), {f.stem for f in (DOCS / "images").glob("*.webp")})
        for path in DOCS.rglob("*.webp"):
            data = path.read_bytes()
            self.assertEqual(data[:4], b"RIFF")
            self.assertEqual(data[8:12], b"WEBP")
            self.assertEqual(int.from_bytes(data[4:8], "little") + 8, len(data))
            pos = 12
            while pos < len(data):
                kind = data[pos : pos + 4]
                self.assertIn(kind, (b"VP8 ", b"VP8L", b"VP8X", b"ALPH"))
                n = int.from_bytes(data[pos + 4 : pos + 8], "little")
                pos += 8 + n + n % 2
            self.assertEqual(pos, len(data))
            if path.parent == DOCS / "images":
                self.assertEqual(data[12:16], b"VP8L")
                size = int.from_bytes(data[21:25], "little")
                self.assertEqual(((size & 16383) + 1, ((size >> 14) & 16383) + 1), (2560, 1440))
                self.assertEqual(hashlib.sha256(data).hexdigest(), records[path.stem]["webp_sha256"])

    def test_numeric_event_series_are_id_and_path_free(self):
        for name in (
            prefix + name for prefix in ("", "enabler/") for name in ("display", "gpu", "neural", "presents")
        ):
            with (DOCS / "data" / (name + ".csv")).open(newline="") as stream:
                reader = csv.reader(stream)
                fields = next(reader)
                for line in reader:
                    self.assertEqual(len(line), len(fields))
                    self.assertRegex(line[0], r"^[a-z]+\.[a-z]+$")
                    self.assertTrue(all(cell.isdecimal() for cell in line[1:]))
        for f in DOCS.rglob("*"):
            self.assertFalse(f.is_symlink())
            if f.is_file():
                self.assertTrue(
                    f.name == ".nojekyll"
                    or f.suffix in {".webp", ".csv", ".json", ".css", ".js", ".svg", ".html"}
                )
                if f.suffix != ".webp":
                    self.assertNotRegex(
                        f.read_text(),
                        r"(?i)(/home/|[a-z]:\\users\\|/compatdata/[0-9]+/pfx/drive_c/|7656119\d{10})",
                    )

    def test_replay_and_installed_controls(self):
        results = dict(replay())
        self.assertEqual(len(results), 28)
        live = results["installed.stable"]
        self.assertEqual(live["tlas_builds"], 4104)
        self.assertEqual(live["nr_evals"], 2052)
        self.assertEqual(live["ratio"], 3)
        self.assertAlmostEqual(live["display_fb_changes_per_s"], 70.22118, places=4)
        self.assertEqual(results["quality.stable"]["ratio"], 1)
        self.assertNotIn("nr_evals", results["mfg.stable"])
        self.assertEqual(results["shadows.stable"]["ray_calls_per_render"], 2)
        self.assertGreater(results["post.stable"]["nr_gpu_ms"], 2 * live["nr_gpu_ms"])
        self.assertLess(results["sync.pan"]["ratio"], 2.5)
        self.assertEqual(len(list(rows("segments"))), 16)
        supplemental()

    def test_enabler_matrix_and_isolated_flow_timings(self):
        updated = dict(replay("enabler/", 33))
        self.assertEqual(len(list(rows("enabler/matrix"))), 15)
        self.assertEqual(len(list(rows("enabler/segments"))), 18)
        self.assertEqual(updated["trunk.stable"]["nr_evals"], 2073)
        self.assertEqual(updated["trunk.stable"]["tlas_builds"], 4144)
        self.assertEqual(updated["relaunch.stable"]["nr_evals"], 2071)
        self.assertAlmostEqual(updated["trunk.stable"]["ratio"], 3, places=3)
        self.assertAlmostEqual(updated["trunk.stable"]["display_fb_changes_per_s"], 70.18771, places=4)
        self.assertNotIn("nr_evals", updated["mfg.stable"])
        self.assertAlmostEqual(updated["quality.stable"]["ratio"], 1, places=2)
        self.assertAlmostEqual(updated["shadows.stable"]["ray_calls_per_render"], 2, places=2)
        self.assertGreater(updated["post.stable"]["nr_gpu_ms"], 2 * updated["trunk.stable"]["nr_gpu_ms"])
        self.assertEqual(
            list(check_enabler()),
            [
                ("stationary", 0.17748, 0.11648),
                ("pan", 0.17848, 0.12888),
                ("turn", 0.17852, 0.12814),
            ],
        )
