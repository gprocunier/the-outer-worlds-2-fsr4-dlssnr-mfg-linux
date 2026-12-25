#!/usr/bin/env python3
"""Recompute performance metrics from the published, time-relative observations."""

import csv
import json
import statistics as st
from collections import Counter, defaultdict
from itertools import pairwise
from math import isclose
from pathlib import Path

from pacing.verify import verify as check_pacing

DATA = Path(__file__).resolve().parents[1] / "docs" / "data"


def rows(name):
    with (DATA / f"{name}.csv").open(encoding="utf-8", newline="") as file:
        yield from csv.DictReader(file)


def samples(name):
    grouped = defaultdict(list)
    for row in rows(name):
        key = row.pop("sample")
        grouped[key].append({k: int(v) for k, v in row.items()})
    return grouped


def check(ok, message):
    if not ok:
        raise ValueError(message)


def intervals(times):
    gaps = [(b - a) / 1e6 for a, b in pairwise(times)]
    check(gaps and min(gaps) > 0, "Empty or nonmonotonic series")
    return gaps


def cadence(times):
    """Use an active one-pass NR sequence as a proxy for real-frame cadence."""
    delta = intervals(times)
    q = st.quantiles(delta, n=100)
    return {
        "nr_interval_p50_ms": st.median(delta),
        "nr_interval_p95_ms": q[94],
        "nr_interval_p99_ms": q[98],
    }


def derive(present, neural, display, gpu):
    gaps = intervals([p["t_ns"] for p in present])
    seconds = (present[-1]["t_ns"] - present[0]["t_ns"]) / 1e9
    tlas = present[-1]["tlas"] - present[0]["tlas"]
    rays = present[-1]["ray_calls"] - present[0]["ray_calls"]
    # This is a scene-specific control result, independent of the requested FG ratio.
    rendered = tlas / 2
    check(rendered > 0 and gpu, "Missing ray tracing or GPU samples")
    q = st.quantiles(gaps, n=100)
    result = {
        "render_fps": rendered / seconds,
        "presents_per_s": len(gaps) / seconds,
        "ratio": len(gaps) / rendered,
        "rt_calls": rays,
        "tlas_builds": tlas,
        "ray_calls_per_render": rays / rendered,
        "present_p50_ms": st.median(gaps),
        "present_p95_ms": q[94],
        "present_p99_ms": q[98],
        "present_max_ms": max(gaps),
        "peak_device_GiB": max(v["vram_bytes"] for v in gpu) / 2**30,
        "busy_pct": st.mean(v["busy_percent"] for v in gpu),
    }
    if neural:
        check(
            all(n["layer"] == 1 and n["pass"] == 0 and 0 < n["network_ns"] <= n["total_ns"] for n in neural),
            "Unexpected NR query",
        )
        times = [n["total_ns"] / 1e6 for n in neural]
        result.update(
            nr_evals=len(times),
            nr_gpu_ms=st.median(times),
            nr_p95_ms=st.quantiles(times, n=100)[94],
            network_ms=st.median(n["network_ns"] / 1e6 for n in neural),
        )
    if display:
        dt = (display[-1]["t_ns"] - display[0]["t_ns"]) / 1e9
        count = display[-1]["vblank"] - display[0]["vblank"]
        changes = [r["t_ns"] for r in display if r["changed"]]
        pauses = intervals(changes)
        result.update(
            display_fb_changes_per_s=len(changes) / dt,
            refresh_hz=count / dt,
            vblank_samples_missed=count + 1 - len(display),
            fb_change_p50_ms=st.median(pauses),
            fb_change_p95_ms=st.quantiles(pauses, n=100)[94],
            fb_change_max_ms=max(pauses),
        )
    return result


def replay(prefix="", expected_count=28):
    series = [samples(prefix + name) for name in ("presents", "neural", "display", "gpu")]
    recorded = [*rows(prefix + "matrix"), *rows(prefix + "segments")]
    expected = {f"{r['run']}.{r['segment']}" for r in recorded}
    check(
        len(expected) == len(recorded) == expected_count and set(series[0]) == expected,
        "Incomplete capture set",
    )
    check(all(set(g) <= expected for g in series), "Unexpected samples")
    for row in recorded:
        key = f"{row['run']}.{row['segment']}"
        present, neural, display, gpu = [g.get(key, []) for g in series]
        for stream in (present, neural, display, gpu):
            check(
                all(0 <= r["t_ns"] < float(row["seconds"]) * 1e9 + 5100 for r in stream),
                f"{key} timestamp outside interval",
            )
        check(bool(row["nr_evals"]) == bool(neural), f"{key} missing or unexpected NR")
        check(bool(row["refresh_hz"]) == bool(display), f"{key} missing or unexpected display")
        metrics = derive(present, neural, display, gpu)
        if prefix in ("trunk26/", "trunk40/") and neural:
            metrics.update(cadence([n["t_ns"] for n in neural]))
        for k, value in metrics.items():
            check(isclose(value, float(row[k]), abs_tol=0.0000051, rel_tol=0), f"{key} mismatch in {k}")
        yield key, metrics


