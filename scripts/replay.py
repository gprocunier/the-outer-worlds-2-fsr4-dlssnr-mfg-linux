#!/usr/bin/env python3
"""Recompute performance metrics from the published, time-relative observations."""

import csv
import json
import statistics as st
from collections import Counter, defaultdict
from itertools import pairwise
from math import isclose
from pathlib import Path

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


def main():
    for name, prefix, count in (("December 19", "", 28), ("December 22", "enabler/", 33)):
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
    print("All 61 intervals matched. Optical flow, motion, HUD and camera responses matched.")


if __name__ == "__main__":
    main()
