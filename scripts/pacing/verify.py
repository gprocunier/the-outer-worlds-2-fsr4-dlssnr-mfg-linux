"""Recompute the frame-pacing study from public relative event streams."""

import csv
import hashlib
import itertools
import math
import statistics
from pathlib import Path

from enabler_logs import BUILDS, PACING_DATE, read_archive

from .cadence import cadence
from .comparisons import compare, pairs, response_groups
from .gpu_checks import motion, phases, queues, responses, volume
from .metrics import summarize
from .robustness import paired_summary, reinstated

DOCS = Path(__file__).resolve().parents[2] / "docs"
DATA = DOCS / "data" / "pacing"


def ensure(ok, reason):
    if not ok:
        raise ValueError(reason)


def table(file):
    with file.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def numbers(file):
    with file.open(encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream)
        next(rows)
        return [tuple(int(x) for x in row) for row in rows]


def hash_file(f):
    with f.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_files(folder=DATA):
    """The manifest covers the study's 517 CSVs. The Git commit pins the manifest."""
    names = set()
    for row in table(folder / "checksums.csv"):
        path = folder / row["file"]
        ensure(path.resolve() == path and path.is_relative_to(folder), row["file"])
        ensure(path.suffix == ".csv" and path not in names, row["file"])
        ensure(hash_file(path) == row["sha256"], row["file"])
        names.add(path)
    actual = {f for f in folder.rglob("*") if f.is_file() or f.is_symlink()}
    ensure(names | {folder / "checksums.csv"} == actual and len(names) == 517, "Pacing manifest coverage")
    print("Verified", len(names), "pacing CSV files")


def check_images(index):
    manifest = {
        r["capture"]: r for r in table(DOCS / "data" / "captures.csv") if r["capture"].startswith("pacing-")
    }
    for row in table(DATA / "images.csv"):
        name = Path(row["image"]).stem
        ensure(row["run"] in index and row["image"] == f"images/{name}.webp", name)
        image = manifest.pop(name)
        ensure(row["rgb_sha256"] == image["rgb8_sha256"], name)
        ensure(hash_file(DOCS / row["image"]) == image["webp_sha256"], name)
        ensure((DOCS / "thumbs" / (name + ".webp")).is_file(), name)
    ensure(not manifest, "Pacing image coverage")


def equivalent(actual, expected, where):
    if isinstance(expected, (float, int)):
        ensure(math.isclose(float(actual), expected, rel_tol=1e-9, abs_tol=1e-7), where)
    else:
        ensure(actual == expected, where)


def check_rows(title, generated):
    saved = table(DATA / (title + ".csv"))
    for a, b in zip(saved, generated, strict=True):
        for key, val in b.items():
            equivalent(a[key], val, (title, key))
    print("Matched", len(saved), title, "rows")


def check_logs():
    registered = {r["run"]: r for r in read_archive() if r["date_utc"] == PACING_DATE}
    runs = {}
    for row in table(DATA / "launches.csv"):
        tag = row["run"]
        record = registered.pop(tag)
        ensure(row["log_path"] == record["path"] and row["build"] == record["version"], tag)
        runs[tag] = row
        active = "skip_application_workarounds" in row["VKD3D_CONFIG"].split(",")
        ensure(active == bool(int(row["skip_application_workarounds"])), tag)
        ensure(active != bool(int(row["ue_workarounds"])), tag)
        ensure(active != bool(int(row["game_shader_quirk"])), tag)
        if row["series"] == "main":
            ensure(row["VKD3D_CONFIG"] == "unset", tag)
        if row["series"] == "mechanism":
            known = {r["arm"]: r["config"] for r in table(DATA / "mechanism.csv")}
            ensure(row["VKD3D_CONFIG"] == known[row["arm"]], tag)
        if row["series"] == "cross":
            ensure(row["VKD3D_CONFIG"] in {"unset", "skip_application_workarounds"}, tag)
        ensure(row["exit"] == "0", tag)
    ensure(not registered, "Log coverage")
    print("Verified", len(runs), "pacing logs against the archive")
    return runs