def supplemental():
    motion = json.loads((DATA / "motion-proof.json").read_text())
    displacements = list(rows("motion"))
    check(Counter(r["shift_px"] for r in displacements) == motion["shift_counts_px"], "Unexpected motion")
    check(
        len(displacements) == motion["transitions"] == motion["captured_bands"] - 1,
        "Invalid transition count",
    )
    for col, ref in (
        ("static_mae", "median_zero_shift_green_mae"),
        ("aligned_mae", "median_aligned_green_mae"),
    ):
        check(st.median(float(r[col]) for r in displacements) == motion[ref], "Incorrect motion error")
    hud = list(rows("hud"))
    check(len(hud) == 530 and min(float(r["red_fraction"]) for r in hud) == 1.0, "HUD measurements changed")
    for name, count, expected in (("installed", 20, 85.464979), ("sync", 19, 139.159032)):
        times = [
            float(r["first_new_ms"]) for r in rows("response") if r["run"] == name and int(r["accepted"])
        ]
        check(len(times) == count and isclose(st.median(times), expected), f"{name} response changed")


def check_enabler():
    """Check the matched second dataset and the independent optical-flow timings."""
    prefix = "enabler/"
    report = json.loads((DATA / prefix / "checks.json").read_text())
    observations = defaultdict(list)
    controls = {row["run"] for row in rows(prefix + "matrix")}
    check(len(controls) == 15 and controls == set(report), "Incomplete 4.11 report")
    for row in rows(prefix + "response"):
        valid = float(row["noise"]) < 1.5 and float(row["first_new_ms"]) < 250
        check(valid == bool(int(row["accepted"])), "Inconsistent response filter")
        if valid:
            observations[row["run"]].append(float(row["first_new_ms"]))
    hud = defaultdict(list)
    for row in rows(prefix + "hud"):
        red = float(row["red_fraction"])
        check(0 <= red <= 1, "Invalid health-bar reading")
        hud[row["run"]].append(red)
    check(controls == set(hud) and set(observations) <= controls, "Missing or unmatched run")
    for name, record in report.items():
        times = observations.get(name, [])
        if "response" in record:
            expected = record["response"]
            check(len(times) == expected["samples"], f"{name} input sample count")
            check(st.median(times) == expected["median_ms"], f"{name} response median")
            check(st.quantiles(times, n=10)[8] == expected["p90_ms"], f"{name} response p90")
        values = hud[name]
        check(
            record["hud"] == {"count": len(values), "min": min(values), "median": st.median(values)},
            f"{name} HUD",
        )
    for name in ("trunk", "relaunch", "full", "repeat"):
        r = report[name]
        check(r["f6"]["off"] == 0 and r["f6"]["restored"] > 20, "F6 state")
        check(r["dispatch_flags"] == "0x10100000" and r["version"] == "4.11.0.25", "Unexpected provider")
    proof = json.loads((DATA / prefix / "probes.json").read_text())
    motion = proof["gb"]["motion"]
    displacements = list(rows(prefix + "motion"))
    check(len(displacements) == motion["transitions"] == motion["unique_sha256"] - 1 == 319, "Motion count")
    check(Counter(r["shift_px"] for r in displacements) == motion["shift_counts_px"], "Motion changed")
    for col, ref in (
        ("static_mae", "median_zero_shift_green_mae"),
        ("aligned_mae", "median_aligned_green_mae"),
    ):
        check(st.median(float(r[col]) for r in displacements) == motion[ref], "Mismatch in strip error")
    completions = defaultdict(set)
    for row in rows(prefix + "xpresent"):
        if not int(row["skipped"]):
            completions[row["sample"]].add(int(row["counter"]))
    for name, expected in (("baseline", 1556), ("trunk", 4113), ("relaunch", 4123)):
        check(len(completions[name + ".stable"]) == expected, f"{name} completion counters")
    flow = json.loads((DATA / prefix / "flow.json").read_text())
    timings = defaultdict(list)
    for row in rows(prefix + "flow"):
        values = timings[(row["version"], row["segment"])]
        check(int(row["n"]) == len(values) and int(row["elapsed_ns"]) > 0, "Invalid GPU timing")
        values.append(int(row["elapsed_ns"]))
    check(len(timings) == 6 and len(flow["dispatch_shapes"]) == 21, "Missing flow segments")
    for (version, segment), values in timings.items():
        expected = flow["versions"][version][segment]
        check(
            [len(values), st.median(values), st.quantiles(values, n=100)[94]] == expected,
            "Optical-flow mismatch",
        )
    for segment in ("stationary", "pan", "turn"):
        before, after = [st.median(timings[(v, segment)]) / 1e6 for v in ("4.9.0.15", "4.11.0.25")]
        yield segment, before, after


