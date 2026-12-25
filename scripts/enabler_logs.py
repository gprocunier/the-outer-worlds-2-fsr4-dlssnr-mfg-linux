#!/usr/bin/env python3
"""Audit this report's public DLSS Enabler logs or redact one supported private startup log."""

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/data"
ARCHIVE = DATA / "enabler-logs"
sys.path.insert(0, str(ROOT / "src"))
from profiles import ENABLERS

BUILDS = {version: digest for digest, version in ENABLERS.items()}
# The .41 sample was measured in isolation. It is deliberately absent from the installer.
BUILDS["4.11.0.41"] = "9b30d0b8800e35cfb3861a66de820cb855b47724bbb807fc205c4e0536dda9c2"
PACING_DATE = "2026-12-25"
PACING_LEDGER = "pacing/launches.csv"
PACING_ROLES = {
    "pilot": ("pilot", "Camera pilot"),
    "main": ("direct", "Matched default"),
    "cross": ("crossover", "Four-way"),
    "opt": ("overlay", "Overlay control"),
    "review": ("review", "Dialogue and reload"),
    "mechanism": ("submission", "Submission check"),
    "proof": ("motion", "Motion readback"),
    "timing": ("timing", "GPU timing"),
    "trace": ("trace", "GPU queues"),
    "excluded": ("excluded", "Camera gate"),
    "recovery": ("recovery", "Motion check"),
    "unpaired": ("unpaired", "Unpaired control"),
    "interrupted": ("interrupted", "Interrupted startup"),
    "focus": ("focus", "Lost focus"),
}
# Multiple controlled studies can share the same UTC date and the same provider.
# A run prefix keeps the new launch paths distinct from the original snapshots.
SERIES = {
    ("2026-12-24", "t40-"): "trunk40/",
    ("2026-12-24", ""): "trunk26/",
    ("2026-12-22", ""): "enabler/",
    ("2026-12-19", ""): "",
}
DAYS = {day for day, _ in SERIES} | {PACING_DATE}
COLUMNS = (
    "version",
    "date_utc",
    "run",
    "kind",
    "label",
    "dataset",
    "key",
    "provider_sha256",
    "ini_signal",
    "lines",
    "path",
    "sha256",
    "game",
    "steam_build",
    "dispatch_flags",
)
PRIVATE = re.compile(
    r"(\[[A-Z][a-z]{2} [A-Z][a-z]{2} [ 0-3][0-9] [0-2]\d:[0-5]\d:[0-5]\d\] \[tid \d+\]) (.+)"
)
PUBLIC = "[+0s] [tid T1] "
DEFAULT = ("[info] [INIT] Loading of the dlss-enabler.ini config file failed (file is missing)",)
HYBRID = (
    "[info] [INIT] Disabling native DLSSG implementation",
    "[info] [INIT] Forcing hybrid DLSSG MFG implementation",
)
EXE = "TheOuterWorlds2-Win64-Shipping.exe"
MODULE = r"OptiScaler\dlss-enabler-headless.dll"
GAME = "<game>\\"
SYSTEM = r"[info] [INIT] Loading genuine NGX file from C:\Windows\System32\_nvngx.dll"
PUBLIC_SYSTEM = r"[info] [INIT] Loading genuine NGX file from <system>\_nvngx.dll"
RUNNING = f"[info] Running {GAME}{EXE} (PID: P1)"
LOADED = f"[info] Module running as {GAME}{MODULE}"