def check_host_events(index):
    records = table(DATA / "host-events.csv")
    active_runs = {k for k, v in index.items() if v["opti_overlay"] == "1"}
    ensure({r["run"] for r in records} == active_runs, "host logging coverage")
    for tag in sorted(active_runs):
        events = [r for r in records if r["run"] == tag]
        version = index[tag]["build"]
        active, count, last_line, last_time = set(), 0, 0, -1
        ensure(len({r["source_sha256"] for r in events}) == 1, tag)
        for r in events:
            ensure(r["version"] == version and r["role"] == index[tag]["role"], tag)
            ensure(int(r["line"]) > last_line and int(r["elapsed_us"]) >= last_time, tag)
            last_line, last_time = int(r["line"]), int(r["elapsed_us"])
            event = r["event"]
            if event == "version":
                ensure("DE Ver: " + version + ", GB Ver: 3.7" in r["message"], tag)
            if event == "create":
                ensure(not active and r["handle"], tag)
                active.add(r["handle"])
                count += 1
            if event == "release":
                active.remove(r["handle"])
            ensure(len(active) == int(r["active_after"]), tag)
        ensure(not active and count >= 2 and count == sum(r["event"] == "forward" for r in events), tag)
        for name in ["version", "initialize", "input", "enabled", "dynamic", "interpolations", "replacement"]:
            ensure(sum(r["event"] == name for r in events) == 1, (tag, name))
    print("Verified", len(records), "host events in", len(active_runs), "launches")


def check_provenance(index):
    rows = table(DATA / "evidence.csv")
    ensure(len(rows) == len(index) == len({r["run"] for r in rows}), "provenance coverage")
    verified = {}
    for r in rows:
        key = r["run"]
        launch = index[key]
        for field in ("build", "role"):
            ensure(r[field] == launch[field], key)
        digest = r["DLL_sha256"]
        ensure(digest == BUILDS[r["build"]] and verified.setdefault(r["build"], digest) == digest, key)
        if r["role"] == "interrupted":
            ensure(launch["sampled_process"] == "0" and not r["runtime_env"], key)
            continue
        ensure(launch["sampled_process"] == "1" and launch["VKD3D_CONFIG"] == r["runtime_env"], key)
        ensure(
            r["upscaler_loaded"] == "OptiScaler/amd_fidelityfx_upscaler_dx12.dll"
            and int(r["upscaler_loads"]) > 0,
            key,
        )
        ensure(r["PROTON_FSR4_UPGRADE"] == "4.1.1", key)
        ensure(r["placement"] == "before" and r["model"] == "CC_SMALL_FP8_OPTIMIZED", key)
        ensure(int(r["NR_1705x960_logged_ran"]) > 0 and r["output"] == "2560x1440", key)
        ensure(
            r["hardware_rt"] == "1" and r["rt_shadows"] == r["motion_blur"] == r["game_fps_limit"] == "0", key
        )
        ensure(r["host_log"] == launch["opti_overlay"], (key, "logging"))
        ensure(
            {"dlss-enabler-headless.dll", "dlssnr-amd.asi", "amd_fidelityfx_upscaler_dx12.dll"}
            <= set(r["mapped"].split()),
            key,
        )
    ensure(len(set(verified.values())) == 2, "Only two provider hashes expected")
    for key in ["game_sha256", "NR_ini_sha256", "NR_ASI_sha256", "OptiScaler_sha256", "game_settings_sha256"]:
        ensure(len({r[key] for r in rows}) == 1, key)
    ensure(
        len(
            {
                r["host_ini_sha256"]
                for r in rows
                if r["role"] != "opt" and index[r["run"]]["opti_overlay"] == "0"
            }
        )
        == 1,
        "Host config changed",
    )
    print("Checked consistent game and plugin identities in", len(rows), "launch records")