CONTROLS = ("control", "controlrepeat", "controlthird", "controlfourth")
CANDIDATES = ("full", "repeat", "third", "fourth")
QUIET = (("quietcontrol", "quietrepeat"), ("trunk", "relaunch"))
PAIRED_ORDER = (
    "control",
    "full",
    "repeat",
    "controlrepeat",
    "third",
    "controlthird",
    "controlfourth",
    "fourth",
)


def check_trunk26():
    """Replay the original .25 to .26 comparison, including its exact calibration counts."""
    yield from check_release("26")


def check_release(release):
    """Apply the same frame, HUD, response, motion and GPU checks to both TRUNK studies."""
    check(release in ("26", "40"), "Unknown comparison")
    latest = release == "40"
    builds = ("26", "40") if latest else ("25", "26")
    groups = (CONTROLS, CANDIDATES) if latest else (CONTROLS[:2], CANDIDATES[:2])
    prefix = f"trunk{release}/"
    folder = DATA / prefix
    configs = json.loads((folder / "checks.json").read_text())
    matrix = {r["run"]: r for r in rows(prefix + "matrix")}
    check(set(matrix) == set(configs) and len(configs) == (24 if latest else 15), "Incomplete TRUNK matrix")
    dialogue = configs["trunk"]["dialogue_f6"]
    check(
        dialogue["off"] == 0 and (dialogue["restored"] > 18 if latest else dialogue["restored"] == 55),
        "Dialogue NR toggle counts",
    )
    hud = defaultdict(list)
    active = defaultdict(list)
    durations = (
        {row["run"]: int(row["window_ns"]) for row in rows(prefix + "routes") if row["kind"] == "gameplay"}
        if latest
        else {}
    )
    response_trials = Counter()
    for row in rows(prefix + "hud"):
        value = float(row["red_fraction"])
        check(0 <= value <= 1, "Invalid HUD sample")
        hud[row["run"]].append(value)
        if latest:
            t = int(row["t_ns"]) + configs[row["run"]]["pan_hud"]["offset_ns"]
            if 0 <= t < durations[row["run"]]:
                active[row["run"]].append(value)
    check(set(hud) == set(configs), "Missing HUD traces")
    responses = defaultdict(list)
    for row in rows(prefix + "response"):
        response_trials[row["run"]] += 1
        check(int(row["trial"]) == response_trials[row["run"]], "Invalid input trial sequence")
        accepted = float(row["noise"]) < 1.5 and float(row["first_new_ms"]) < 250
        check(int(row["accepted"]) == int(accepted), "Response filter")
        if accepted:
            responses[row["run"]].append(float(row["first_new_ms"]))
    for name, record in configs.items():
        values = hud[name]
        check(
            record["hud"] == {"count": len(values), "min": min(values), "median": st.median(values)},
            f"{name} health bar",
        )
        if latest:
            bars = active[name]
            observed = record["pan_hud"]
            check(
                len(bars) == observed["count"]
                and min(bars) == observed["min"]
                and st.median(bars) == observed["median"],
                f"{name} HUD window",
            )
            check(response_trials[name] == 20, f"{name} response coverage")
            check(("response" in record) == (len(responses[name]) >= 16), f"{name} response sample threshold")
        if "response" in record:
            values = responses[name]
            r = record["response"]
            check(len(values) == r["samples"] and st.median(values) == r["median_ms"], f"{name} response")
            check(st.quantiles(values, n=10)[8] == r["p90_ms"], f"{name} response p90")
        if name in ("baseline", "baselineagain", "quality", "nr"):
            version = "none"
        elif name in groups[0] or name in QUIET[0]:
            version = "4.11.0." + builds[0]
        else:
            version = "4.11.0." + builds[1]
        check(record["version"] == version, f"{name} version")
        if version != "none":
            check(matrix[name]["frame_generation"] == "Artur " + version, f"{name} provider")
            if latest:
                check(record["overlay_and_logging"] == (name not in QUIET[0] + QUIET[1]), "Overlay profile")
            flags = (
                "auto" if name in ("standard", "latency", "standardrepeat", "latencyrepeat") else "0x10100000"
            )
            check(
                record["dispatch_flags"] == flags and abs(float(matrix[name]["ratio"]) - 3) < 0.02,
                f"{name} flags or static multiplier",
            )
        if name not in ("baseline", "baselineagain", "quality", "mfg"):
            if latest:
                visual = record["visual"]
                regions = visual["regions"]
                clear = all(
                    regions[r]["on_off"] > 2 * regions[r]["on_restored"]
                    for r in ("tank_no_animated_screen", "barrels", "deck_vents")
                )
                check(clear == visual["clear"], f"{name} F6 image check")
            check(record["f6"]["off"] == 0 and record["f6"]["restored"] > 18, f"{name} F6")
            expected = "after" if name == "post" else "before"
            check(matrix[name]["neural_placement"] == expected, f"{name} placement")
            check(
                matrix[name]["nr_resolution"] == ("2560x1440" if name in ("post", "native") else "1705x960"),
                f"{name} input size",
            )
    for field in (
        "render_fps",
        "presents_per_s",
        "display_fb_changes_per_s",
        "present_p99_ms",
        "peak_device_GiB",
    ):
        a, b = [st.mean(float(matrix[k][field]) for k in group) for group in groups]
        yield field, a, b
    for phase, source in (
        ("stationary", matrix),
        ("pan", {r["run"]: r for r in rows(prefix + "segments") if r["segment"] == "pan"}),
    ):
        for field in ("render_fps", "nr_interval_p99_ms"):
            if phase == "stationary" and field == "render_fps":
                continue
            a, b = [st.mean(float(source[k][field]) for k in group) for group in groups]
            yield f"{phase} {field}", a, b
    sensors = defaultdict(set)
    for row in rows(prefix + "xpresent"):
        if not int(row["skipped"]):
            sensors[row["sample"]].add(int(row["counter"]))
    for name in ("baseline", "trunk", "relaunch"):
        for part in ("stable", "pan"):
            key = name + "." + part
            check(len(sensors[key]) > 0, f"{key} XWayland completions missing")
    pooled = [[value for case in group for value in responses[case]] for group in groups]
    check(
        all((len(group) >= 60 if latest else len(group) == 37) for group in pooled), "Missing accepted inputs"
    )
    yield "pooled response median ms", st.median(pooled[0]), st.median(pooled[1])
    probes = json.loads((folder / "probes.json").read_text())
    retained = tuple("gb" + b for b in builds)
    if latest:
        check(set(probes) == {*retained, "default", "warp", "text", "module"}, "Diagnostic set")
        for key in retained:
            report = probes[key]
            check(report["complete_cycles"] > 200 and report["unique"] > 0, "Missing measured cycles")
    else:
        for key, expected in (("gb25", (25, 60, 332)), ("gb26", (23, 54, 337)), ("default", (19, 46, 336))):
            report = probes[key]
            check(
                (report["unique"], report["dispatches_per_cycle"], report["complete_cycles"]) == expected,
                "Diagnostic pan",
            )
        for key in ("default", "warp", "text", "module"):
            trial = probes[key]
            check(
                trial["unique"] == 19 and trial["warp"] == 0 and trial["warp_ids"] == 7,
                f"{key} warp diagnostic",
            )
    movements = defaultdict(list)
    for row in rows(prefix + "motion"):
        series = movements[row["trial"]]
        check(int(row["transition"]) == len(series) + 1, "Motion samples out of order")
        series.append(row)
    check(
        set(movements) == set(probes) and {*retained, "default", "warp"} <= set(probes),
        "Missing motion probe",
    )
    for key, obs in movements.items():
        trial = probes[key]
        motion = trial["motion"]
        check(trial["build"] == (builds[0] if key == retained[0] else builds[1]), "Motion probe version")
        check(trial["optical"] > 0 and trial["count"] >= trial["optical"], "No Enabler dispatch sample")
        check(motion["readback_perturbs_timing"] and motion["captured_bands"] == 320, "Motion capture length")
        if key in retained and latest:
            check(
                motion["unique_sha256"] == 320 and 100 <= motion["trace_rays_calls"] <= 111,
                "Unexpected retained-profile readback",
            )
            check(
                motion["tlas_builds"] == 2 * motion["trace_rays_calls"]
                and abs(motion["nr_evaluations"] - motion["trace_rays_calls"]) <= 2,
                "Motion coverage",
            )
        elif key in retained:
            check(
                motion["unique_sha256"] == 320
                and motion["tlas_builds"] == 210
                and motion["trace_rays_calls"] == 105
                and motion["nr_evaluations"] == 106
                and motion["shift_counts_px"] == {"-4": 9, "-3": 310},
                "Unexpected retained-profile motion probe",
            )
        check(len(obs) == motion["transitions"] == motion["captured_bands"] - 1, "Motion sequence length")
        check(Counter(r["shift_px"] for r in obs) == motion["shift_counts_px"], "Motion shifts")
        for col, ref in (
            ("static_mae", "median_zero_shift_green_mae"),
            ("aligned_mae", "median_aligned_green_mae"),
        ):
            check(st.median(float(r[col]) for r in obs) == motion[ref], "Motion alignment")
    recorded = json.loads((folder / "dispatch.json").read_text())
    series = defaultdict(list)
    for row in rows(prefix + "dispatch"):
        key = row["trial"], row["segment"]
        t, flow, one, two = (int(row[k]) for k in ("offset_ns", "optical_ns", "first_ns", "second_ns"))
        check(min(t, flow, one, two) > 0, "Invalid dispatch reading")
        if series[key]:
            check(t > series[key][-1][0], "Non-monotonic dispatch samples")
        series[key].append((t, flow, one, two, one + two, flow + one + two))
    check(
        set(recorded) == {b + "-" + trial for b in builds for trial in "ab"} and len(series) == 12,
        "Missing GPU run",
    )
    segments = ("stationary", "pan", "turn")
    for key, run in recorded.items():
        check(run["build"] == key[:2] and run["period"] > 0, f"{key} provider or timestamp unit")
        check(
            run["total"] == run["matched"] == run["completed"] and not run["invalid"] and run["bad"] == 0,
            f"{key} dispatch tracking",
        )
        shape = [len(x) for x in run["shape"]]
        check(shape == ([21, 19, 16] if key.startswith("25") else [21, 16, 13]), f"{key} dispatch dimensions")
        check(run["shape"][0] == recorded[builds[0] + "-a"]["shape"][0], "Optical-flow shape drift")
        check(run["shape"] == recorded[key[:2] + "-a"]["shape"], "Dispatch grids changed on repeat")
        for seg in segments:
            group = series[key, seg]
            reference = run["segments"][seg]
            check(len(group) == reference["count"] and len(group) > 150, "GPU sample count")
            for i, label in enumerate(("flow", "first", "second", "combined", "subtotal"), 1):
                times = [x[i] for x in group]
                check(
                    [st.median(times), st.quantiles(times, n=100)[94]] == reference[label],
                    f"{key} {seg} {label}",
                )
    for seg in segments:
        for label in ("flow", "combined"):
            a, b = [
                st.mean(recorded[code + "-" + letter]["segments"][seg][label][0] for letter in "ab") / 1e6
                for code in builds
            ]
            yield f"{seg} {label} ms", a, b


