"""Replay motion matching and timing summaries using the exported numerical data."""

import csv
import itertools
from collections import Counter, defaultdict
from statistics import mean, median

from .metrics import percentile


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def phases(directory):
    """Recompute pass timing only from complete triplets in the timed windows."""
    for path in sorted(directory.glob("*/passes.csv")):
        tag = path.parent.name
        groups = defaultdict(list)
        for record in read(path):
            ensure(record["run"] == tag, "Incorrect run in pass table")
            group = record["segment"]
            ensure(group in ("stationary", "pan", "turn"), tag)
            groups[group].append(record)
        ensure(len(groups) == 3, tag)
        for segment, rows in groups.items():
            ensure(len(rows) > 130, tag)

            def col(key, rows=rows):
                return [int(r[key]) for r in rows]

            for r in rows:
                x, y, z = map(int, (r["flow_ns"], r["first_ns"], r["second_ns"]))
                ensure(0 < min(x, y, z) <= max(x, y, z) < 100_000_000, tag)
                ensure(int(r["pair_ns"]) == y + z and int(r["sum_ns"]) == x + y + z, tag)
                ensure(int(r["flow_to_first_gap_ns"]) >= 0, tag)
            result = {"run": tag, "segment": segment, "triplets": len(rows)}
            for key in ("flow", "first", "second", "pair", "sum", "flow_to_first_gap"):
                vals = col(key + "_ns")
                result[key + "_ms"] = median(vals) / 1e6
                result[key + "_p95_ms"] = percentile(vals, 95) / 1e6
            if "queue_flow" in rows[0]:
                for key in ("flow", "first", "second"):
                    result["queue_" + key] = " ".join(sorted({r["queue_" + key] for r in rows}))
                result["separate_submit_pct"] = mean(col("separate_submit")) * 100
                result["second_minus_first_submit_us"] = median(
                    float(r["second_minus_first_submit_us"]) for r in rows
                )
                result["record_to_submit_us"] = median(float(r["record_to_submit_us"]) for r in rows)
                if rows[0].get("first_to_second_gap_ns"):
                    gap = col("first_to_second_gap_ns")
                    elapsed = col("total_span_ns")
                    result["elapsed_ms"] = median(elapsed) / 1e6
                    result["first_to_second_gap_ms"] = median(gap) / 1e6
                    result["overlapping_interpolation_pct"] = 100 * sum(x < 0 for x in gap) / len(rows)
                    ensure(
                        all(
                            (a + b + c) == d
                            for a, b, c, d in zip(
                                col("sum_ns"), col("flow_to_first_gap_ns"), gap, elapsed, strict=True
                            )
                        ),
                        tag,
                    )
            yield result


def motion(directory):
    """Best matching offset on six rows with 1176 samples each, per transition."""
    identities = read(directory / "readback.csv")
    ensure(len(identities) == 4 and {r["arm"] for r in identities} == set("ABCD"), "Missing readback")
    ensure(len({r["pattern_hash"] for r in identities}) == 1, "Dispatch sequences differ")
    for entry in identities:
        tag = entry["run"]
        ensure(
            entry["patterns"] == "1"
            and entry["dominant_dispatches"] == "54"
            and entry["command_buffers"] == "3",
            tag,
        )
        ensure(int(entry["flow_anchors"]) - 1 == int(entry["dominant_instances"]), tag)
        ensure(int(entry["dispatch_optical"]) > 0 and int(entry["dispatch_hud"]) > 0, tag)
        ensure(int(entry["dispatch_warp"]) == 0 and int(entry["dispatch_warp_ids"]) > 0, tag)

        samples = read(directory / tag / "motions.csv")
        n = len(samples)
        ensure(n == int(entry["captured_bands"]), tag)
        unique = len({r["tile_sha256"] for r in samples})
        ensure(unique == int(entry["unique_sha256"]), tag)
        dx, aligned, static = [], [], []
        for i, r in enumerate(samples):
            ensure(int(r["index"]) == i and int(r["end_ns"]) >= int(r["start_ns"]), tag)
            if not i:
                continue
            costs = [int(r["sad_" + str(k)]) for k in range(-24, 25)]
            best = costs.index(min(costs)) - 24
            ensure(best == int(r["best_shift_px"]), tag)
            dx.append(best)
            aligned.append(min(costs) / 7056)
            static.append(costs[24] / 7056)
        tlas = int(samples[-1]["tlas"]) - int(samples[0]["tlas"])
        rays = int(samples[-1]["rays"]) - int(samples[0]["rays"])
        nr = int(entry["nr_evaluations"])
        ensure(tlas == int(entry["tlas_builds"]) and rays == int(entry["trace_rays_calls"]), tag)
        ensure(abs(tlas / 2 - rays) <= 2 and abs(rays - nr) <= 3, tag)
        winners = Counter(dx)
        most = winners.most_common(1)[0][0]
        yield {
            "run": tag,
            "tiles": n,
            "unique": unique,
            "shifts": len(dx),
            "tlas": tlas,
            "rays": rays,
            "neural": nr,
            "transitions_per_render": len(dx) / (tlas / 2),
            "most_common_px": most,
            "moving": sum(x != 0 for x in dx),
            "zero_shift": winners[0],
            "same_direction": sum(x * most > 0 for x in dx),
            "aligned_mae": median(aligned),
            "static_mae": median(static),
            "histogram": " ".join(f"{k}={winners[k]}" for k in sorted(winners)),
        }


