"""Small-sample checks. Summarize launch pairs, never individual frames as independent replicates."""

import csv
from collections import defaultdict
from statistics import mean


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def paired_summary(data):
    records = read(data / "paired.csv")
    launches = {r["run"]: int(r["launch"]) for r in read(data / "launches.csv")}
    group = defaultdict(list)
    for row in records:
        if row["contrast"] == "interaction":
            continue
        key = row["series"], row["contrast"], row["segment"], row["metric"]
        group[key].append(row)
        if row["series"] in ("main", "cross") and row["contrast"] == "AB":
            group["unflagged", *key[1:]].append(row)
    for (series, contrast, segment, metric), rows in group.items():
        if len(rows) < 2:
            continue
        diffs = [float(r["delta"]) for r in rows]
        sign = [launches[r["left"]] < launches[r["right"]] for r in rows]
        forward = [x for x, yes in zip(diffs, sign) if yes]
        reverse = [x for x, yes in zip(diffs, sign) if not yes]
        leave = [mean(diffs[:i] + diffs[i + 1 :]) for i in range(len(diffs))]
        yield {
            "series": series,
            "contrast": contrast,
            "segment": segment,
            "metric": metric,
            "blocks": len(rows),
            "leave_one_out_low": min(leave),
            "leave_one_out_high": max(leave),
            "left_first_n": len(forward),
            "left_first_mean": mean(forward) if forward else "",
            "right_first_n": len(reverse),
            "right_first_mean": mean(reverse) if reverse else "",
        }


def reinstated(data):
    """Repeat in the same blocks, including all available attempts with a measured segment."""
    scored = read(data / "samples.csv")
    extras = read(data / "excluded-values.csv")
    metric_keys = [
        k
        for k in extras[0]
        if k
        not in (
            "run",
            "series",
            "block",
            "position",
            "arm",
            "build",
            "skip_application_workarounds",
            "segment",
        )
    ]
    cells = defaultdict(list)
    for r in scored + extras:
        if r["series"] not in ("main", "cross", "opt"):
            continue
        cells[r["series"], r["block"], r["segment"], r["arm"]].append(r)
    for study in ("main", "cross", "opt", "unflagged"):
        groups = ("main", "cross") if study == "unflagged" else (study,)
        for contrast in ("AB", "AC", "BD", "CD", "AD") if study == "cross" else ("AB",):
            for stage in ("stable", "pan"):
                for metric in metric_keys:
                    pairs = []
                    selected = 0
                    for series in groups:
                        for block in ("1", "2", "3", "4"):
                            pair = [
                                [float(r[metric]) for r in cells[series, block, stage, arm] if r.get(metric)]
                                for arm in contrast
                            ]
                            if all(pair):
                                selected += sum(len(vals) for vals in pair)
                                pairs.append(tuple(mean(side) for side in pair))
                    if pairs:
                        a, b = map(mean, zip(*pairs))
                        yield {
                            "series": study,
                            "contrast": contrast,
                            "segment": stage,
                            "metric": metric,
                            "blocks": len(pairs),
                            "launches": selected,
                            "left": a,
                            "right": b,
                            "delta": b - a,
                        }