def check_routes():
    """Join relative camera markers to scored intervals and separate diagnostic launches."""
    recipe = json.loads((DATA.parent / "benchmark/route-example.json").read_text())
    recipes = {r["id"]: r["legs"] for r in recipe["segments"] if "legs" in r}
    targets = {}
    for day, prefix in (("19", ""), ("22", "enabler/"), ("24", "trunk26/")):
        for row in rows(prefix + "segments"):
            if row["segment"] == "pan":
                targets["2026-12-" + day, row["run"], "gameplay", "pan"] = float(row["seconds"])
    for row in rows("enabler-logs/index"):
        if row["dataset"].startswith(("trunk40/", "pacing/")):
            continue  # Later studies have separate input schedules and verifiers.
        phases = {"timing": ("pan", "turn"), "motion": ("forward",)}.get(row["kind"], ())
        for phase in phases:
            targets[row["date_utc"], row["run"], row["kind"], phase] = None
    legs = defaultdict(list)
    for row in rows("route-legs"):
        key = row["date_utc"], row["run"], row["kind"], row["segment"]
        legs[key].append(row)
    check(len(targets) == 63 and targets.keys() == legs.keys(), "Camera route coverage")
    elapsed = {}
    for key, group in legs.items():
        commands = recipes["pan" if key[-1] == "pan" else "turn"]
        check(len(commands) == len(group), "Missing camera leg")
        end = None
        for i, (row, cmd) in enumerate(zip(group, commands, strict=True), 1):
            event = [int(row[f]) for f in ("leg", "dx", "dy", "updates", "delay_ms")]
            check(event == [i, cmd["dx"], cmd["dy"], cmd["steps"], cmd["delay_ms"]], "Camera recipe changed")
            start = int(row["command_ns"])
            check(start >= 0 and (end is None or start == end), "Camera markers out of order")
            end = int(row["next_marker_ns"])
            check(end > start, "Camera leg duration")
        elapsed[key] = end / 1e9
        if targets[key] is not None:
            check(isclose(elapsed[key], targets[key], abs_tol=0.00000501), "Pan duration mismatch")
    for kind, phase, a, b in (
        ("gameplay", "pan", ("control", "controlrepeat"), ("full", "repeat")),
        ("timing", "pan", ("flow-25-a", "flow-25-b"), ("flow-26-a", "flow-26-b")),
        ("timing", "turn", ("flow-25-a", "flow-25-b"), ("flow-26-a", "flow-26-b")),
    ):
        means = [st.mean(elapsed["2026-12-24", run, kind, phase] for run in pair) for pair in (a, b)]
        yield f"{kind} {phase} duration s", *means


