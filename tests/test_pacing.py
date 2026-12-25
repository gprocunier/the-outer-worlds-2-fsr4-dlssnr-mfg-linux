"""Guard against mixing builds, experiments and display signals in the pacing report."""

import csv
import io
import json
import re
import shutil
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
from xml.etree import ElementTree

from enabler_logs import ARCHIVE, BUILDS, COLUMNS, PACING_DATE, read_archive
from pacing import report
from pacing.verify import DATA, DOCS, check_means, table, verify
from profiles import ENABLERS, PAYLOADS, opti_options


class PacingTests(unittest.TestCase):
    def test_replay_and_camera_sensitivity(self):
        with redirect_stdout(io.StringIO()):
            verify()
        direct = report.ab("render_fps")
        pooled = report.ab("render_fps", "pan", "unflagged")
        self.assertEqual((direct["blocks"], pooled["blocks"]), ("3", "7"))
        self.assertAlmostEqual(float(pooled["delta"]), -0.043895, places=5)
        ledger = table(DATA / "launches.csv")
        self.assertEqual([r["launch"] for r in ledger], [str(i) for i in range(1, 72)])
        counter = Counter(r["role"] for r in ledger)
        self.assertEqual((counter["interrupted"], counter["focus"], counter["excluded"]), (1, 2, 19))
        scored = {r["run"] for r in ledger if r["role"] in ("main", "cross", "opt")}
        self.assertEqual(len(scored), 26)
        self.assertTrue(scored.isdisjoint(r["attempt"] for r in table(DATA / "exclusions.csv")))
        self.assertFalse(any("resume" in s for s in scored))
        checks = table(DATA / "diagnostic-checks.csv")
        self.assertEqual(Counter(r["arm"] for r in checks if r["role"] == "timing"), {"A": 1, "B": 2})

    def test_changed_assignment_rejected_even_with_same_build(self):
        ledger = {r["run"]: r for r in table(DATA / "launches.csv")}
        samples = table(DATA / "samples.csv")
        changed = next(r for r in samples if r["series"] == "cross" and r["arm"] == "D")
        changed["arm"] = "B"
        with self.assertRaisesRegex(ValueError, "arm"):
            check_means(ledger, samples)

    def test_all_eight_flag_pairs_trade_render_speed_for_spacing(self):
        matched = [
            r
            for r in table(DATA / "paired.csv")
            if r["series"] == "cross" and r["contrast"] in ("AC", "BD") and r["segment"] == "pan"
        ]
        for key, bound in [("present_p99_ms", -8), ("render_fps", -2)]:
            values = [float(r["delta"]) for r in matched if r["metric"] == key]
            self.assertEqual(len(values), 8)
            self.assertLess(max(values), bound)
        self.assertGreater(report.avg("D", "pan", "present_rate", "cross"), 144)
        self.assertLess(report.avg("D", "pan", "fb_changes_s", "cross"), 144)
        self.assertGreater(report.avg("D", "pan", "fb_changes_s", "cross"), 140)
        for a, b in (("C", "X"), ("D", "Y")):
            self.assertGreater(
                report.avg(b, "pan", "present_p99_ms", "mechanism")
                - report.avg(a, "pan", "present_p99_ms", "mechanism"),
                8,
            )

    def test_experimental_build_can_be_audited_but_cannot_be_installed(self):
        version = "4.11.0.41"
        self.assertNotIn(BUILDS[version], ENABLERS)
        self.assertNotIn(version, PAYLOADS)
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            opti_options(version)
        records = [r for r in read_archive() if r["date_utc"] == PACING_DATE]
        self.assertEqual(Counter(r["version"] for r in records), {"4.11.0.40": 36, version: 35})
        self.assertEqual({(r["lines"], r["ini_signal"]) for r in records}, {("13", "missing")})
        self.assertEqual(len({r["sha256"] for r in records}), 2)

    def test_identical_redacted_logs_cannot_switch_roles(self):
        with tempfile.TemporaryDirectory() as folder:
            fixture = Path(folder).resolve() / "archive"
            shutil.copytree(ARCHIVE, fixture)
            records = read_archive(fixture)
            a, b = [
                next(r for r in records if r["run"] == tag)
                for tag in ("ax-cross-41-base-14", "ax-cross-41-skip-13")
            ]
            self.assertEqual(a["sha256"], b["sha256"])
            a["key"], b["key"] = b["key"], a["key"]
            with (fixture / "index.csv").open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=COLUMNS)
                writer.writeheader()
                writer.writerows(records)
            with self.assertRaisesRegex(ValueError, "pacing join"):
                read_archive(fixture)

    def test_both_graphics_use_all_the_present_ticks_in_the_correct_180_ms(self):
        svg = (DOCS / "assets/pacing-strip.svg").read_text()
        self.assertEqual(svg, report.strip_svg())
        drawing = ElementTree.fromstring(svg)
        groups = drawing.findall(".//{*}g[@stroke]")
        self.assertEqual(len(groups), 2)
        for group, tag in zip(groups, ["ax-cross-41-base-14", "ax-cross-41-skip-13"], strict=True):
            values = [int(r["t_ns"]) for r in table(DATA / "runs" / tag / "pan/presents.csv")]
            expected = [t / 1e6 - 1600 for t in values if 1600000000 <= t < 1780000000]
            marks = group.findall("{*}line")
            self.assertIn(f"{len(expected)} present calls in 180 milliseconds. Run {tag}", report.overview())
            for line, ms in zip(marks, expected, strict=True):
                self.assertAlmostEqual(float(line.attrib["x1"]), 174 + 4.8 * ms, places=3)

    def test_chart_data_and_image_sources_are_public_and_complete(self):
        out = (DOCS / "assets/pacing-events.js").read_text()
        self.assertEqual(out, report.event_script())
        events, gpu = [json.loads(raw) for raw in re.findall(r"const pacing\w+ = (\[.*?\]);", out, re.DOTALL)]
        self.assertEqual(len(events), 60)
        self.assertEqual(len(gpu), 12)
        self.assertEqual({r["g"] for r in events}, {"main", "cross", "opt", "mechanism"})
        self.assertEqual({r["arm"] for r in gpu}, set("ABCD"))
        doc = (DOCS / "pacing/index.html").read_text()
        self.assertEqual(doc.count("data-version="), 71)
        self.assertNotIn("@@", doc)
        for name in re.findall(r'data-(?:left|right)="([^"]+)"', doc):
            target = (DOCS / "pacing" / name).resolve()
            self.assertTrue(target.is_file() and target.parent == DOCS / "images")
        for folder in [DATA, DOCS / "pacing"]:
            self.assertTrue(all(p.suffix in (".csv", ".html") for p in folder.rglob("*") if p.is_file()))