def windows(rows):
    """Combine intervals so a time is never counted twice, even for concurrent work."""
    spans = []
    for start, end in sorted((int(r["gpu_start_ns"]), int(r["gpu_end_ns"])) for r in rows):
        ensure(start < end, "Non-positive GPU duration")
        if not spans or start > spans[-1][1]:
            spans.append([start, end])
        else:
            spans[-1][1] = max(end, spans[-1][1])
    return spans


def overlap(left, right):
    i = j = area = 0
    while i < len(left) and j < len(right):
        a, b = left[i]
        c, d = right[j]
        area += max(0, min(b, d) - max(a, c))
        if b < d:
            i += 1
        else:
            j += 1
    return area


def queues(directory):
    for path in sorted(directory.glob("*/queues.csv")):
        tag = path.parent.name
        queue_events = read(path)
        presenting = read(path.with_name("presentation.csv"))
        nr_path = path.with_name("nr.csv")
        nr = read(nr_path) if nr_path.exists() else []
        for seg in ("stationary", "pan", "turn"):
            taken = [r for r in queue_events if r["segment"] == seg]
            presents = [r for r in presenting if r["segment"] == seg]
            neurals = [r for r in nr if r["segment"] == seg]
            ensure(taken and presents, tag)
            related = {r["calibrated"] for r in taken}
            ensure(len(related) == 1, tag)
            same_clock = related == {"1"}
            out = {"run": tag, "segment": seg, "calibrated": int(same_clock)}

            def names(rows, key):
                return " ".join(sorted({r[key] for r in rows}))

            out.update(present_queue=names(presents, "queue"), present_threads=names(presents, "worker"))
            work = {}
            for key in ("flow", "first", "second", "tlas", "ray"):
                rows = [r for r in taken if r["kind"] == key]
                ensure(len(rows) > 130, (tag, seg, key))
                work[key] = rows
                out[key + "_n"] = len(rows)
                out[key + "_queue"] = names(rows, "queue")
                out[key + "_record_threads"] = names(rows, "record_worker")
                out[key + "_submit_threads"] = names(rows, "submit_worker")
                out[key + "_record_to_submit_ms"] = (
                    median(int(r["submit_ns"]) - int(r["record_ns"]) for r in rows) / 1e6
                )
                out[key + "_median_ms"] = (
                    median(int(r["gpu_end_ns"]) - int(r["gpu_start_ns"]) for r in rows) / 1e6
                )
                if same_clock:
                    lead = [(int(r["host_start_est_ns"]) - int(r["submit_ns"])) / 1e6 for r in rows]
                    out[key + "_submit_to_gpu_ms"] = median(lead)
                    out[key + "_submit_to_gpu_min_ms"] = min(lead)
            if same_clock:
                fg = windows(work["flow"] + work["first"] + work["second"])
                total = sum(b - a for a, b in fg)
                out["mfg_intervals_ms"] = total / 1e6
                out["nr_n"] = len(neurals)
                for name, g in (
                    ("ray", work["ray"]),
                    ("tlas", work["tlas"]),
                    ("rt", work["ray"] + work["tlas"]),
                    ("nr", neurals),
                ):
                    if not g:
                        continue
                    area = overlap(fg, windows(g))
                    out["mfg_over_" + name + "_pct"] = 100 * area / total
                    out[name + "_over_mfg_pct"] = 100 * area / sum(b - a for a, b in windows(g))
            yield out