def check_cycles():
    """Compare measured cycle templates across versions and against the independent timing layer."""
    prefix = "trunk40/"
    metadata = json.loads((DATA / prefix / "probes.json").read_text())
    stages = json.loads((DATA / prefix / "dispatch.json").read_text())
    traces = defaultdict(list)
    kernels = set()
    for row in rows(prefix + "cycle"):
        key = row["trial"]
        check(len(traces[key]) == int(row["index"]), "Dispatch sequence index")
        values = tuple(int(row[k]) for k in ("kernel", "x", "y", "z", "buffer", "warp_candidate"))
        kernel, x, y, z, buffer, warp = values
        check(kernel > 0 and buffer >= 0 and warp in (0, 1), "Invalid kernel alias")
        check((x, y, z) == (0, 0, 0) or min(x, y, z) > 0, "Invalid grid")
        kernels.add(kernel)
        traces[key].append(values)
    check(kernels == set(range(1, len(kernels) + 1)), "Missing kernel ordinal")
    check(traces.keys() == metadata.keys(), "Incomplete cycle record")
    for key, sequence in traces.items():
        probe = metadata[key]
        check(
            len(sequence) == probe["dispatches_per_cycle"]
            and len({r[0] for r in sequence}) == probe["unique"]
            and len(sequence) * probe["complete_cycles"]
            <= probe["count"]
            < len(sequence) * (probe["complete_cycles"] + 2),
            "Diagnostic cycle size",
        )
        check(probe["warp"] == sum(r[-1] for r in sequence) == 0 and probe["warp_ids"] == 7, "Warp evidence")
        if key in ("gb26", "gb40"):
            slices = (sequence[:21], sequence[22:38], sequence[38:51])
            check([{r[4] for r in region} for region in slices] == [{0}, {0}, {1}], "Command buffers")
            for label in ("a", "b"):
                timed = stages[probe["build"] + "-" + label]
                check(
                    [[list(r[1:4]) for r in region] for region in slices] == timed["shape"],
                    "Timed regions differ from the cycle trace",
                )
        else:
            check(sequence == traces["default"], "Unexpected change in requested-mode GPU work")
    check(traces["gb26"][:21] == traces["gb40"][:21], "Optical-flow sequence changed")
    return traces


