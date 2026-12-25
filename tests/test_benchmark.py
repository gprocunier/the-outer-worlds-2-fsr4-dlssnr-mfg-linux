"""Keep copy, download and rendered guides consistent without needing a live browser."""

import json
import re
import unittest
from html import unescape

from build_site import DOCS, prompt_text
from enabler_logs import read_archive
from replay import check_routes


class BenchmarkGuideTests(unittest.TestCase):
    def test_download_and_copy_match_the_whole_prompt(self):
        text = prompt_text()
        page = (DOCS / "benchmark/index.html").read_text()
        self.assertEqual((DOCS / "benchmark/prompt.txt").read_text(), text)
        self.assertEqual(unescape(re.search(r"<textarea[^>]*>(.*?)</textarea>", page, re.DOTALL)[1]), text)
        self.assertEqual(re.findall(r"^## (\d+)\.", text, re.MULTILINE), [str(x) for x in range(1, 11)])
        self.assertIn("A1, B1, B2, A2", text)
        self.assertIn("dlss-enabler.log", text)
        self.assertIn("Execute now.", text)
        self.assertNotIn("@@", page)

    def test_publication_and_permanent_install_are_opt_in(self):
        text = prompt_text()
        page = (DOCS / "benchmark/index.html").read_text()
        self.assertIn("- Publication = LOCAL ONLY\n", text)
        self.assertIn("- Repository = Unspecified\n", text)
        self.assertIn("- Finish = Restore my original settings", text)
        self.assertNotIn("checked", re.search(r'<input [^>]*id="publish"[^>]*>', page)[0])
        self.assertIn("disabled", re.search(r'<input [^>]*id="repository"[^>]*>', page)[0])
        fields = re.findall(r'data-field="(\w+)"', page)
        self.assertEqual(set(fields), {"Game", "Environment", "Versions", "Target", "Scene"})
        for field in fields:
            self.assertEqual(text.count(f"- {field} = "), 1)
        js = (DOCS / "assets/benchmark.js").read_text()
        for token in ("fetch(", "XMLHttpRequest", "localStorage", "sessionStorage", "innerHTML"):
            self.assertNotIn(token, js)

    def test_camera_example_closes_the_pan_and_separates_motion_probe(self):
        route = json.loads((DOCS / "benchmark/route-example.json").read_text())
        self.assertEqual(route["status"], "reference-only")
        stable, pan, turn = route["segments"]
        self.assertEqual(stable["duration_ms"], 30000)
        x = t = 0
        endpoints = []
        for leg in pan["legs"]:
            x += leg["steps"] * leg["dx"]
            t += leg["steps"] * leg["delay_ms"]
            endpoints.append(x)
        self.assertEqual(endpoints, [475, 0, -475, 0])
        self.assertEqual(t, 5320)
        self.assertEqual(turn["study"], "diagnostic only")
        self.assertEqual(sum(i["steps"] * i["delay_ms"] for i in turn["legs"]), 4840)

    def test_movement_times_are_measured_independently_of_requested_delays(self):
        results = {key: (a, b) for key, a, b in check_routes()}
        a, b = results["gameplay pan duration s"]
        self.assertAlmostEqual(a, 5.7485693265)
        self.assertAlmostEqual(b, 5.6869565495)
        self.assertLess(b / a - 1, -0.01)
        for name in ("timing pan duration s", "timing turn duration s"):
            a, b = results[name]
            self.assertLess(abs(1 - b / a), 0.001)

    def test_matrix_and_diagnostics_link_the_checked_archive(self):
        records = read_archive()
        home = (DOCS / "index.html").read_text()
        archive = (DOCS / "enabler-logs/index.html").read_text()
        self.assertEqual(archive.count('class="log-sample"'), 11)
        self.assertEqual(home.count('class="log-ref"'), sum(r["kind"] == "gameplay" for r in records))
        self.assertNotIn("<!-- LOGS", archive)
        for r in records:
            href = "data/enabler-logs/" + r["path"]
            self.assertIn(f'href="../{href}"', archive)
            if r["kind"] == "gameplay":
                self.assertIn(f'class="log-ref" href="{href}"', home)