def responses(directory):
    """Optional motion-gated latency check, separate from the standard gameplay comparisons."""
    for path in sorted(directory.glob("*/edge-response.csv")):
        tag = path.parent.name
        group = defaultdict(list)
        for r in read(path):
            ensure(r["run"] == tag, tag)
            group[int(r["index"])].append(r)
        ensure(len(group) == 30, tag)
        for trial, records in sorted(group.items()):
            dx = int(records[0]["dx"])
            ensure(dx == [0, 32, -32, -32, 32, 0, 32, -32, 32, -32][trial % 10], tag)
            after = [r for r in records if int(r["sample_ns"]) >= 0]

            def moved(r, dx=dx):
                shift = int(r["shift"])
                error = float(r["static_mae"])
                return (
                    abs(shift) >= 8
                    and (dx * shift < 0 or dx == 0)
                    and error >= 4
                    and float(r["aligned_mae"]) <= 0.55 * error
                )

            ensure(after and int(after[-1]["sample_ns"]) >= 210000000, tag)
            onset = next(
                (
                    j
                    for j, (a, b) in enumerate(itertools.pairwise(after))
                    if moved(a) and moved(b) and int(a["shift"]) * int(b["shift"]) > 0
                ),
                None,
            )
            result = {
                "run": tag,
                "index": trial,
                "dx": dx,
                "observations": len(after),
                "detected": int(onset is not None),
                "last_shift_px": int(after[-1]["shift"]),
                "first_ms": "",
                "previous_ms": "",
                "sample_width_ms": "",
            }
            if onset is not None:
                current = int(after[onset]["sample_ns"]) / 1e6
                previous = int(after[onset - 1]["sample_ns"]) / 1e6 if onset > 0 else 0
                result.update(first_ms=current, previous_ms=previous, sample_width_ms=current - previous)
            yield result


def volume(directory):
    """Summarize individual queue calls separately from the batches they contain."""
    for path in sorted(directory.glob("*/volume.csv")):
        source = read(path)
        tag = path.parent.name
        q = read(path.with_name("queues.csv"))
        seen = set()
        for row in source:
            key = (row["segment"], row["bucket"], row["queue"], row["worker"])
            ensure(key not in seen, (tag, key))
            seen.add(key)
            ensure(0 <= int(row["no_buffer_calls"]) <= int(row["calls"]) <= int(row["batches"]), key)
            ensure(int(row["no_buffer_calls"]) <= int(row["sync_batches"]) <= int(row["batches"]), key)
            ensure(int(row["command_buffers"]) >= int(row["batches"]) - int(row["sync_batches"]), key)
        for segment in ("stationary", "pan", "turn"):
            rays = sum(t["kind"] == "ray" and t["segment"] == segment for t in q)
            ensure(rays > 130, tag)
            filtered = [r for r in source if r["segment"] == segment]
            for queue in sorted({r["queue"] for r in filtered}):
                batch = [r for r in filtered if r["queue"] == queue]
                result = {"run": tag, "segment": segment, "queue": queue, "ray_markers": rays}
                for name in (
                    "calls",
                    "batches",
                    "multi_batch_calls",
                    "command_buffers",
                    "wait_entries",
                    "signal_entries",
                    "sync_batches",
                    "no_buffer_calls",
                    "submit_total_ns",
                ):
                    total = sum(int(v[name]) for v in batch)
                    result[name] = total
                    result[name + "_per_render"] = total / rays
                result["buffers_per_call"] = result["command_buffers"] / result["calls"]
                yield result