def delivery_rows():
    """Keep successful API calls, XWayland completions and output framebuffer changes separate."""
    prefix = "trunk40/"
    presents, xevents, display = (samples(prefix + name) for name in ("presents", "xpresent", "display"))
    times = {
        (r["run"] + ".pan"): int(r["window_ns"]) for r in rows(prefix + "routes") if r["kind"] == "gameplay"
    }
    for r in rows(prefix + "matrix"):
        times[r["run"] + ".stable"] = round(float(r["seconds"]) * 1e9)
    check(set(times) == set(xevents), "Missing XWayland record")
    for key, duration in sorted(times.items()):
        x = xevents[key]
        fb = display[key]
        check(
            all(0 <= r["relative_us"] * 1000 < duration and r["skipped"] in (0, 1) for r in x)
            and all(a["relative_us"] <= b["relative_us"] for a, b in pairwise(x)),
            "XWayland timing or mode",
        )
        check(
            fb[0]["changed"] == 0
            and all(r["changed"] in (0, 1) for r in fb)
            and all(a["vblank"] < b["vblank"] for a, b in pairwise(fb)),
            "Unexpected display sequence",
        )
        changes = [r["t_ns"] for r in fb if r["changed"]]
        counters = {r["counter"] for r in x if not r["skipped"]}
        check(counters and changes, "Empty output observation")
        gaps = intervals([r["t_ns"] for r in presents[key]])
        refresh_ms = (fb[-1]["t_ns"] - fb[0]["t_ns"]) / (fb[-1]["vblank"] - fb[0]["vblank"]) / 1e6
        yield {
            "sample": key,
            "window_ns": duration,
            "present_intervals": len(gaps),
            "below_refresh_period_pct": round(100 * sum(gap < refresh_ms for gap in gaps) / len(gaps), 5),
            "x_completions": len(x),
            "x_skipped": sum(r["skipped"] for r in x),
            "distinct_msc": len(counters),
            "msc_per_s": round(len(counters) * 1e9 / duration, 5),
            "vblanks": len(fb),
            "missing_vblanks": fb[-1]["vblank"] - fb[0]["vblank"] + 1 - len(fb),
            "fb_changes": len(changes),
            "max_change_gap_ms": round(max(intervals(changes)), 5),
        }


def check_delivery():
    calculated = [{k: str(v) for k, v in row.items()} for row in delivery_rows()]
    check(list(rows("trunk40/delivery")) == calculated, "Display observations differ from the raw traces")


def client_memory():
    """Check resident buffers on the game's single observed discrete-GPU client."""
    accounting = samples("trunk40/client")
    quiet_names = QUIET[0] + QUIET[1]
    phases = ("stable", "pan")
    check(
        set(accounting) == {f"{run}.{phase}" for run in quiet_names for phase in phases},
        "Game-client memory coverage",
    )
    usage = {}
    for sample, readings in accounting.items():
        duration = 30 if sample.endswith(".stable") else 5.32
        check(
            len(readings) >= duration * 3.5
            and readings[0]["t_ns"] < 300_000_000
            and readings[-1]["t_ns"] > (duration - 0.3) * 1e9,
            "Truncated game-client sample",
        )
        for r in readings:
            check(0 <= r["t_ns"] < (duration + 0.02) * 1e9, "Client reading outside sample")
            check(
                0 < r["resident_vram_bytes"] <= r["total_vram_bytes"]
                and r["resident_vram_bytes"] <= r["device_vram_bytes"]
                and 0 <= r["shared_vram_bytes"] <= r["total_vram_bytes"],
                "Inconsistent VRAM counters",
            )
        check(
            all(0 < b["t_ns"] - a["t_ns"] < 400_000_000 for a, b in pairwise(readings)),
            "Game-client sampling cadence",
        )
        usage[sample] = st.median(r["resident_vram_bytes"] for r in readings) / 2**30
    return usage