def validate_messages(messages, version):
    """Accept only the complete 13- or 14-line startup transcript reviewed for these builds."""
    if version not in BUILDS or len(messages) not in (13, 14):
        raise ValueError("Unreviewed build or line count")
    mode = DEFAULT if len(messages) == 13 else HYBRID
    divider = "[info] " + "=" * 66
    expected = [
        "[info] [INIT] Vulkan based application detected!",
        PUBLIC_SYSTEM,
        "[info] [INIT] NGX file loaded successfully",
        *mode,
        divider,
        f"[info] Initializing DLSS Enabler version {version}",
        divider,
        RUNNING,
        "[info] Executable version: 5.4.4.0",
        LOADED,
        "[info] With no commandline arguments",
        "[warning] [INIT] Preloader: Streamline Interposer already loaded",
        "[info] [MAIN] DLL Loaded",
    ]
    for i, (actual, wanted) in enumerate(zip(messages, expected, strict=True), 1):
        if actual != wanted:
            raise ValueError(f"Unreviewed startup message at line {i}")
    return "missing" if mode == DEFAULT else "hybrid"


def redact(raw, version):
    """Retain messages in input order. Never emit fragments of an unknown transcript."""
    try:
        text = raw.decode("ascii").replace("\r\n", "\n")
    except UnicodeDecodeError:
        raise ValueError("Unsupported log encoding") from None
    if not text.endswith("\n") or re.search(r"[^\x20-\x7e\n]", text):
        raise ValueError("Unknown characters or truncated log")
    messages = []
    stamps = set()
    game = None
    for n, line in enumerate(text[:-1].split("\n"), 1):
        match = PRIVATE.fullmatch(line)
        if not match:
            raise ValueError(f"Unsupported private prefix at line {n}")
        stamp, body = match.groups()
        stamps.add(stamp)
        if body == SYSTEM:
            body = PUBLIC_SYSTEM
        elif body.startswith("[info] Running "):
            found = re.fullmatch(
                r"\[info\] Running ([A-Z]:\\[^<>]*\\Arkansas\\Binaries\\Win64\\)"
                + re.escape(EXE)
                + r" \(PID: \d+\)",
                body,
            )
            if not found:
                raise ValueError("Unrecognized executable path or arguments")
            game = found[1]
            body = RUNNING
        elif body.startswith("[info] Module running as "):
            if not game or body != f"[info] Module running as {game}{MODULE}":
                raise ValueError("Mismatched module path")
            body = LOADED
        elif "<" in body or ">" in body:
            raise ValueError("Unexpected placeholders in private input")
        messages.append(body)
    if len(stamps) != 1:
        raise ValueError("Expected one thread and one recorded second in this log format")
    validate_messages(messages, version)
    return "".join(PUBLIC + body + "\n" for body in messages).encode("ascii")


def validate_public(payload, version):
    lines = payload.decode("ascii").split("\n")
    if lines.pop() or not all(line.startswith(PUBLIC) for line in lines):
        raise ValueError("Unexpected public prefix or missing final newline")
    return validate_messages([line[len(PUBLIC) :] for line in lines], version)


def filename(version, day, run):
    if version not in BUILDS or day not in DAYS or not re.fullmatch("[a-z0-9-]+", run):
        raise ValueError("Invalid version, date or run")
    return f"{version}/{day}/{run}/dlss-enabler.log"


def bundle(records, version, root=ARCHIVE):
    return b"\n".join(
        f"=== {r['path']} ===\n".encode("ascii") + (root / r["path"]).read_bytes()
        for r in records
        if r["version"] == version
    )


def pacing_label(row):
    kind, name = PACING_ROLES[row["role"]]
    option = "default"
    if "no_staggered_submit" in row["VKD3D_CONFIG"]:
        option = "skip + no stagger"
    elif row["skip_application_workarounds"] == "1":
        option = "skip"
    return kind, f"{name} - {option}"


def pacing_launches():
    """Join each pacing log to one launch, including unscored attempts and probes."""
    with (DATA / PACING_LEDGER).open(encoding="utf-8", newline="") as stream:
        launches = list(csv.DictReader(stream))
    if [int(r["launch"]) for r in launches] != list(range(1, 72)):
        raise ValueError("Incomplete pacing launch order")
    result = {}
    for row in launches:
        tag = row["run"]
        if tag in result or not re.fullmatch(r"(?:proof-|flow-)?ax-[a-z0-9-]+", tag):
            raise ValueError("Invalid pacing launch name")
        if row["role"] not in PACING_ROLES or row["build"] not in ("4.11.0.40", "4.11.0.41"):
            raise ValueError("Unrecognized pacing launch")
        result[tag] = row
    return result


