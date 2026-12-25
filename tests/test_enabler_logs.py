"""Check the reviewed startup grammar, coverage, diagnostics and privacy boundaries."""

import shutil
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from enabler_logs import ARCHIVE, PUBLIC, filename, read_archive, redact, validate_public

BUILD = "4.11.0.26"
DAY = "2026-12-24"


def fixture(run="trunk", build=BUILD):
    public = (ARCHIVE / filename(build, DAY, run)).read_bytes()
    private = (
        public.replace(PUBLIC.encode(), b"[Wed May 13 12:23:45] [tid 12345] ")
        .replace(b"<game>", rb"Z:\Synthetic\PrivateProfile\Arkansas\Binaries\Win64")
        .replace(b"<system>", rb"C:\Windows\System32")
        .replace(b"PID: P1", b"PID: 54321")
        .replace(b"\n", b"\r\n")
    )
    return private, public


class EnablerLogTests(unittest.TestCase):
    def test_only_paths_time_and_identifiers_change(self):
        for run, signal in (("trunk", "missing"), ("latency", "hybrid")):
            raw, expected = fixture(run)
            result = redact(raw, BUILD)
            self.assertEqual(result, expected)
            self.assertEqual(len(result.splitlines()), len(raw.splitlines()))
            self.assertEqual(validate_public(result, BUILD), signal)
            for token in (b"PrivateProfile", b"12:23:45", b"12345", b"54321", b"Z:\\"):
                self.assertNotIn(token, result)

    def test_fourth_build_preserves_both_startup_transcripts(self):
        build = "4.11.0.40"
        for run, signal in (("t40-trunk", "missing"), ("t40-latency", "hybrid")):
            raw, expected = fixture(run, build)
            self.assertEqual(redact(raw, build), expected)
            self.assertEqual(validate_public(expected, build), signal)
            with self.assertRaises(ValueError):
                redact(raw, BUILD)

    def test_refuses_stale_mixed_truncated_or_unknown_inputs(self):
        raw, public = fixture()
        for payload in (
            raw + raw,
            raw[:-4],
            public,
            b"",
            raw.replace(b"tid 12345", b"tid 22", 1),
            raw.replace(b"12:23:45", b"12:24:45", 1),
            raw.replace(b"PrivateProfile", b"Different", 1),
            raw.replace(b"With no commandline arguments", b"With private-argument"),
            raw.replace(b"DLL Loaded", b"DLL Loaded sensitive-field"),
            raw.replace(b"info", b"unexpected", 1),
            raw.replace(b"NGX file", b"NGX\x00file"),
            raw.replace(b"NGX file", b"NGX\xfffile"),
        ):
            with self.assertRaises(ValueError) as error:
                redact(payload, BUILD)
            self.assertNotIn("private-argument", str(error.exception))
            self.assertNotIn("sensitive-field", str(error.exception))
        with self.assertRaises(ValueError):
            redact(raw, "4.11.0.25")

    def test_no_arbitrary_archive_path(self):
        for parts in ((BUILD, DAY, "../bad"), ("unspecified", DAY, "trunk"), (BUILD, ".", "mfg")):
            with self.assertRaises(ValueError):
                filename(*parts)

    def test_corpus_and_diagnostic_coverage(self):
        records = read_archive()
        self.assertEqual(
            Counter(r["kind"] for r in records),
            {
                "gameplay": 53,
                "excluded": 31,
                "motion": 21,
                "crossover": 16,
                "timing": 13,
                "pilot": 6,
                "direct": 6,
                "overlay": 4,
                "submission": 4,
                "trace": 4,
                "recovery": 2,
                "review": 2,
                "focus": 2,
                "interrupted": 1,
                "unpaired": 1,
            },
        )
        self.assertEqual(Counter(r["ini_signal"] for r in records), {"missing": 154, "hybrid": 12})
        self.assertEqual(len({r["sha256"] for r in records}), 8)
        self.assertEqual(sum(bool(r["provider_sha256"]) for r in records), 155)
        self.assertEqual(len({r["path"] for r in records}), 166)

    def test_unlisted_log_and_mismatched_record_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "fixture"
            shutil.copytree(ARCHIVE, root)
            self.assertEqual(len(read_archive(root)), 166)
            extra = root / "unreviewed.log"
            extra.write_text("unrelated text")
            with self.assertRaises(ValueError):
                read_archive(root)
            extra.unlink()
            path = root / filename(BUILD, DAY, "trunk")
            path.write_bytes(fixture("latency")[1])
            with self.assertRaises(ValueError):
                read_archive(root)