def compare_profiles():
    """Keep equal weight per run. Pair only adjacent controls with identical overlay settings."""
    stable = {r["run"]: r for r in rows("trunk40/matrix")}
    pans = {r["run"]: r for r in rows("trunk40/segments") if r["segment"] == "pan"}
    client = client_memory()
    for name, groups in (("instrumented", (CONTROLS, CANDIDATES)), ("overlay_off", QUIET)):
        for phase, source in (("stable", stable), ("pan", pans)):
            for metric in (
                "render_fps",
                "presents_per_s",
                "display_fb_changes_per_s",
                "nr_gpu_ms",
                "peak_device_GiB",
                "present_p99_ms",
                "nr_interval_p99_ms",
                "fb_change_p95_ms",
                "client_median_GiB",
            ):
                if metric == "client_median_GiB":
                    if name == "instrumented":
                        continue
                    vals = [[client[f"{run}.{phase}"] for run in group] for group in groups]
                else:
                    vals = [[float(source[run][metric]) for run in group] for group in groups]
                a, b = map(st.mean, vals)
                deltas = [y - x for x, y in zip(*vals, strict=True)]
                yield {
                    "profile": name,
                    "segment": phase,
                    "metric": metric,
                    "pairs": len(deltas),
                    "mean_26": round(a, 6),
                    "mean_40": round(b, 6),
                    "change": round(b - a, 6),
                    "percent": round(100 * (b / a - 1), 4),
                    "min_pair_delta": round(min(deltas), 6),
                    "max_pair_delta": round(max(deltas), 6),
                }


def check_comparison():
    expected = [{k: str(v) for k, v in r.items()} for r in compare_profiles()]
    check(list(rows("trunk40/comparison")) == expected, "Matched comparison differs from observations")