def read_archive(root=ARCHIVE):
    with (root / "index.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Unexpected log index columns")
        records = list(reader)
    expected = {}
    game_flags = {}
    pilots = {}
    exclusions = {}
    diagnostic_keys = set()
    pacing = pacing_launches()
    for (day, scope), prefix in SERIES.items():
        if prefix == "trunk40/":
            for filename_ in ("dispatch.json", "probes.json"):
                obj = json.loads((DATA / prefix / filename_).read_text())
                diagnostic_keys.update((prefix + filename_, key) for key in obj)
            with (DATA / prefix / "exclusions.csv").open(encoding="utf-8", newline="") as file:
                exclusions = {
                    r["run"]: (r["version"], r["reason"])
                    for r in csv.DictReader(file)
                    if r["version"] != "none"
                }
            with (DATA / prefix / "routes.csv").open(encoding="utf-8", newline="") as file:
                pilots = {r["run"]: r["version"] for r in csv.DictReader(file) if r["kind"] == "pilot"}
        if prefix:
            checks = json.loads((DATA / prefix / "checks.json").read_text())
            game_flags.update({(day, scope + run): data["dispatch_flags"] for run, data in checks.items()})
        with (DATA / prefix / "matrix.csv").open(encoding="utf-8", newline="") as matrix:
            for row in csv.DictReader(matrix):
                if row["frame_generation"].startswith("Artur "):
                    expected[day, scope + row["run"]] = row["frame_generation"].removeprefix("Artur ")
    seen = set()
    for r in records:
        version, day, run = r["version"], r["date_utc"], r["run"]
        path = filename(version, day, run)
        scope = "t40-" if run.startswith("t40-") else ""
        prefix = "pacing/" if day == PACING_DATE else SERIES.get((day, scope))
        if prefix is None:
            raise ValueError(f"Unknown study for {path}")
        key = run.removeprefix(scope)
        if None in r or (day, run) in seen or r["path"] != path:
            raise ValueError("Missing, duplicate or mismatched log identity")
        if (r["game"], r["steam_build"]) != ("The Outer Worlds 2", "27313734"):
            raise ValueError(f"Wrong title or build for {path}")
        if r["dispatch_flags"] not in ("auto", "0x10100000"):
            raise ValueError(f"Unknown settings for {path}")
        if r["kind"] == "gameplay" and r["dispatch_flags"] != game_flags.get((day, run), "auto"):
            raise ValueError(f"Dispatch flags differ for {path}")
        if r["label"] != "186/s cap" and not re.fullmatch(r"[A-Za-z0-9.][A-Za-z0-9 .+×-]*", r["label"]):
            raise ValueError(f"Unexpected run label for {path}")
        seen.add((day, run))
        file = root / path
        if file.is_symlink() or file.resolve() != file or not file.is_file():
            raise ValueError(f"Missing or linked file {path}")
        data = file.read_bytes()
        signal = validate_public(data, version)
        if hashlib.sha256(data).hexdigest() != r["sha256"] or str(data.count(b"\n")) != r["lines"]:
            raise ValueError(f"Log digest or line count differs for {path}")
        if signal != r["ini_signal"] or r["provider_sha256"] != (BUILDS[version] if prefix else ""):
            raise ValueError(f"Signal or provider mismatch for {path}")
        if day == PACING_DATE:
            launch = pacing.pop(run, None)
            if (
                not launch
                or (r["dataset"], r["key"]) != (PACING_LEDGER, run)
                or (r["kind"], r["label"]) != pacing_label(launch)
                or (version, path, r["sha256"]) != (launch["build"], launch["log_path"], launch["log_sha256"])
                or (signal, r["lines"], r["dispatch_flags"]) != ("missing", "13", "0x10100000")
                or (signal, r["lines"]) != (launch["enabler_ini"], launch["lines"])
            ):
                raise ValueError(f"Incorrect pacing join for {path}")
        elif r["kind"] == "gameplay":
            if expected.pop((day, run), None) != version or (r["dataset"], r["key"]) != (
                prefix + "matrix.csv",
                key,
            ):
                raise ValueError(f"Incorrect matrix join for {path}")
        elif r["kind"] == "pilot":
            if (prefix, r["dataset"], r["key"]) != ("trunk40/", "trunk40/routes.csv", key) or pilots.pop(
                key, None
            ) != version:
                raise ValueError(f"Incorrect calibration join for {path}")
        elif r["kind"] == "excluded":
            if scope:
                if (r["dataset"], r["key"]) != (prefix + "exclusions.csv", key) or exclusions.pop(
                    key, None
                ) != (version, r["label"]):
                    raise ValueError(f"Incorrect exclusion join for {path}")
            elif r["dataset"] or r["key"]:
                raise ValueError("Excluded attempts cannot supply measurements")
        else:
            if r["kind"] not in ("motion", "timing"):
                raise ValueError(f"Unknown diagnostic type for {path}")
            name = {
                "motion": "probes.json" if prefix else "motion-proof.json",
                "timing": "dispatch.json" if prefix in ("trunk26/", "trunk40/") else "flow.json",
            }[r["kind"]]
            if r["dataset"] != prefix + name:
                raise ValueError(f"Wrong diagnostic dataset for {path}")
            if scope:
                stem = "proof-" if r["kind"] == "motion" else "flow-"
                if key != stem + r["key"] or (r["dataset"], r["key"]) not in diagnostic_keys:
                    raise ValueError(f"Missing or repeated diagnostic for {path}")
                diagnostic_keys.remove((r["dataset"], r["key"]))
            obj = json.loads((DATA / r["dataset"]).read_text())
            if name == "flow.json":
                if version != r["key"] or version not in obj["versions"]:
                    raise ValueError(f"Unknown flow version for {path}")
            elif name == "motion-proof.json":
                if r["key"] != "captured_bands" or obj[r["key"]] != 320:
                    raise ValueError(f"Unknown motion record for {path}")
            else:
                item = obj[r["key"]]
                if version != "4.11.0." + item.get("build", "25"):
                    raise ValueError(f"Unknown probe build for {path}")
    if expected or diagnostic_keys or pilots or exclusions or pacing:
        raise ValueError("A recorded Enabler launch has no startup log")
    if Counter(r["version"] for r in records) != {
        "4.9.0.15": 14,
        "4.11.0.25": 21,
        "4.11.0.26": 32,
        "4.11.0.40": 64,
        "4.11.0.41": 35,
    }:
        raise ValueError("Archive coverage changed")
    files = {root / r["path"] for r in records} | {root / "index.csv"}
    for version in BUILDS:
        transcript = root / version / "all.txt"
        files.add(transcript)
        if transcript.read_bytes() != bundle(records, version, root):
            raise ValueError(f"Out-of-date transcript for {version}")
    if files != {p for p in root.rglob("*") if p.is_file() or p.is_symlink()}:
        raise ValueError("Unexpected files in log archive")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--redact", type=Path, metavar="PRIVATE_FILE")
    parser.add_argument("--version", choices=BUILDS)
    args = parser.parse_args()
    if args.redact is None and not args.version:
        records = read_archive()
        print(f"Verified {len(records)} redacted startup logs across {len(BUILDS)} versions.")
    elif args.redact is None or not args.version:
        parser.error("Supply both --redact and --version for a private export")
    elif args.redact.is_symlink() or not args.redact.is_file() or args.redact.stat().st_size > 8192:
        parser.error("Expected one regular startup log up to 8 KiB")
    else:
        try:
            result = redact(args.redact.read_bytes(), args.version)
        except ValueError as exc:
            parser.error(str(exc))
        sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
