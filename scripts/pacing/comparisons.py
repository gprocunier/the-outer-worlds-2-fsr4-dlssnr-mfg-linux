"""Pair independent launches within blocks. No frame in a long run gets extra voting weight."""

from collections import defaultdict
from statistics import mean, median

KEYS = [
    "render_fps",
    "present_rate",
    "present_ratio",
    "nr_rate",
    "nr_gpu_ms",
    "nr_network_ms",
    "nr_gpu_p95_ms",
    "nr_gpu_p99_ms",
    "nr_mean_ms",
    "nr_sd_ms",
    "nr_p95_ms",
    "nr_p99_ms",
    "nr_worst_ms",
    "nr_over_16_67_pct",
    "nr_gt25_count",
    "nr_gt33_count",
    "present_mean_ms",
    "present_p50_ms",
    "present_p95_ms",
    "present_p99_ms",
    "present_worst_ms",
    "present_sd_ms",
    "present_cv_pct",
    "present_abs_err_ms",
    "present_under1_pct",
    "present_under2_pct",
    "present_sub_refresh_pct",
    "present_over_2refresh_pct",
    "present_over_3refresh_pct",
    "present_triplet_sd_ms",
    "present_gt25_count",
    "present_call_p99_ms",
    "xp_distinct_msc_s",
    "xp_distinct_ust_s",
    "xp_p95_ms",
    "xp_p99_ms",
    "xp_skip_pct",
    "fb_changes_s",
    "fb_mean_ms",
    "fb_p50_ms",
    "fb_p95_ms",
    "fb_p99_ms",
    "fb_worst_ms",
    "fb_sd_ms",
    "fb_cv_pct",
    "fb_ge4_refresh_pct",
    "fb_ge5_refresh_pct",
    "fb_ge4_count",
    "fb_ge5_count",
    "fb_ge8_count",
    "fb_1_refresh_pct",
    "fb_2_refresh_pct",
    "fb_3_refresh_pct",
    "peak_device_GiB",
    "mean_device_GiB",
    "resident_median_GiB",
    "power_W",
    "sclk_MHz",
    "edge_C",
    "junction_C",
    "busy_pct",
    "compute_busy_pct",
    "gfx_busy_pct",
    "compute_ms_per_render",
    "gfx_ms_per_render",
]
GROUPS = {
    "main": ("AB",),
    "cross": ("AB", "AC", "BD", "CD", "AD"),
    "opt": ("AB",),
    "mechanism": ("CX", "DY", "XY", "CD"),
}


def pairs(rows):
    bins = defaultdict(dict)
    for r in rows:
        if r["series"] not in GROUPS or r["segment"] not in ("stable", "pan"):
            continue
        b = bins[(r["series"], int(r["block"]), r["segment"])]
        if r["arm"] in b:
            raise ValueError("Duplicate measurement of an arm in a block")
        b[r["arm"]] = r
    for (series, block, segment), b in sorted(bins.items()):
        for names in GROUPS[series]:
            if not set(names) <= b.keys():
                continue
            first, second = map(b.get, names)
            for key in KEYS:
                a = first.get(key)
                c = second.get(key)
                if a in ("", None) or c in ("", None):
                    continue
                a, c = float(a), float(c)
                yield {
                    "series": series,
                    "block": block,
                    "segment": segment,
                    "contrast": names,
                    "metric": key,
                    "left": first["run"],
                    "right": second["run"],
                    "from_value": a,
                    "to_value": c,
                    "delta": c - a,
                }
        if set(b) == set("ABCD") and series == "cross":
            for key in KEYS:
                if any(b[arm].get(key) in (None, "") for arm in "ABCD"):
                    continue
                a, c, d, e = [float(b[arm][key]) for arm in "ABCD"]
                yield {
                    "series": series,
                    "block": block,
                    "segment": segment,
                    "contrast": "interaction",
                    "metric": key,
                    "left": "B-A",
                    "right": "D-C",
                    "from_value": c - a,
                    "to_value": e - d,
                    "delta": (e - d) - (c - a),
                }


def compare(rows):
    bins = defaultdict(list)
    for r in pairs(rows):
        key = r["series"], r["segment"], r["contrast"], r["metric"]
        bins[key].append(r)
        if key[0] in ("main", "cross") and key[2] == "AB":
            bins[("unflagged", *key[1:])].append(r)
    for (series, seg, pair, key), records in bins.items():
        a = mean(r["from_value"] for r in records)
        b = mean(r["to_value"] for r in records)
        delta = [r["delta"] for r in records]
        change = 100 * (b / a - 1) if a and pair != "interaction" else ""
        yield {
            "series": series,
            "segment": seg,
            "contrast": pair,
            "metric": key,
            "blocks": len(records),
            "from_mean": a,
            "to_mean": b,
            "delta": mean(delta),
            "relative_pct": change,
            "min_delta": min(delta),
            "median_delta": median(delta),
            "max_delta": max(delta),
            "n_positive": sum(v > 0 for v in delta),
            "n_negative": sum(v < 0 for v in delta),
        }


def response_groups(records):
    bins = defaultdict(list)
    for r in records:
        bins[r["series"], r["arm"]].append(r)
        if r["series"] in ("main", "cross") and r["arm"] in "AB":
            bins["unflagged", r["arm"]].append(r)
    for (group, arm), observations in bins.items():
        selected = [float(r["first_new_ms"]) for r in observations if int(r["accepted"])]
        sensitivity = [x for x in selected if x >= 15]
        ok = defaultdict(list)
        for r in observations:
            if int(r["accepted"]):
                ok[r["run"]].append(float(r["first_new_ms"]))
        medians = [median(x) for x in ok.values() if len(x) >= 16]
        yield {
            "series": group,
            "arm": arm,
            "attempts": len(observations),
            "accepted": len(selected),
            "median_ms": median(selected) if selected else "",
            "over15_n": len(sensitivity),
            "median_over15_ms": median(sensitivity) if sensitivity else "",
            "qualified_runs": len(medians),
            "mean_qualified_medians_ms": mean(medians) if medians else "",
        }
