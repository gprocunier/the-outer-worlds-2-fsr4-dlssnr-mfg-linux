"""Describe Vulkan present clustering at the measured refresh interval, with two independent checks."""

import csv
import itertools
from bisect import bisect_left
from collections import Counter


def read_rows(file):
    with file.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def inspect(folder):
    presents = [int(row["t_ns"]) for row in read_rows(folder / "presents.csv")]
    xpresent = [r for r in read_rows(folder / "xpresent.csv") if int(r["mode"]) != 2]
    display = read_rows(folder / "display.csv")
    scanout = [(int(row["t_ns"]), int(row["sequence"])) for row in display]
    stamps = [t for t, _ in scanout]
    refresh = (stamps[-1] - stamps[0]) / (scanout[-1][1] - scanout[0][1])
    if not 6.9e6 < refresh < 7.0e6:
        raise ValueError("Unexpected display timing")
    distances = [b - a for a, b in itertools.pairwise(presents)]
    span = presents[-1] - presents[0]

    # At a uniformly chosen instant between the first and last call, how often
    # has no call started in the preceding display period? No bin origin needed.
    def quiet(periods):
        return 100 * sum(max(0, d - periods * refresh) for d in distances) / span

    # Cross-check by counting calls in actual complete [vblank_i, vblank_i+1)
    # intervals. The clocks are both CLOCK_MONOTONIC on this host.
    positions = [bisect_left(presents, t) for t in stamps]
    intervals = [
        positions[i + 1] - positions[i]
        for i in range(len(scanout) - 1)
        if scanout[i + 1][1] == scanout[i][1] + 1
    ]
    multiplicity = Counter(intervals)
    unique = Counter(r["msc"] for r in xpresent)
    # A skipped observation may conceal even a change away from and back
    # to an identical ID. Bound ID changes over unobserved sequences only.
    switches = [int(a["fb"] != b["fb"]) for a, b in itertools.pairwise(display)]
    seq = [b[1] - a[1] for a, b in itertools.pairwise(scanout)]
    elapsed = (stamps[-1] - stamps[0]) / 1e9
    possible = sum(d if d > 1 else w for d, w in zip(seq, switches, strict=True))
    return {
        "refresh_ms": refresh / 1e6,
        "no_present_last_refresh_pct": quiet(1),
        "no_present_last_two_pct": quiet(2),
        "complete_intervals": len(intervals),
        "missed_sequences": sum(seq) - len(seq),
        "switches_observed_s": sum(switches) / elapsed,
        "switches_upper_s": possible / elapsed,
        "switches_max_extra_s": (possible - sum(switches)) / elapsed,
        "vblank_0": multiplicity[0],
        "vblank_1": multiplicity[1],
        "vblank_2": multiplicity[2],
        "vblank_3": multiplicity[3],
        "vblank_4plus": sum(n for k, n in multiplicity.items() if k >= 4),
        "vblank_empty_pct": 100 * multiplicity[0] / len(intervals),
        "vblank_multiple_pct": 100 * (1 - (multiplicity[0] + multiplicity[1]) / len(intervals)),
        "completion_count": len(xpresent),
        "completion_unique_msc": len(unique),
        "completion_extra_pct": 100 * (1 - len(unique) / len(xpresent)),
        "completion_cluster_pct": 100 * sum(n > 1 for n in unique.values()) / len(unique),
        "completion_single_msc": sum(n == 1 for n in unique.values()),
        "completion_double_msc": sum(n == 2 for n in unique.values()),
        "completion_3plus_msc": sum(n >= 3 for n in unique.values()),
    }


def cadence(data):
    for row in read_rows(data / "samples.csv"):
        info = {k: row[k] for k in ("run", "series", "block", "arm", "segment")}
        folder = data / "runs" / row["run"] / row["segment"]
        yield info | inspect(folder)