def check_route(folder, source):
    commands = table(folder / "inputs.csv")
    ensure(len(commands) == 380, folder)
    delays = []
    prev = None
    for i, c in enumerate(commands):
        sent = int(c["sent_ns"])
        requested = i * 14_000_000
        ensure(int(c["index"]) == i and int(c["leg"]) == 1 + i // 95, folder)
        ensure(int(c["dx"]) == (5, -5, -5, 5)[i // 95], folder)
        ensure(int(c["deadline_ns"]) == requested <= sent <= int(c["flushed_ns"]), folder)
        if prev is not None:
            ensure(sent - prev >= 10_500_000, folder)
        prev = sent
        delays.append((sent - requested) / 1e6)
    ensure(max(delays) < 14 and sorted(delays)[int(0.99 * len(delays))] < 3, folder)
    ensure(abs(int(source["elapsed_ns"]) / 5_320_000_000 - 1) < 0.0025, folder)
    for phase in ("start", "end"):
        for feature in ("window", "crate"):
            field = phase + "_" + feature + "_"
            ensure(abs(float(source[field + "dx"])) <= 20, folder)
            ensure(abs(float(source[field + "dy"])) <= 10, folder)
            ensure(float(source[field + "mae"]) <= 30, folder)


def check_means(index, samples):
    """Recompute each plotted average from the source rows, one launch per weight."""
    from .comparisons import KEYS

    cells = {}
    for r in samples:
        key = r["run"]
        spec = index[key]
        for field in ["series", "block", "position", "arm", "build", "skip_application_workarounds"]:
            ensure(r[field] == spec[field], (key, field))
        if r["series"] not in ("main", "cross", "opt", "mechanism"):
            continue
        ensure(spec["role"] == r["series"], key)
        ensure(r["segment"] in ("stable", "pan") and abs(float(r["present_ratio"]) - 3) < 0.025, key)
        groups = [r["series"]]
        if r["series"] in ("main", "cross") and r["arm"] in ("A", "B"):
            groups.append("unflagged")
        for name in groups:
            cells.setdefault((name, r["segment"], r["arm"]), []).append(r)
    for row in table(DATA / "means.csv"):
        coord = row["series"], row["segment"], row["arm"]
        records = cells.pop(coord)
        ensure(len(records) == len({v["run"] for v in records}) == int(row["n"]), coord)
        for k in KEYS:
            values = [float(v[k]) for v in records if v.get(k)]
            if not values:
                ensure(not row.get(k), (coord, k))
                continue
            equivalent(row[k], statistics.mean(values), (coord, k))
    ensure(not cells, "Mean table is incomplete")
    design = {row["tag"]: row for row in table(DATA / "plan.csv")}
    expected = {
        tag
        for tag, r in design.items()
        if r["series"] in ("main", "opt", "cross") and not (r["series"] == "main" and r["block"] == "4")
    }
    for tag, r in index.items():
        if r["role"] not in ("main", "opt", "cross"):
            continue
        logical = tag.removesuffix("-r1").removesuffix("-r2")
        expected.remove(logical)
        plan = design[logical]
        for a, b in [
            ("version", "build"),
            ("order", "position"),
            ("series", "series"),
            ("arm", "arm"),
            ("block", "block"),
        ]:
            ensure(plan[a] == r[b], (tag, a))
        correct = "unset" if plan["mode"] == "base" else "skip_application_workarounds"
        ensure(r["VKD3D_CONFIG"] == correct, tag)
    ensure(not expected, "Missing planned comparison")
    for group, signatures in {
        "main": ["AB", "BA", "BA"],
        "cross": ["ACDB", "CBAD", "BDCA", "DABC"],
        "opt": ["AB", "BA"],
    }.items():
        for i, order in enumerate(signatures, 1):
            observed = "".join(
                r["arm"] for r in index.values() if r["role"] == group and int(r["block"]) == i
            )
            ensure(observed == order, (group, i, order))
    print("Verified plotted means, three direct pairs, four four-way blocks and two overlay pairs")


def check_data(index):
    scores = table(DATA / "samples.csv")
    checked = {r["run"]: r for r in table(DATA / "checks.csv")}
    exclusions = {r["attempt"] for r in table(DATA / "exclusions.csv")}
    seen = set()
    for r in scores:
        key = r["run"]
        ensure(key in index and key not in exclusions, key)
        source = checked[key]
        ensure(r["arm"] == index[key]["arm"] and r["build"] == index[key]["build"], key)
        ensure((key, r["segment"]) not in seen, key)
        seen.add((key, r["segment"]))
        folder = DATA / "runs" / key
        path = folder / r["segment"]
        streams = [numbers(path / (f + ".csv")) for f in ("presents", "neural", "display", "xpresent")]
        values = summarize(int(r["duration_ns"]), *streams)
        for k, v in values.items():
            equivalent(r[k], v, (key, k))
        if r["segment"] == "stable":
            ensure(int(r["duration_ns"]) == 30_000_000_000, key)
            ensure(int(source["off1_evaluations"]) == 0 and int(source["on1_evaluations"]) > 18, key)
        if r["segment"] == "pan":
            check_route(folder, source)
            hud = table(path / "hud.csv")
            equivalent(r["hud_n"], len(hud), key)
            equivalent(r["health_min"], min(float(h["red_fraction"]) for h in hud), key)
        if (path / "client.csv").exists():
            client = table(path / "client.csv")
            equivalent(
                r["resident_median_GiB"],
                statistics.median(int(c["resident_vram_bytes"]) for c in client) / 2**30,
                key,
            )
            for engine in ("gfx", "compute"):
                k = "drm-engine-" + engine + "_ns"
                if k in client[0]:
                    elapsed = int(client[-1]["t_ns"]) - int(client[0]["t_ns"])
                    equivalent(r[engine + "_busy_pct"], 100 * int(client[-1][k]) / elapsed, (engine, key))
    witnesses = {r["run"]: r for r in table(DATA / "motion-checks.csv")}
    for tag, r in index.items():
        if r["role"] in ("main", "cross", "opt", "mechanism"):
            ensure((tag, "pan") in seen and tag in witnesses, tag)
            v = witnesses[tag]
            ensure(int(v["attempted"]) == 20 and int(v["over_threshold"]) > 0, tag)
            if r["role"] in ("cross", "opt", "mechanism"):
                ensure(0.8 < float(v["sample_1_s"]) < 1.5, tag)
                ensure(3.5 < float(v["sample_3_s"]) < 4.3, tag)
        if r["role"] in ("interrupted", "focus", "excluded"):
            ensure(not any(k == tag for k, _ in seen), tag)
    ensure(all((key, "pan") in seen for key, seg in seen if seg == "stable"), "missing pan")
    ensure(len(scores) == 72, "Expected 72 measured pacing intervals")
    print("Replayed", len(scores), "measured intervals")
    check_means(index, scores)
    check_rows("paired", pairs(scores))
    changes = list(compare(scores))
    check_rows("effects", changes)
    for group in ("main", "cross"):
        for r in changes:
            if r["series"] != group or r["segment"] != "pan" or r["contrast"] == "interaction":
                continue
            if r["metric"] in {"render_fps", "present_cv_pct", "present_p99_ms", "fb_changes_s"}:
                print(
                    f"{group} {r['contrast']} {r['metric']:20s} {r['from_mean']:.3f} -> {r['to_mean']:.3f}   ({r['blocks']} pairs)"
                )
    each = table(DATA / "response.csv")
    for observation in each:
        valid = float(observation["first_new_ms"]) < 250 and float(observation["noise"]) < 1.5
        ensure(valid == bool(int(observation["accepted"])), observation["run"])
    check_rows("latency", response_groups(each))
    coverage = list(cadence(DATA))
    check_rows("cadence", coverage)
    for sample, record in zip(scores, coverage, strict=True):
        equivalent(sample["fb_changes_s"], record["switches_observed_s"], sample["run"])
        equivalent(sample["missing_vblanks"], record["missed_sequences"], sample["run"])
        ensure(
            record["switches_observed_s"] <= record["switches_upper_s"] <= float(sample["refresh_hz"]) + 1e-4,
            sample["run"],
        )
    check_rows("order", paired_summary(DATA))
    check_rows("all-attempts", reinstated(DATA))


def verify_diagnostics(index):
    captured = table(DATA / "diagnostic-checks.csv")
    expected = [tag for tag, r in index.items() if r["series"] in ("trace", "timing")]
    ensure([r["run"] for r in captured] == expected, "Diagnostic ledger coverage")
    phase_rows = table(DATA / "phases.csv")
    queue_rows = table(DATA / "queues.csv")
    for row in captured:
        tag = row["run"]
        run = index[tag]
        for k in ("launch", "role", "series", "arm", "build"):
            ensure(row[k] == run[k], (tag, k))
        motion_seen = min(float(row[k]) for k in ("first_patch", "last_patch", "turn_patch")) > 5
        ensure(motion_seen == bool(int(row["observed"])), tag)
        selected = row["role"] != "excluded"
        scenes = {"pan", "stationary", "turn"}
        phase = [r for r in phase_rows if r["run"] == tag]
        queue = [r for r in queue_rows if r["run"] == tag]
        for group, permitted in ((phase, selected), (queue, run["role"] == "trace")):
            ensure(len(group) == (3 if permitted else 0), tag)
            ensure({r["segment"] for r in group} == (scenes if permitted else set()), tag)
        if not selected:
            continue
        ensure(motion_seen and row["role"] == row["series"], tag)
        ensure(int(row["complete_records"]) == int(row["timed_pairs"]) > 0, tag)
        ensure(float(row["period_ns"]) == 10 and int(row["rejected_sequences"]) == 0, tag)
        ensure("debug_utils" in run["VKD3D_CONFIG"].split(","), tag)
        if not queue:
            continue
        folder = DATA / "diagnostics" / tag
        events = table(folder / "queues.csv")
        ensure(all(r["calibrated"] == "1" for r in queue + events), tag)
        ensure(int(row["all_tracked_commands"]) == int(row["complete_records"]), tag)
        ensure(len(events) <= int(row["all_tracked_commands"]), tag)
        buckets = table(folder / "volume.csv")
        ensure(sum(int(r["batches"]) for r in buckets) <= int(row["recorded_submissions"]), tag)
        ensure(len({r["queue"] for r in buckets}) <= int(row["queue_identities"]), tag)
        ensure(
            int(row["initialization_reused_queue_addresses"]) >= int(row["traced_reused_queue_addresses"]),
            tag,
        )
        ensure(all(0 <= int(e["calibration_error_ns"]) < 10000 for e in events), tag)
        for scene in scenes:
            ray = next(x["ray_n"] for x in queue if x["segment"] == scene)
            ensure(sum(e["segment"] == scene and e["kind"] == "ray" for e in events) == int(ray), tag)
    print("Verified", len(captured), "diagnostic attempts against the ledger and accepted scenes")


def verify_playthroughs(index):
    landmarks = table(DATA / "review-checks.csv")
    reviewed = {tag for tag, r in index.items() if r["role"] == "review"}
    ensure({r["run"] for r in landmarks} == reviewed and len(reviewed) == 2, "Review coverage")
    samples = table(DATA / "samples.csv")
    checks = {r["run"]: r for r in table(DATA / "checks.csv")}
    names = ["stable-a", "stable-b", "pan-ready", "pan-end", "reloaded-b"]
    for tag in reviewed:
        valid = [r for r in landmarks if r["run"] == tag]
        order = [(r["frame"], r["region"]) for r in valid]
        ensure(order == list(itertools.product(names, ("window", "crate"))), tag)
        first_miss = "passed"
        for r in valid:
            passes = abs(int(r["dx"])) <= 20 and abs(int(r["dy"])) <= 10 and float(r["mae"]) <= 30
            ensure(bool(int(r["within_tolerance"])) == passes, (tag, r["frame"]))
            if not passes and first_miss == "passed":
                first_miss = r["frame"]
            if r["frame"] == "reloaded-b":
                ensure(passes and int(r["dx"]) == int(r["dy"]) == 0, tag)
                for key in ("dx", "dy", "mae"):
                    equivalent(checks[tag]["reload_" + r["region"] + "_" + key], float(r[key]), tag)
        ensure(all(r["lead_result"] == first_miss for r in valid), tag)
        windows = [r["segment"] for r in samples if r["run"] == tag]
        ensure(sorted(windows) == ["npc", "reloaded", "traverse"], tag)
        for phase in ("1", "2"):
            ensure(int(checks[tag]["off" + phase + "_evaluations"]) == 0, tag)
            ensure(int(checks[tag]["on" + phase + "_evaluations"]) > 18, tag)
    print("Verified both unscored reviews, reload landmarks and F6 checks")


def verify():
    verify_files()
    index = check_logs()
    check_images(index)
    check_provenance(index)
    check_host_events(index)
    check_data(index)
    verify_diagnostics(index)
    verify_playthroughs(index)
    for title, analyze in [
        ("motion", motion),
        ("phases", phases),
        ("queues", queues),
        ("edges", responses),
        ("queue-volume", volume),
    ]:
        check_rows(title, analyze(DATA / "diagnostics"))
    print("All 72 pacing intervals and their separate diagnostics matched.")
