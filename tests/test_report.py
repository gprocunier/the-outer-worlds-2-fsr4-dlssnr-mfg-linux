"""Check the published project, the numeric replay and all relative page references."""

import csv
import hashlib
import re
import unittest
from html.parser import HTMLParser
from urllib.parse import urlsplit

from build_site import DOCS, LATEST_CAPTURES, PAIRS, ROOT, output
from enabler_logs import ARCHIVE, BUILDS, read_archive
from replay import check_enabler, check_trunk26, replay, rows, supplemental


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
        self.assertEqual(len(PAIRS), 21)
        home = generated[DOCS / "index.html"]
        for key in ("interpolation", "optical", "render", "delivery", "memory"):
            self.assertIn(f'for="metric-{key}"', home)
            self.assertIn("metric-" + key, pages[DOCS / "index.html"].ids)
            self.assertIn("plot-" + key, pages[DOCS / "index.html"].ids)
        self.assertIn("0.69271 ms", home)
        self.assertIn("67.87 FPS", home)
        self.assertIn("0.76867 ms", home)
        self.assertIn("66.87 FPS", home)
        css = DOCS / "assets/site.css"
        for path in re.findall(r"url\(([^)]+)\)", css.read_text()):
            self.assertTrue((css.parent / path).is_file())

    def test_repository_documentation_links_resolve(self):
        for name in ROOT.glob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", name.read_text()):
                if not urlsplit(link).scheme:
                    self.assertTrue((ROOT / urlsplit(link).path).exists(), f"{name} -> {link}")

    def test_new_screenshots_belong_to_the_linked_launch(self):
        evidence = {r["capture"]: r for r in rows("trunk40/captures")}
        releases = {r["run"]: r["frame_generation"] for r in rows("trunk40/matrix")}
        self.assertEqual(
            set(evidence), {r["capture"] for r in rows("captures") if r["capture"].startswith("rev40-")}
        )
        for run, image in LATEST_CAPTURES.items():
            self.assertEqual(evidence["rev40-" + image]["run"], run)
        for r in evidence.values():
            provider = releases[r["run"]]
            self.assertEqual(
                r["version"], provider.removeprefix("Artur ") if provider.startswith("Artur ") else "none"
            )

    def test_no_sidecar_metadata_or_unrecorded_screenshots(self):
        records = {r["capture"]: r for r in rows("captures")}
        self.assertEqual(len(records), 110)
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
            prefix + name
            for prefix in ("", "enabler/", "trunk26/", "trunk40/")
            for name in ("display", "gpu", "neural", "presents")
        ):
            with (DOCS / "data" / (name + ".csv")).open(newline="") as stream:
                reader = csv.reader(stream)
                fields = next(reader)
                for line in reader:
                    self.assertEqual(len(line), len(fields))
                    self.assertRegex(line[0], r"^[a-z]+\.[a-z]+$")
                    self.assertTrue(all(cell.isdecimal() for cell in line[1:]))
        accepted_text = {ARCHIVE / r["path"] for r in read_archive()}
        accepted_text.update(ARCHIVE / version / "all.txt" for version in BUILDS)
        accepted_text.add(DOCS / "benchmark/prompt.txt")
        for f in DOCS.rglob("*"):
            self.assertFalse(f.is_symlink())
            if f.is_file():
                self.assertTrue(
                    f in accepted_text
                    or f.name == ".nojekyll"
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

    def test_combined_profile_and_independent_interpolation_timings(self):
        samples = dict(replay("trunk26/", 33))
        self.assertEqual(len(list(rows("trunk26/matrix"))), 15)
        self.assertEqual(len(list(rows("trunk26/segments"))), 18)
        self.assertAlmostEqual(samples["quality.stable"]["ratio"], 1, places=2)
        self.assertNotIn("nr_evals", samples["mfg.stable"])
        self.assertAlmostEqual(samples["shadows.stable"]["ray_calls_per_render"], 2, places=2)
        self.assertGreater(samples["post.stable"]["nr_gpu_ms"], 2 * samples["full.stable"]["nr_gpu_ms"])
        for alias in ("trunk", "relaunch"):
            m = samples[alias + ".stable"]
            self.assertAlmostEqual(m["ratio"], 3, delta=0.01)
            self.assertAlmostEqual(m["tlas_builds"] / 2, m["nr_evals"], delta=3)
            self.assertAlmostEqual(m["rt_calls"], m["nr_evals"], delta=3)
            self.assertGreater(m["nr_interval_p50_ms"], m["nr_gpu_ms"])
            self.assertLess(m["nr_interval_p50_ms"], m["nr_interval_p99_ms"])
            self.assertLess(m["display_fb_changes_per_s"], m["presents_per_s"])
        deltas = {k: (a, b) for k, a, b in check_trunk26()}
        self.assertEqual(deltas["pan combined ms"], (0.97724, 0.76867))
        self.assertEqual(deltas["turn combined ms"], (0.97362, 0.76670))
        self.assertEqual(deltas["stationary combined ms"], (0.76533, 0.73140))
        self.assertEqual(deltas["pan flow ms"], (0.12827, 0.12883))
        self.assertAlmostEqual(deltas["pan render_fps"][0], 66.09337, places=4)
        self.assertAlmostEqual(deltas["pan render_fps"][1], 66.86806, places=4)
