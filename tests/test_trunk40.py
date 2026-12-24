"""Check fresh controls, timing gates and joins when two studies share a build and date."""

import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from enabler_logs import ARCHIVE, COLUMNS, read_archive
from replay import (
    DATA,
    check_comparison,
    check_cycles,
    check_delivery,
    check_release,
    check_routes40,
    client_memory,
    compare_profiles,
    replay,
    rows,
    validate_inputs,
)


class MatchedBenchmarks(unittest.TestCase):
    def test_all_intervals_match_relative_events_and_expected_workloads(self):
        cases = dict(replay("trunk40/", 51))
        changes = {key: (a, b) for key, a, b in check_release("40")}
        self.assertIn("pan combined ms", changes)
        self.assertEqual(cases["quality.stable"]["ratio"], 1)
        self.assertNotIn("nr_evals", cases["mfg.stable"])
        for run in ("full", "trunk", "relaunch"):
            m = cases[run + ".stable"]
            self.assertAlmostEqual(m["ratio"], 3, delta=0.02)
            self.assertLess(abs(2 * m["nr_evals"] - m["tlas_builds"]), 8)
            self.assertGreater(m["nr_gpu_ms"], 0)
            self.assertLess(m["display_fb_changes_per_s"], m["presents_per_s"])
        for part in ("traverse", "npc", "reloaded"):
            self.assertIn("trunk." + part, cases)
        self.assertGreater(cases["post.stable"]["nr_gpu_ms"], cases["full.stable"]["nr_gpu_ms"])

    def test_display_counters_are_not_conflated_with_presents(self):
        check_delivery()
        events = {r["sample"]: r for r in rows("trunk40/delivery")}
        self.assertEqual(len(events), 48)
        self.assertEqual(int(events["baseline.stable"]["missing_vblanks"]), 0)
        self.assertEqual(int(events["baseline.stable"]["fb_changes"]), 139)
        self.assertGreater(float(events["baseline.stable"]["max_change_gap_ms"]), 2000)
        self.assertIn("baselineagain.pan", events)
        reference = events["fourth.stable"]
        self.assertGreater(int(reference["present_intervals"]), int(reference["distinct_msc"]))
        self.assertGreater(int(reference["distinct_msc"]), int(reference["fb_changes"]))

    def test_interpolation_markers_follow_the_observed_build(self):
        traces = check_cycles()
        self.assertEqual(len(traces["gb40"]), 54)
        self.assertEqual(len(traces["default"]), 46)
        diagnostic = json.loads((DATA / "trunk40/dispatch.json").read_text())
        a, b = (diagnostic[trial]["shape"] for trial in ("26-a", "40-a"))
        self.assertEqual(a[0], b[0])
        self.assertEqual(a[2][0][:2], [214, 120])
        self.assertEqual(b[2][0][:2], [40, 23])
        self.assertEqual(
            sum(
                x != y for before, after in zip(a, b, strict=True) for x, y in zip(before, after, strict=True)
            ),
            6,
        )
        for shapes in (a, b):
            self.assertEqual([len(x) for x in shapes], [21, 16, 13])
            for group in shapes[1:]:
                self.assertEqual(group[-1][:2], [0, 0])

    def test_discrete_gpu_memory_and_version_comparisons_are_reproducible(self):
        check_comparison()
        self.assertEqual(len(client_memory()), 8)
        changes = list(compare_profiles())
        self.assertEqual(len(changes), 34)
        for row in changes:
            self.assertEqual(row["pairs"], 4 if row["profile"] == "instrumented" else 2)
            self.assertLessEqual(row["min_pair_delta"], row["change"])
            self.assertGreaterEqual(row["max_pair_delta"], row["change"])

    def test_deadlines_are_checked_separately_from_total_duration(self):
        checks = {key: (a, b) for key, a, b in check_routes40()}
        for value in checks["pan window s"]:
            self.assertAlmostEqual(value, 5.32, delta=0.0133)
        recipe = json.loads((DATA.parent / "benchmark/route-example.json").read_text())["segments"][1]["legs"]
        run = next(r for r in rows("trunk40/routes") if r["run"] == "full")
        trace = [r for r in rows("trunk40/inputs") if r["run"] == "full"]
        validate_inputs(run, trace, recipe)
        for field, value in (("leg", "3"), ("dx", "0"), ("deadline_ns", "50"), ("sent_ns", "0")):
            revised = [dict(r) for r in trace]
            revised[90][field] = value
            with self.assertRaises(ValueError):
                validate_inputs(run, revised, recipe)
        with self.assertRaises(ValueError):
            validate_inputs(run, trace[:-1], recipe)

    def test_same_day_provider_cannot_be_reassigned_to_previous_study(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory).resolve() / "logs"
            shutil.copytree(ARCHIVE, copy)
            records = read_archive(copy)
            old = next(r for r in records if r["run"] == "full" and r["version"] == "4.11.0.26")
            new = next(r for r in records if r["run"] == "t40-control")
            self.assertEqual(old["date_utc"], new["date_utc"])
            self.assertEqual(old["sha256"], new["sha256"])
            self.assertNotEqual(old["dataset"], new["dataset"])
            new["dataset"], new["key"] = old["dataset"], old["key"]
            with (copy / "index.csv").open("w", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=COLUMNS)
                writer.writeheader()
                writer.writerows(records)
            with self.assertRaisesRegex(ValueError, "matrix join"):
                read_archive(copy)

    def test_excluded_runs_get_logs_only_when_enabler_ran(self):
        audit = {r["run"]: r["version"] for r in rows("trunk40/exclusions")}
        expected = {k: v for k, v in audit.items() if v != "none"}
        self.assertGreater(len(audit), len(expected))
        actual = {r["key"]: r["version"] for r in read_archive() if r["dataset"] == "trunk40/exclusions.csv"}
        self.assertEqual(expected, actual)
        self.assertIn("driftq", audit)
        self.assertNotIn("driftq", actual)

    def test_only_scored_runs_supply_comparison_samples(self):
        excluded = {r["run"] for r in rows("trunk40/exclusions")}
        calibration = {r["run"] for r in rows("trunk40/routes") if r["kind"] == "pilot"}
        scored = {r["run"] for r in rows("trunk40/matrix")}
        self.assertEqual((len(scored), len(calibration)), (24, 3))
        self.assertTrue(excluded.isdisjoint(scored | calibration))
        self.assertEqual(scored, {r["run"] for r in rows("trunk40/routes") if r["kind"] == "gameplay"})