def validate_inputs(row, events, commands):
    """Replay every relative input against the declared schedule, with no absolute host timestamps."""
    sequence = []
    deadline = 0
    for leg, command in enumerate(commands, 1):
        period = command["delay_ms"] * 1_000_000
        for _ in range(command["steps"]):
            sequence.append((leg, command["dx"], deadline, period))
            deadline += period
    check(len(events) == len(sequence) == int(row["inputs"]), "Missing camera update")
    lateness = []
    previous = None
    for index, (event, (leg, dx, target, period)) in enumerate(zip(events, sequence, strict=True)):
        actual = tuple(int(event[k]) for k in ("index", "leg", "dx", "deadline_ns"))
        check(actual == (index, leg, dx, target), "Camera step or deadline changed")
        sent, flushed = int(event["sent_ns"]), int(event["flushed_ns"])
        check(target <= sent <= flushed <= int(row["elapsed_ns"]), "Input outside route")
        check(previous is None or sent - previous >= 3 * period // 4, "Compressed camera inputs")
        lateness.append((sent - target) / 1e6)
        previous = sent
    lateness.sort()
    for name, value in zip(
        ("p50_ms", "p99_ms", "max_ms"),
        (st.median(lateness), lateness[int(len(lateness) * 0.99)], lateness[-1]),
        strict=True,
    ):
        check(isclose(float(row[name]), value, abs_tol=1e-8), "Deadline jitter mismatch")
    if row["segment"] == "pan":
        check(float(row["p99_ms"]) < 3 and float(row["max_ms"]) < 14, "Pan input deadline missed")
        for field in ("elapsed_ns", "window_ns"):
            check(abs(int(row[field]) / deadline - 1) < 0.0025, "Pan duration outside tolerance")


def check_routes40():
    """Use launch order, versions and game events to join this study independently of earlier dates."""
    prefix = "trunk40/"
    template = json.loads((DATA.parent / "benchmark/route-example.json").read_text())
    recipes = {r["id"]: r["legs"] for r in template["segments"] if "legs" in r}
    configs = json.loads((DATA / prefix / "checks.json").read_text())
    probes = json.loads((DATA / prefix / "probes.json").read_text())
    stages = json.loads((DATA / prefix / "dispatch.json").read_text())
    expected = {(run, "pan"): ("gameplay", c["version"]) for run, c in configs.items()}
    for trial, record in stages.items():
        for action in ("pan", "turn"):
            expected["flow-" + trial, action] = ("timing", "4.11.0." + record["build"])
    for trial, record in probes.items():
        expected["proof-" + trial, "forward"] = ("motion", "4.11.0." + record["build"])
    for suffix, build in zip("abc", ("26", "40", "40"), strict=True):
        expected["pilot" + suffix, "pan"] = ("pilot", "4.11.0." + build)
    pans = {r["run"]: float(r["seconds"]) for r in rows(prefix + "segments") if r["segment"] == "pan"}
    check(pans.keys() == configs.keys(), "Pan count differs from gameplay profiles")
    inputs = defaultdict(list)
    for r in rows(prefix + "inputs"):
        inputs[r["run"], r["segment"]].append(r)
    check(inputs.keys() == expected.keys(), "Inconsistent camera event coverage")
    sequence = {}
    ordered = {}
    durations = {}
    expected_landmarks = set()
    for row in rows(prefix + "routes"):
        run, kind, segment = row["run"], row["kind"], row["segment"]
        key = run, segment
        check(expected.pop(key, None) == (kind, row["version"]), "Camera study or build mismatch")
        order = int(row["order"])
        check(sequence.setdefault(order, run) == run, "Swapped launch order")
        check(
            ordered.setdefault(run, int(row["launch_number"])) == int(row["launch_number"]), "Mixed processes"
        )
        validate_inputs(row, inputs[key], recipes["pan" if segment == "pan" else "turn"])
        durations[key] = int(row["window_ns"]) / 1e9
        if kind == "gameplay":
            check(isclose(pans[run], durations[key], abs_tol=0.00000501), "Wrong pan interval")
        if segment == "pan":
            before = {"gameplay": ["stable-a", "pan-ready"], "pilot": ["warm-b"], "timing": ["stationary-b"]}
            extra = {"trunk": ["reloaded-b"], "quality": ["pan-settled"], "mfg": ["pan-settled"]}.get(run, [])
            for capture in [*before[kind], "pan-end", *extra]:
                for mark in ("window", "crate"):
                    expected_landmarks.add((run, capture, mark))
    check(not expected and set(sequence) == set(range(1, len(sequence) + 1)), "Incomplete camera records")
    check(tuple(sequence[i] for i in range(4, 12)) == PAIRED_ORDER, "Matched launch order")
    positions = [ordered[sequence[i]] for i in range(1, len(sequence) + 1)]
    check(all(a < b for a, b in pairwise(positions)), "Invalid chronology")
    for attempt in rows(prefix + "exclusions"):
        position = int(attempt["launch_number"])
        replacement = attempt["replacement"]
        if replacement.startswith("flow-"):
            matched_version = "4.11.0." + stages[replacement.removeprefix("flow-")]["build"]
        elif replacement.startswith("proof-"):
            matched_version = "4.11.0." + probes[replacement.removeprefix("proof-")]["build"]
        else:
            matched_version = configs[replacement]["version"]
        check(matched_version == attempt["version"], "Replaced build")
        check(position < ordered[replacement], "Retry precedes failed launch")
        positions.append(position)
    check(sorted(positions) == list(range(1, len(positions) + 1)), "Incomplete trial history")
    check(
        tuple(v for v in sequence.values() if v in QUIET[0] + QUIET[1])
        == ("quietcontrol", "trunk", "relaunch", "quietrepeat"),
        "Overlay-off launch order",
    )
    for row in rows(prefix + "landmarks"):
        key = row["run"], row["capture"], row["landmark"]
        check(key in expected_landmarks, "Unexpected landmark")
        expected_landmarks.remove(key)
        check(
            abs(int(row["dx"])) <= 20 and abs(int(row["dy"])) <= 10 and 0 <= float(row["mae"]) <= 30,
            f"Landmark drift at {key}",
        )
    check(not expected_landmarks, "Missing landmark")
    for segment, groups in (
        ("pan", (CONTROLS, CANDIDATES)),
        ("turn", (("flow-26-a", "flow-26-b"), ("flow-40-a", "flow-40-b"))),
    ):
        yield f"{segment} window s", *[st.mean(durations[run, segment] for run in group) for group in groups]


def main():
    for name, prefix, count in (
        ("December 19", "", 28),
        ("December 22", "enabler/", 33),
        ("December 24 · .26", "trunk26/", 33),
        ("December 24 · .40", "trunk40/", 51),
    ):
        print(name)
        for key, m in replay(prefix, count):
            print(
                f"{key:24} {m['render_fps']:6.2f} render FPS   {m['presents_per_s']:6.2f} presents/s   "
                f"{m['ratio']:.3f}×"
            )
    supplemental()
    for segment, before, after in check_enabler():
        print(
            f"Optical flow {segment:11}  {before:.5f} → {after:.5f} ms  ({100 * (after / before - 1):+.1f}%)"
        )
    print("Matched .25 → .26 trials")
    for field, before, after in (*check_routes(), *check_trunk26()):
        print(f"{field:28} {before:.5f} → {after:.5f}  ({100 * (after / before - 1):+.2f}%)")
    check_comparison()
    check_delivery()
    check_cycles()
    print("Matched .26 → .40 trials")
    for field, before, after in (*check_routes40(), *check_release("40")):
        print(f"{field:28} {before:.5f} → {after:.5f}  ({100 * (after / before - 1):+.2f}%)")
    print("December 25 · .40 vs experimental .41 and VKD3D pacing")
    check_pacing()
    print("All 217 intervals matched. Dispatch timing, camera, motion, HUD and response checks passed.")


if __name__ == "__main__":
    main()
