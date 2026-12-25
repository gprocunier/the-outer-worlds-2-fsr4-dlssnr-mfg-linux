"""Recompute interval metrics for the pacing study from relative times. Python 3.11+."""

import itertools
import statistics as st


def delta(series):
    return [(b - a) / 1e6 for a, b in itertools.pairwise(series)]


def fraction(series, condition):
    return sum(map(condition, series)) * 100 / len(series)


def percentile(x, p):
    seq = sorted(x)
    r = (len(seq) - 1) * p / 100
    i = int(r)
    return seq[i] + (r - i) * (seq[min(i + 1, len(seq) - 1)] - seq[i])


def gaps(out, prefix, times):
    dt = delta(times)
    assert dt and min(dt) > 0
    out[prefix + "_rate"] = 1000 / st.mean(dt)
    out[prefix + "_mean_ms"] = st.mean(dt)
    out[prefix + "_sd_ms"] = st.pstdev(dt)
    out[prefix + "_cv_pct"] = 100 * st.pstdev(dt) / st.mean(dt)
    out[prefix + "_mad_ms"] = mad(dt)
    for q in (5, 25, 50, 75, 90, 95, 99, 99.9):
        out[prefix + "_p" + str(q).replace(".", "_") + "_ms"] = percentile(dt, q)
    out[prefix + "_worst_ms"] = max(dt)
    out[prefix + "_over_2x_mean_pct"] = over(dt, 2 * st.mean(dt))
    return dt


def over(times, threshold):
    return fraction(times, lambda x: x > threshold)


def mad(times):
    median = st.median(times)
    return st.median(abs(x - median) for x in times)


def summarize(duration_ns, presents, neurals, vblanks, xpresent):
    """All event times are nanoseconds from the start of the named window."""
    seconds = duration_ns / 1e9
    s = {"seconds": seconds}
    assert all(0 <= x[0] < duration_ns for series in (presents, neurals, vblanks, xpresent) for x in series)
    assert len(vblanks) > 1 and len(presents) > 2 and len(neurals) > 1
    first, last = presents[0], presents[-1]
    count = last[2] - first[2]
    rays = last[3] - first[3]
    assert count > 0 and rays > 0 and all(p[1] >= 0 for p in presents)
    renders = count / 2
    s.update(
        render_fps=renders * 1e9 / (last[0] - first[0]),
        tlas_builds=count,
        rays=rays,
        ray_per_render=rays / renders,
        present_intervals=len(presents) - 1,
        present_ratio=(len(presents) - 1) / renders,
    )
    pd = gaps(s, "present", [x[0] for x in presents])
    s["present_call_p50_ms"] = st.median(x[1] for x in presents) / 1e6
    s["present_call_p99_ms"] = percentile([x[1] for x in presents], 99) / 1e6
    s["present_under1_pct"] = fraction(pd, lambda x: x < 1)
    s["present_under2_pct"] = fraction(pd, lambda x: x < 2)
    s["present_gt20_pct"] = over(pd, 20)
    s["present_gt33_pct"] = over(pd, 100 / 3)
    s["present_gt25_count"] = sum(t > 25 for t in pd)
    s["present_gt50_count"] = sum(t > 50 for t in pd)
    s["present_abs_err_ms"] = sum(abs(x - s["present_mean_ms"]) for x in pd) / len(pd)
    s["present_triplet_sd_ms"] = st.pstdev((b[0] - a[0]) / 1e6 for a, b in zip(presents, presents[3:]))
    s["nr_count"] = len(neurals)
    s["nr_gpu_ms"] = st.median(t for _, t, _ in neurals) / 1e6
    s["nr_network_ms"] = st.median(t for _, _, t in neurals) / 1e6
    s["nr_gpu_p95_ms"] = percentile([t for _, t, _ in neurals], 95) / 1e6
    s["nr_gpu_p99_ms"] = percentile([t for _, t, _ in neurals], 99) / 1e6
    nd = gaps(s, "nr", [x[0] for x in neurals])
    s["nr_over_16_67_pct"] = over(nd, 1000 / 60)
    s["nr_gt25_count"] = sum(t > 25 for t in nd)
    s["nr_gt33_count"] = sum(t > 100 / 3 for t in nd)
    s["nr_gt50_count"] = sum(t > 50 for t in nd)
    assert all(y[1] > x[1] for x, y in itertools.pairwise(vblanks))
    span = (vblanks[-1][0] - vblanks[0][0]) / 1e9
    v = vblanks[-1][1] - vblanks[0][1]
    hz = v / span
    period = 1000 / hz
    assert 143.8 < hz < 144.1
    s.update(refresh_hz=hz, vblanks=len(vblanks), missing_vblanks=v + 1 - len(vblanks))
    s["present_sub_refresh_pct"] = fraction(pd, lambda x: x < period)
    s["present_over_2refresh_pct"] = over(pd, 2 * period)
    s["present_over_3refresh_pct"] = over(pd, 3 * period)
    s["nr_over_3refresh_pct"] = over(nd, 3 * period)
    ids = {z[2] for z in vblanks}
    flips = [b for a, b in itertools.pairwise(vblanks) if a[2] != b[2]]
    s.update(fb_changes=len(flips), fb_ids=len(ids), fb_changes_s=len(flips) / span)
    if len(flips) > 1:
        fd = gaps(s, "fb", [x[0] for x in flips])
        hops = [b[1] - a[1] for a, b in itertools.pairwise(flips)]
        for k in (1, 2, 3, 4):
            s[f"fb_{k}_refresh_pct"] = fraction(hops, lambda x, target=k: x == target)
        s["fb_ge4_refresh_pct"] = fraction(hops, lambda x: x >= 4)
        s["fb_ge5_refresh_pct"] = fraction(hops, lambda x: x >= 5)
        s["fb_ge4_count"] = sum(h >= 4 for h in hops)
        s["fb_ge5_count"] = sum(h >= 5 for h in hops)
        s["fb_ge8_count"] = sum(h >= 8 for h in hops)
        s["fb_over_33_pct"] = over(fd, 100 / 3)
    good = [x for x in xpresent if x[1] != 2]
    s.update(
        xp_count=len(xpresent),
        xp_skip=len(xpresent) - len(good),
        xp_distinct_msc=len({x[2] for x in good}),
        xp_distinct_msc_s=len({x[2] for x in good}) / seconds,
        xp_distinct_ust_s=len({x[0] for x in good}) / seconds,
    )
    s["xp_skip_pct"] = fraction(xpresent, lambda x: x[1] == 2)
    stamps = sorted({x[0] for x in good})
    if len(stamps) > 2:
        gaps(s, "xp", stamps)
    return s
