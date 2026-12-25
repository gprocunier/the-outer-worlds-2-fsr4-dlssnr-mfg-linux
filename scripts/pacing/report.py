"""Render the public frame-pacing report, one-page chart and matching event timelines."""

import json
import re
import statistics as st
from collections import Counter, defaultdict
from html import escape

from .verify import DATA as data
from .verify import DOCS
from .verify import table as read

src = DOCS.parent / "src"
esc = escape
base = "https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/"

rows = read(data / "samples.csv")
checks = {r["run"]: r for r in read(data / "checks.csv")}
excluded = read(data / "exclusions.csv")
logs = read(data / "launches.csv")
stats = read(data / "means.csv")
effects = read(data / "effects.csv")
paired = read(data / "paired.csv")
latency = read(data / "latency.csv")


def stream(r):
    d = data / "runs" / r["run"] / r["segment"]

    def tick(name):
        with (d / (name + ".csv")).open() as fp:
            next(fp)
            return [(int(line.split(",", 1)[0]) + 500) // 1000 for line in fp]

    d0 = read(d / "display.csv")
    ticks = []
    prev = None
    for a in d0:
        current = int(a["fb"])
        t = (int(a["t_ns"]) + 500) // 1000
        ticks.append(t if current == prev or prev is None else -1 - t)
        prev = current
    summary = {}
    for k, id in [("present", "p"), ("nr", "n"), ("fb", "f")]:
        summary[id] = [
            round(float(r[k + "_" + field]), 7)
            for field in ("mean_ms", "p50_ms", "p95_ms", "p99_ms", "cv_pct")
        ]
    return {
        "g": r["series"],
        "a": r["arm"],
        "s": r["segment"],
        "b": int(r["block"]),
        "key": r["run"],
        "stats": summary,
        "us": int(r["duration_ns"]) // 1000,
        "p": tick("presents"),
        "n": tick("neural"),
        "d": ticks,
    }


def link(path, title):
    if path.startswith("data/"):
        path = "../data/pacing/" + path[5:]
    return '<a href="' + esc(path, quote=True) + '">' + esc(title) + "</a>"


def tab(head, body, details=None, label=None):
    if label is None:
        label = head[0] or "Data table"
    h = '<div class="scroll" tabindex="0" role="region" aria-label="' + esc(label) + '"><table><thead><tr>'
    h += "".join('<th scope="col">' + s + "</th>" for s in head) + "</tr></thead><tbody>"
    for row in body:
        attr = ""
        if isinstance(row, dict):
            attr = row.get("attr", "")
            row = row["values"]
        assert len(row) == len(head), (row, head)
        h += (
            "<tr"
            + attr
            + '><th scope="row">'
            + str(row[0])
            + "</th>"
            + "".join("<td>" + str(v) + "</td>" for v in row[1:])
            + "</tr>"
        )
    h += "</tbody></table></div>"
    return h if not details else "<details><summary>" + details + "</summary>" + h + "</details>"


def keep(sequence, **fields):
    return [r for r in sequence if all(r[k] == v for k, v in fields.items())]


def get(sequence, **fields):
    hits = keep(sequence, **fields)
    if len(hits) != 1:
        raise ValueError((len(hits), fields))
    return hits[0]


def avg(arm, segment, key, group="main"):
    return float(get(stats, series=group, arm=arm, segment=segment)[key])


def ab(key, segment="pan", group="main", pair="AB"):
    return get(effects, series=group, contrast=pair, segment=segment, metric=key)


def fmt(x, k=2, signed=False):
    x = float(x)
    if signed and round(x, k) == 0:
        return f"{0:.{k}f}"
    return (f"{x:+.{k}f}" if signed else f"{x:.{k}f}").replace("-", "−")


def difference(v, k=2):
    return fmt(v, k, True)


def metric(label, value, hint):
    return (
        '<div class="metric"><span>' + label + "</span><b>" + value + "</b><small>" + hint + "</small></div>"
    )


def summary(group, arm):
    return int(get(stats, series=group, arm=arm, segment="pan")["n"])


def val(arm, key, k=2, seg="pan", group="main"):
    return fmt(avg(arm, seg, key, group), k)


def means_table(keys, group="main"):
    lines = []
    for label, key, digits in keys:
        row = [label]
        for seg in ("stable", "pan"):
            r = ab(key, seg, group)
            row += [fmt(r["from_mean"], digits), fmt(r["to_mean"], digits), difference(r["delta"], digits)]
        lines.append(row)
    return tab(
        ["Metric", "Still .40", "Still .41", "Δ", "Pan .40", "Pan .41", "Δ"],
        lines,
        label="Mean by release and motion",
    )


mainkeys = [
    ("Rendered FPS", "render_fps", 2),
    ("Vulkan presents/s", "present_rate", 2),
    ("Presents per render", "present_ratio", 3),
    ("NR GPU time · ms", "nr_gpu_ms", 3),
    ("NR interval p99 · ms", "nr_p99_ms", 3),
    ("Present gap p99 · ms", "present_p99_ms", 3),
    ("Present gap variation · %", "present_cv_pct", 2),
    ("Gaps under 1 ms · %", "present_under1_pct", 2),
    ("Framebuffer changes/s", "fb_changes_s", 2),
    ("FB gap p95 · ms", "fb_p95_ms", 3),
    ("FB gaps ≥4 refreshes · %", "fb_ge4_refresh_pct", 3),
]


def cardset():
    return "".join(
        metric(label, val("B", key, places) + unit, ".40 control · " + val("A", key, places) + unit)
        for label, key, places, unit in [
            ("Rendered FPS", "render_fps", 2, ""),
            ("Present gap p99", "present_p99_ms", 2, " ms"),
            ("Gaps under 1 ms", "present_under1_pct", 2, "%"),
            ("FB changes/s", "fb_changes_s", 2, ""),
        ]
    )


def rawpairs():
    body = []
    for group in ["main", "cross", "opt"]:
        for r in keep(paired, series=group, segment="pan", contrast="AB", metric="render_fps"):

            def delta(seg, key, group=group, r=r):
                d = get(paired, series=group, segment=seg, block=r["block"], contrast="AB", metric=key)
                return difference(d["delta"], 3)

            body.append(
                [
                    {"main": "Direct", "cross": "4-way", "opt": "Overlay"}[group] + " " + r["block"],
                    r["left"],
                    r["right"],
                    delta("stable", "render_fps"),
                    delta("pan", "render_fps"),
                    delta("pan", "present_p99_ms"),
                    delta("pan", "fb_changes_s"),
                ]
            )
    return (
        "<p>Each difference is .41 minus .40. The two builds had the same VKD3D settings in each pair. See "
        + link("data/paired.csv", "all paired differences")
        + ".</p>"
        + tab(
            ["Block", ".40 launch", ".41 launch", "Δ still FPS", "Δ pan FPS", "Δ pan p99 ms", "Δ pan FB/s"],
            body,
        )
    )


def logtable():
    body = []
    for r in logs:
        ver = r["build"].split(".")[-1]
        name = r["run"]
        path = "../data/enabler-logs/" + r["log_path"]
        cfg = (
            r["VKD3D_CONFIG"]
            .replace("skip_application_workarounds", "skip")
            .replace("debug_utils", "debug")
            .replace("no_staggered_submit", "no stagger")
        )
        role = {
            "opt": "overlay",
            "trace": "queue trace",
            "main": "direct",
            "cross": "4-way",
            "proof": "readback",
            "review": "playback",
            "focus": "lost focus",
            "recovery": "motion check",
            "unpaired": "pre-break",
            "interrupted": "paused",
        }.get(r["role"], r["role"])
        body.append(
            {
                "attr": ' data-version="' + ver + '"',
                "values": [
                    r["launch"],
                    link(path, name),
                    role,
                    "." + ver,
                    cfg,
                    "Yes" if int(r["ue_workarounds"]) else "No",
                    r["lines"],
                    f'<a href="{path}" download="{name}-dlss-enabler.log">log ↓</a>',
                ],
            }
        )
    return tab(
        ["#", "Run", "Purpose", "Build", "VKD3D", "UE fixes", "Lines", "Download"],
        body,
        label="Redacted startup logs",
    )


def choices():
    signals = [
        r
        for r in rows
        if r["series"] in ("main", "cross", "opt", "mechanism") and r["segment"] in ("stable", "pan")
    ]
    letters = defaultdict(set)
    for r in signals:
        letters[r["series"], r["arm"]].add(r["block"])
    options = []
    for experiment, label in [
        ("main-AB", "Direct · .40 vs .41"),
        ("cross-AB", "4-way · .40 vs .41, default"),
        ("cross-CD", "4-way · .40 vs .41, skip"),
        ("cross-AC", "4-way · effect of skip on .40"),
        ("cross-BD", "4-way · effect of skip on .41"),
        ("cross-AD", "4-way · .40 default vs .41 skip"),
        ("opt-AB", "Overlay · .40 vs .41"),
        ("mechanism-CX", "Queue setting · .40"),
        ("mechanism-DY", "Queue setting · .41"),
    ]:
        group, arms = experiment.split("-")
        if letters[group, arms[0]] and letters[group, arms[0]] == letters[group, arms[1]]:
            options.append(f'<option value="{experiment}">{esc(label)}</option>')
    return "".join(options)


def delivery():
    keys = [
        ("XWayland distinct MSC/s", "xp_distinct_msc_s", 2),
        ("XWayland reported skips · %", "xp_skip_pct", 2),
        ("FB gap p99 · ms", "fb_p99_ms", 2),
        ("FB maximum gap · ms", "fb_worst_ms", 2),
        ("FB after one refresh · %", "fb_1_refresh_pct", 2),
        ("FB after two refreshes · %", "fb_2_refresh_pct", 2),
        ("FB after three refreshes · %", "fb_3_refresh_pct", 2),
        ("FB after ≥4 refreshes · %", "fb_ge4_refresh_pct", 2),
        ("Present gaps <1 refresh · %", "present_sub_refresh_pct", 2),
        ("Present gaps >2 refreshes · %", "present_over_2refresh_pct", 2),
        ("Present gaps >3 refreshes · %", "present_over_3refresh_pct", 2),
    ]
    return (
        "<details><summary>Display-side checks and long gaps</summary>"
        + means_table(keys)
        + """<p>Each DP-2 vblank is one refresh opportunity, about 6.95 ms. A framebuffer change means the sampled primary plane had a different framebuffer ID from the previous observation. The same ID can serve more than one refresh. XWayland’s distinct media stream counters use the completed, non-skipped present notifications. Repeated counters count once. Neither measurement identifies the exact sequence of images reaching the panel.</p></details>"""
    )


def latency_table():
    labels = {"A": ".40 default", "B": ".41 default", "C": ".40 + skip", "D": ".41 + skip"}

    def safe(r, k):
        return fmt(r[k]) if r[k] else "—"

    entries = []
    for s in ("main", "cross", "opt"):
        for r in sorted(keep(latency, series=s), key=lambda t: t["arm"]):
            entries.append(
                [
                    {"main": "Direct", "cross": "4-way", "opt": "Overlay"}[s] + " · " + labels[r["arm"]],
                    r["accepted"] + " / " + r["attempts"],
                    safe(r, "median_ms"),
                    safe(r, "median_over15_ms"),
                    r["qualified_runs"],
                    safe(r, "mean_qualified_medians_ms"),
                ]
            )
    return tab(
        ["Experiment", "Valid trials", "Median ms", "≥15 ms only", "Qualified runs", "Mean of medians ms"],
        entries,
        label="Camera response from input to changed pixels",
    )


def exclusions():
    h = (
        "<p>Each launch had to repeat the same route. We kept the tolerance fixed at ±20 pixels horizontally, ±10 vertically and 30 gray levels on two landmarks. Rejected runs are outside the main tables. "
        + link("data/exclusions.csv", "See the exclusions")
        + " and "
        + link("data/checks.csv", "the accepted landmarks")
        + ".</p>"
    )
    if (data / "sensitivity.csv").exists():
        h += "<p>For a sensitivity check, we added the out-of-tolerance runs back and averaged every attempted gameplay launch for each build. This loses the matched order. The interrupted fourth block and paired restart are tabulated separately. These values only check whether endpoint selection drives the main finding.</p>"
        h += tab(
            ["Direct test with retries", "Attempts .40 / .41", ".40", ".41", "Δ"],
            [
                [
                    label,
                    v["n_A"] + " / " + v["n_B"],
                    fmt(v["A"], 3),
                    fmt(v["B"], 3),
                    difference(v["delta"], 3),
                ]
                for key, label, seg in [
                    ("render_fps", "Rendered FPS · still", "stable"),
                    ("render_fps", "Rendered FPS · pan", "pan"),
                    ("present_p99_ms", "Present p99 · pan", "pan"),
                    ("fb_changes_s", "FB/s · pan", "pan"),
                ]
                for v in keep(read(data / "sensitivity.csv"), series="main", metric=key, segment=seg)
            ],
        )
        h += (
            "<p>"
            + link("data/excluded-values.csv", "Rejected samples")
            + " · "
            + link("data/sensitivity.csv", "Sensitivity analysis")
            + "</p>"
        )
    return h


def hardware():
    return means_table(
        [
            ("GFX engine busy · %", "gfx_busy_pct", 2),
            ("Compute engine busy · %", "compute_busy_pct", 2),
            ("GFX engine ms per render", "gfx_ms_per_render", 3),
            ("Compute engine ms per render", "compute_ms_per_render", 3),
            ("Peak card VRAM · GiB", "peak_device_GiB", 3),
            ("Game resident VRAM · GiB", "resident_median_GiB", 3),
            ("Reported power · W", "power_W", 1),
            ("GPU clock · MHz", "sclk_MHz", 0),
            ("GPU junction · °C", "junction_C", 1),
        ]
    )


condition = {"A": ".40 default", "B": ".41 default", "C": ".40 + skip", "D": ".41 + skip"}
labels = {"main": "Direct", "cross": "Four-way", "unflagged": "Default pooled", "opt": "Overlay"}
segments = {"stable": "Still", "pan": "Pan", "stationary": "Still", "turn": "One-way turn"}


def line(x, kind=None):
    return "<p" + (' class="' + kind + '"' if kind else "") + ">" + x + "</p>"


def details(name, body):
    return "<details><summary>" + name + "</summary>" + body + "</details>"


def links(*parts):
    return '<div class="downloads">' + "".join(link(path, title) for title, path in parts) + "</div>"


def table_group(fields, group="cross", seg="pan", left="Arm"):
    seq = "ABCD" if group == "cross" else "AB"
    return tab(
        [left, "n", *[a for a, _, _ in fields]],
        [
            [condition[arm], summary(group, arm), *[val(arm, k, d, seg, group) for _, k, d in fields]]
            for arm in seq
            if keep(stats, series=group, segment=seg, arm=arm)
        ],
        label=labels[group] + " " + segments[seg].lower(),
    )


def cover(phase, **spec):
    return keep(read(data / (phase + ".csv")), **spec)


def cadence_table():
    content = []
    for group, arm in [("main", "A"), ("main", "B"), *[("cross", k) for k in "ABCD"]]:
        sel = cover("cadence", series=group, arm=arm, segment="pan")
        if not sel:
            continue

        def avgp(field, sel=sel):
            return fmt(st.mean(float(r[field]) for r in sel)) + "%"

        content.append(
            [
                labels[group] + " · " + condition[arm],
                avgp("vblank_empty_pct"),
                avgp("vblank_multiple_pct"),
                avgp("no_present_last_refresh_pct"),
                avgp("no_present_last_two_pct"),
                avgp("completion_extra_pct"),
            ]
        )
    return (
        "<h3>How often was there a gap?</h3>"
        + line(
            "The pan ran faster than 143.91 presents/s. Grouping the calls by actual refresh interval shows how often they arrived close together."
        )
        + tab(
            [
                "Pan",
                "Zero calls",
                "Two or more",
                "No call in last 6.95 ms",
                "No call in last 13.90 ms",
                "Extra X completions",
            ],
            content,
        )
        + line(
            "The first two columns count Vulkan calls between consecutive observed vblanks. The next two measure the fraction of time since the first call for which the previous call was more than one or two refresh periods ago. This second check is independent of where interval boundaries fall. Extra X completions share a media stream counter with an earlier completion. None of these counts identifies which image the panel displayed. "
            + link("data/cadence.csv", "Open the per-launch counts")
            + ".",
            "note",
        )
    )


def repeatability():
    body = []
    for group in ("main", "cross", "unflagged", "opt"):
        if not keep(effects, series=group, contrast="AB"):
            continue
        for seg in ("stable", "pan"):

            def change(key, k, seg=seg, group=group):
                return difference(ab(key, seg, group)["delta"], k)

            r = ab("render_fps", seg, group)
            body.append(
                [
                    labels[group] + " · " + segments[seg],
                    r["blocks"],
                    change("render_fps", 3),
                    change("nr_p99_ms", 3),
                    change("present_p99_ms", 3),
                    change("present_cv_pct", 2),
                    change("fb_changes_s", 2),
                ]
            )
    result = tab(
        [".41 minus .40", "Pairs", "Render FPS", "NR p99 ms", "Present p99 ms", "Variation pp", "FB/s"], body
    )
    body = []
    for name, metric, places in [
        ("Render FPS", "render_fps", 3),
        ("NR p99 · ms", "nr_p99_ms", 3),
        ("Present p99 · ms", "present_p99_ms", 3),
        ("Present CV · pp", "present_cv_pct", 3),
        ("Gaps &lt;1 ms · pp", "present_under1_pct", 2),
        ("FB changes/s", "fb_changes_s", 2),
        ("FB gaps ≥4 refreshes · pp", "fb_ge4_refresh_pct", 3),
    ]:
        if not keep(effects, series="unflagged"):
            continue
        r = ab(metric, "pan", "unflagged")
        q = get(cover("order"), series="unflagged", segment="pan", contrast="AB", metric=metric)
        x = get(cover("all-attempts"), series="unflagged", segment="pan", contrast="AB", metric=metric)

        def val(row, k, places=places):
            return difference(row[k], places) if row.get(k) else "—"

        body.append(
            [
                name,
                val(r, "delta"),
                r["n_positive"] + " / " + r["n_negative"],
                val(r, "min_delta") + " … " + val(r, "max_delta"),
                val(q, "leave_one_out_low") + " … " + val(q, "leave_one_out_high"),
                val(q, "left_first_mean"),
                val(q, "right_first_mean"),
                val(x, "delta"),
            ]
        )
    result += details(
        "Pan results by launch order and sensitivity to individual pairs",
        line(
            "The default pool combines the direct and four-way pairs with VKD3D_CONFIG unset. Each pair gets equal weight. “+ / −” counts positive and negative differences, regardless of which direction is preferable. A change in a percentage is reported in percentage points (pp). The range after dropping one pair helps identify results driven by a single observation."
        )
        + tab(
            [
                "Pan metric",
                "Mean Δ",
                "+ / −",
                "All pair Δ",
                "Leave one out",
                ".40 first",
                ".41 first",
                "With retries",
            ],
            body,
        )
        + line(
            "The last column restores camera misses to the corresponding slot and averages attempts within the slot first. Incomplete loads, the control separated by the break and probes stay outside the pairs. This descriptive check was added after the first few runs. No population inference is intended.",
            "note",
        )
        + links(
            ("Order checks", "data/order.csv"),
            ("With retries", "data/all-attempts.csv"),
            ("Pause record", "../data-guide/#pacing-exclusions"),
        ),
    )
    return result


def flag_tables():
    keys = [
        ("Render FPS", "render_fps", 2),
        ("Presents/s", "present_rate", 2),
        ("Present p99 ms", "present_p99_ms", 3),
        ("Variation %", "present_cv_pct", 2),
        ("Gaps &lt;1 ms %", "present_under1_pct", 2),
        ("FB/s", "fb_changes_s", 2),
        ("FB ≥4 refreshes %", "fb_ge4_refresh_pct", 2),
    ]
    h = (
        "<h3>Alternating pan</h3>"
        + table_group(keys)
        + details("Stationary comparison", table_group(keys, seg="stable"))
    )
    h += "<h3>What changed when the flag was set?</h3>"
    body = []
    names = {
        "AC": "Add flag on .40",
        "BD": "Add flag on .41",
        "AB": ".41 vs .40 · default",
        "CD": ".41 vs .40 · flag",
        "AD": ".41 + flag vs .40 default",
        "interaction": "Interaction",
    }
    for seg in ("pan", "stable"):
        for pair, title in names.items():
            if not keep(effects, series="cross", segment=seg, contrast=pair):
                continue

            def delta(k, d, seg=seg, pair=pair):
                return difference(ab(k, seg, "cross", pair)["delta"], d)

            body.append(
                [
                    title + " · " + segments[seg],
                    delta("render_fps", 3),
                    delta("nr_p99_ms", 3),
                    delta("present_p99_ms", 3),
                    delta("present_cv_pct", 2),
                    delta("fb_changes_s", 3),
                ]
            )
    h += tab(
        ["Matched difference", "FPS", "NR p99 ms", "Present p99 ms", "Variation pp", "FB/s"], body
    ) + line(
        "For each block the interaction is the .41 flag effect minus the .40 flag effect. Each of the four conditions appears once in each position. Comparisons use the mean of the differences within blocks.",
        "note",
    )
    h += details(
        "What the flag changes in this build",
        line(
            "The game process and vkd3d-proton startup lines agree on the option. With the flag set, the default Unreal workarounds and shader-quirk messages for the generic <code>-Shipping.exe</code> pattern disappeared. The flag skips an entire group of application workarounds. The default Unreal path sets both <code>NO_STAGGERED_SUBMIT</code> and <code>SMALL_VRAM_REBAR</code>. A difference here cannot be attributed to one flag inside that group."
        )
        + line(
            "The tested GE-Proton build reports <code>16ff748bd71a866+</code>. These links show the matching upstream base and the GE patch directory."
        )
        + links(
            ("Option check", base + "libs/vkd3d/device.c#L606-L620"),
            ("Unreal defaults", base + "libs/vkd3d/device_workarounds.c#L353-L393"),
            ("Submission logic", base + "libs/vkd3d/command.c#L25609-L25625"),
            (
                "GE patches",
                "https://github.com/GloriousEggroll/proton-ge-custom/tree/GE-Proton11-17/patches/vkd3d-proton",
            ),
            ("Launch verification", "data/launches.csv"),
        ),
    )
    return h


def methods():
    order = Counter(r["role"] for r in logs)
    scored = [r for r in logs if r["role"] in ("main", "cross", "opt")]
    data_rows = [
        r for r in rows if r["series"] in ("main", "cross", "opt") and r["segment"] in ("stable", "pan")
    ]
    names = {r["run"] for r in scored}
    nmiss = sum(int(r["missing_vblanks"]) for r in data_rows)
    movements = [checks[t] for t in names]
    provenance = read(data / "evidence.csv")
    p = logs
    body = [
        ["Test system", "Ryzen 9 9950X3D2 · 96 GB RAM · Radeon RX 9070 XT 16 GB"],
        ["Operating system", "Fedora 45 · Linux 7.3.10-300.fc45.x86_64 · Plasma Wayland · XWayland"],
        ["Driver and runtime", "RADV 26.3.2 · GE-Proton11-17 · vkd3d-proton 16ff748bd71a866+"],
        ["Displays", "DP-2 · 2560 × 1440 at 143.912 Hz · two 1080p 60 Hz secondary displays"],
        [
            "Scene",
            "The Incognito · same save, starting view and input schedule · Side Effects Guaranteed mounted",
        ],
        ["Game", "Very High · hardware RT on · RT shadows off · motion blur 0% · VSync off · no FPS limit"],
        ["Neural", "DLSSNR-AMD 0.1.1-alpha-hotfix · CC_SMALL_FP8_OPTIMIZED · Quality · one RenoDX pass"],
        ["Placement", "1705 × 960 before SR · saved Layer1 agrees · frame reuse off · F6 A/B outside timing"],
        ["Upscaling", "OptiScaler ASI route · DLSS Quality input → FSR 4.1.2 FP8 → 2560 × 1440"],
        [
            "Frame generation",
            "Native DLSS-G input · one headless Enabler · fixed two interpolations · no added INI",
        ],
        [
            "Host diagnostics",
            "FPS overlay and file logging off in direct and four-way tests · separate overlay control",
        ],
        ["Launch conditions", "Fresh processes and warm shader caches · no driver or global launch changes"],
    ]
    h = line(
        "From a clean checkout run <code>python3 scripts/replay.py</code> in the repository root with Python 3.11 or newer. Run <code>python3 scripts/enabler_logs.py</code> for the full log archive. The replay uses the standard library and never launches a game."
    ) + tab(["Test conditions", "Setting"], body)
    h += line(
        "A saved profile, prefix and game tree were isolated from the normal Steam copy. Only the headless DLL changed in the direct comparison. The same two builds were used throughout. The SHA-256 of the supplied version.dll matched the headless payload recorded for all 35 experimental launches. This identifies the tested build. We have no independent switch or telemetry field confirming its internal async mode."
    )
    hashes = []
    for v in sorted({r["build"] for r in p}):
        ids = {r["DLL_sha256"] for r in provenance if r["build"] == v}
        (ident,) = ids
        hashes.append([v, "<code>" + ident + "</code>"])
    h += tab(["Provider", "SHA-256 of tested DLL"], hashes)
    h += "<h3>Which launches counted?</h3>"
    label = {
        "pilot": "Warm-up",
        "main": "Direct",
        "cross": "Four-way",
        "opt": "Overlay",
        "review": "Gameplay review",
        "proof": "Motion readback",
        "timing": "GPU pass timing",
        "trace": "GPU queues",
        "interrupted": "Pause during startup",
        "focus": "Lost focus",
        "unpaired": "Control before pause",
        "excluded": "Camera or image check failed",
        "recovery": "Post-break motion check",
        "mechanism": "Submission check",
    }
    h += line(
        f"All {len(logs)} process launches are listed with their roles. {len(scored)} provide matched score windows. The unit of comparison is a launch pair or block. Each build contributes one observation per matched block. We do not treat thousands of frames as independent trials."
    )
    h += tab(
        ["Role", "Launches"], [[label.get(k, k), v] for k, v in order.items()], details="All launch counts"
    )
    h += line(
        "The alternating pan sent four groups of 95 horizontal inputs (+5, −5, −5, +5) at 14 ms intervals. The still sample used the first 30 seconds of a 32-second hold. Two rigid landmarks had to match before and after the sweep. A second end image one second later checks whether a stale frame explained a mismatch."
    )
    if movements:
        delay = max(float(r["max_ms"]) for r in movements)
        p99 = max(float(r["p99_ms"]) for r in movements)
        drift = max(abs(float(r["elapsed_ns"]) / 5320000000 - 1) * 100 for r in movements)
        h += line(
            f"The largest p99 input delay across scored pans was {fmt(p99, 3)} ms. The worst individual delay was {fmt(delay, 3)} ms and the largest route-duration error was {fmt(drift, 4)}%. The scored windows missed {nmiss} vblank samples."
        )
    h += details(
        "How to read each measurement",
        line(
            "<strong>Render rate.</strong> In this scene the game issues two top-level acceleration structure builds and one ray dispatch per rendered frame. The estimate divides the build count by two over the same first-to-last present span. GPU neural start times provide an independent cadence check. The rate ratio uses successful Vulkan presents per render."
        )
        + line(
            "<strong>Neural timing.</strong> GPU timestamps bracket the network and routing work. The per-run NR time is the median total duration. NR interval p99 measures spacing between consecutive evaluations. During F6 tests we require evaluation samples to disappear and then resume. No screenshot-comparison hotkey was used."
        )
        + line(
            "<strong>Presentation.</strong> Start times of successful vkQueuePresentKHR calls are measured on the host. Their mean rate, gap percentiles and variation describe submissions. XWayland feedback and the sampled primary-plane framebuffer ID provide independent downstream observations. The highest Vulkan rate exceeds the physical refresh limit. No high-speed camera or optical sensor was used."
        )
        + line(
            "<strong>Memory and engines.</strong> Peak VRAM covers the whole adapter and can include the desktop. Resident VRAM and graphics and compute engine time come from the game’s AMDGPU DRM client. The engine counters cover different engines. Adding the percentages would not give an overall utilization number. "
            + link("https://docs.kernel.org/gpu/drm-usage-stats.html", "Kernel usage counter definitions")
            + "."
        )
        + line(
            "<strong>Summary statistics.</strong> Each launch has equal weight. Percentiles use linear interpolation on ordered samples. Variation is population standard deviation divided by the mean. The negative sign means a smaller value in the second condition. Results apply to this scene and configuration on a single PC."
        ),
    )
    h += links(
        ("Protocol", "../data-guide/#pacing-protocol"),
        ("Launch order", "data/plan.csv"),
        ("Pause record", "../data-guide/#pacing-exclusions"),
        ("Settings and modules", "data/evidence.csv"),
        ("Samples", "data/samples.csv"),
        ("Means", "data/means.csv"),
        ("Checksums", "data/checksums.csv"),
        ("One-page chart", "summary.html"),
        ("Related studies", "../"),
    )
    return h


def fourth_block():
    data_rows = []
    for group, arm, name in [
        ("unpaired", "A", ".40 before pause"),
        ("recovery", "A", ".40 after pause"),
        ("recovery", "B", ".41 after pause"),
    ]:
        if not keep(rows, series=group, arm=arm):
            continue
        p = get(rows, series=group, arm=arm, segment="pan")
        s = get(rows, series=group, arm=arm, segment="stable")
        control = checks[p["run"]]
        v = get(cover("motion-checks"), run=p["run"])
        data_rows.append(
            [
                name,
                fmt(s["render_fps"]),
                fmt(p["render_fps"]),
                fmt(p["present_p99_ms"], 3),
                fmt(p["fb_changes_s"]),
                v["over_threshold"] + " / " + v["attempted"],
                control["accepted"] + " / " + control["responses"],
            ]
        )
    if not data_rows:
        return ""
    return details(
        "Why the fourth direct pair is separate",
        line(
            "The original .40 control completed just before a break. The .41 process closed before gameplay. A focus loss on each of the next two starts prevented complete samples. After the interruption was resolved, the .40 retry sent every camera command and finished on the reference pixel. It did not respond to any of the 20 subsequent motion probes. A perfect endpoint alone cannot establish movement."
        )
        + tab(
            [
                "Launch",
                "Still FPS",
                "Pan window FPS",
                "Present p99 ms",
                "FB/s",
                "Changed patch",
                "Valid response",
            ],
            data_rows,
        )
        + line(
            "The later .41 run registered changes during the pan itself. We kept both post-break observations outside the primary averages. For the remaining four-way and overlay launches, three small region reads check that the reference window actually changes during the pan. This observation was added after inspecting the restart. See "
            + link("data/motion-checks.csv", "the motion checks")
            + " and "
            + link("../data-guide/#pacing-exclusions", "the interruption record")
            + "."
        ),
    )


def presentation_lanes():
    bands = []
    colors = {"A": "#97c9ff", "B": "#69e7d0", "C": "#ffc786", "D": "#ecaaff"}
    for name, k, unit, bound, mark, helptext in [
        (
            "99th percentile present gap",
            "present_p99_ms",
            "ms",
            16,
            1000 / 143.912,
            "Shorter gaps are better. The white mark represents one 6.95 ms refresh.",
        ),
        (
            "Primary framebuffer changes",
            "fb_changes_s",
            "/s",
            150,
            143.912,
            "The white mark shows the 143.91 Hz refresh limit. This is a proxy for display activity.",
        ),
    ]:
        series = ""
        for a in "ACBD":
            val0 = avg(a, "pan", k, "cross")
            series += (
                '<div class="meter"><span class="armname">'
                + condition[a]
                + '</span><span aria-hidden="true" class="track"><span class="mark" style="left:'
                + str(round(mark / bound * 100, 3))
                + '%"></span><span class="fill" style="background:'
                + colors[a]
                + ";width:"
                + str(round(min(val0 / bound * 100, 100), 4))
                + '%"></span></span><b>'
                + fmt(val0)
                + " "
                + unit
                + "</b></div>"
            )
        bands.append(
            '<article class="chart"><h3>' + name + "</h3>" + series + line(helptext, "note") + "</article>"
        )
    return '<div class="comparison">' + "".join(bands) + "</div>"


def mechanism_table():

    if len(keep(stats, series="mechanism", segment="pan")) != 4:
        return ""
    body = []
    arms = {"C": ".40 skip", "D": ".41 skip", "X": ".40 skip + no stagger", "Y": ".41 skip + no stagger"}
    order = [r["arm"] for r in logs if r["role"] == "mechanism"]
    assert sorted(order) == sorted("CXYD")
    for a in order:
        for seg in ("pan", "stable"):
            line0 = get(rows, series="mechanism", segment=seg, arm=a)
            body.append(
                [
                    link("data/runs/" + line0["run"] + "/" + seg + "/presents.csv", arms[a]),
                    segments[seg],
                    *[
                        fmt(line0[k], d)
                        for k, d in [
                            ("render_fps", 2),
                            ("present_p99_ms", 3),
                            ("present_cv_pct", 2),
                            ("present_under1_pct", 2),
                            ("nr_p99_ms", 3),
                            ("fb_changes_s", 2),
                        ]
                    ],
                ]
            )
    return (
        tab(
            [
                "Supplement",
                "Scene",
                "Render FPS",
                "Present p99 ms",
                "Variation %",
                "Under 1 ms %",
                "NR p99 ms",
                "FB/s",
            ],
            body,
        )
        + line(
            "C and D were fresh controls with the skip flag. X and Y added <code>no_staggered_submit</code>. The intended order was C, X, Y, D. We detected a stationary camera on Y during replay, after D had launched. The accepted order was "
            + ", ".join(order)
            + ". The “position” field records the intended slot. See the launch ledger for the actual order. This follow-up began after the first four-way results. One pair per build tests a possible explanation and stays outside the original averages. “Both” in the queue-setting charts refers to these two VKD3D options.",
            "note",
        )
        + links(
            ("Supplemental design", "../data-guide/#submission-check"),
            ("Accepted order and retries", "../data-guide/#pacing-exclusions"),
            ("Supplemental settings", "data/mechanism.csv"),
            ("CPU wait branch", base + "libs/vkd3d/command.c#L24665-L24694"),
            ("Scheduling branch", base + "libs/vkd3d/command.c#L25604-L25638"),
        )
    )


def sensitivity_four():
    tests = []
    for seg in ("pan", "stable"):
        for group, title in [
            ("main", "Three uninterrupted"),
            ("unpaired", "Use the pre-break .40"),
            ("recovery", "Use the post-break .40"),
        ]:
            means = []
            for key, places in [
                ("render_fps", 3),
                ("present_p99_ms", 3),
                ("present_cv_pct", 3),
                ("fb_changes_s", 3),
            ]:
                differences = [
                    float(r["delta"])
                    for r in keep(paired, series="main", segment=seg, contrast="AB", metric=key)
                ]
                if group != "main":
                    a = get(rows, series=group, arm="A", segment=seg)
                    b = get(rows, series="recovery", arm="B", segment=seg)
                    differences.append(float(b[key]) - float(a[key]))
                means.append(difference(st.mean(differences), places))
            tests.append([title + " · " + segments[seg], len(differences), *means])
    return details(
        "How much did the break affect the answer?",
        line(
            "The first row per scene is the primary estimate. The alternatives add the fourth .41 launch to a .40 process either side of the break. The first alternative spans the break. The second assumes the .40 camera moved, which we could not verify. In these checks each block has equal weight."
        )
        + tab([".41 minus .40", "Pairs", "Render FPS", "Present p99 ms", "Variation pp", "FB/s"], tests),
    )


def image_switch():
    options = []
    pairs = [
        ("Experimental .41 · effect of skip", "default41", "skip41", ".41 default", ".41 + skip"),
        ("Control .40 · effect of skip", "default40", "skip40", ".40 default", ".40 + skip"),
        ("Default · switch build", "default40", "default41", ".40 default", ".41 default"),
        ("Skip · switch build", "skip40", "skip41", ".40 + skip", ".41 + skip"),
        ("Ship · .41 + skip · F6", "off", "restored", "NR off", "NR restored"),
        ("Dialogue · .41 default · F6", "speechOff", "speechOn", "NR off", "NR restored"),
    ]
    images = {row["name"]: "../" + row["image"] for row in read(data / "images.csv")}
    for name, x, y, a, b in pairs:
        options.append(
            f'<option value="{x}-{y}" data-left="{esc(images[x])}" data-right="{esc(images[y])}" data-left-label="{a}" data-right-label="{b}">{name}</option>'
        )
    return (
        """<div class="photo"><div class="controls">
<label>Compare captures<select id="pairmode">"""
        + "".join(options)
        + """</select></label>
<a href="../images/pacing-default41.webp" id="open-left">Open .41 default</a><a href="../images/pacing-skip41.webp" id="open-right">Open .41 + skip</a>
</div><div id="image-pair" class="pair">
<img id="image-right" alt=".41 with skip" width="2560" height="1440" src="../images/pacing-skip41.webp">
<img id="image-left" class="mask" alt=".41 default" width="2560" height="1440" src="../images/pacing-default41.webp">
<div class="slice"></div><span id="view-left" class="caption a">.41 default</span><span id="view-right" class="caption b">.41 + skip</span></div>
<input type="range" id="slice" min="0" max="100" value="50" aria-label="Percentage of the left image to reveal">
<output id="fraction"></output></div>"""
    )


def gallery(keys):
    docs = {r["name"]: r for r in read(data / "images.csv")}
    body = []
    for k in keys:
        r = docs[k]
        src = "../" + esc(r["image"])
        preview = src.replace("../images/", "../thumbs/")
        caption = esc(r["description"])
        desc = f"<figcaption><b>{esc(r['run'])}</b> · {caption}</figcaption>"
        body.append(
            f'<figure><a href="{src}"><img alt="{caption}" loading="lazy" width="720" height="405" src="{preview}"></a>{desc}</figure>'
        )
    return '<div class="gridpics">' + "".join(body) + "</div>"


def static_patches():
    src = read(data / "stationary-patches.csv")
    groups = ["AA", "BB", "CC", "DD", "AB", "CD", "AC", "BD"]
    body = []
    for region, name in [
        ("tank_no_animated_screen", "Tank"),
        ("light_bar", "Light bar"),
        ("barrels", "Barrels"),
        ("deck_vents", "Deck vents"),
        ("health_fill", "Health fill"),
    ]:
        points = []
        for arm in groups:
            match = keep(src, series="cross", region=region, arms=arm)
            vals = [float(x["rgb_mae"]) for x in match]
            points.append(fmt(st.median(vals), 3) if vals else "—")
        body.append([name] + points)
    return details(
        "Stationary pixels and repeated views",
        line(
            "A and B are .40 and .41 at default. C and D are the same builds with skip. AA through DD compare independent launches of the same condition. The other columns compare different conditions. Each cell is the median across all eligible pairs in the four-way experiment of the mean absolute RGB difference, on an 8-bit scale."
        )
        + tab(["Region", *groups], body)
        + line(
            "We include only views with zero-pixel offsets at both landmarks. Temporal effects, lighting and animation can change pixels between captures. These differences are useful for spotting conspicuous changes to the sampled regions. They are not an image-quality score."
        )
        + links(
            ("Region coordinates", "data/patches.csv"),
            ("Stationary comparisons", "data/stationary-patches.csv"),
            ("F6 comparisons", "data/pixels.csv"),
            ("Image index", "data/images.csv"),
        ),
    )


def visual_checks():
    s = [r for r in rows if r["series"] in ("main", "cross", "opt") and r["segment"] == "pan"]
    features = [checks[r["run"]] for r in s]
    toggle = [r for r in read(data / "pixels.csv") if r["series"] in ("main", "cross", "opt")]
    ok = sum(int(r["passes_both_regions"]) for r in toggle)
    ndup = sum(int(r["stale_first_restore"]) for r in toggle)
    assert all(int(q["off1_evaluations"]) == 0 and int(q["on1_evaluations"]) > 18 for q in features)
    witnesses = [r for r in read(data / "motion-checks.csv") if r["role"] in ("cross", "opt")]
    changed = sum(min(float(r["gray_mae_1"]), float(r["gray_mae_3"])) > 5 for r in witnesses)
    count = sum(int(r["hud_n"]) for r in s)
    lowest = min(float(r["health_min"]) for r in s)
    h = line(
        f"All {len(features)} matched launches stopped producing timed neural evaluations during the F6 off window. The first measured second after restoration had {min(int(x['on1_evaluations']) for x in features)}–{max(int(x['on1_evaluations']) for x in features)} evaluations. No quicksave key or screenshot-comparison hotkey was used."
    )
    h += gallery(["status", "flags"])
    h += line(
        "During a .41 gameplay check the neural network used 2.26 ms and routing took 0.08 ms, for 2.34 ms in that live reading. The layer ran at 1705 × 960 ahead of reconstruction. The screenshots below show the control panels from the four-way test, captured outside the timed windows."
    )
    h += gallery(["host", "neural"])
    h += line(
        "The game environment carried <code>PROTON_FSR4_UPGRADE=4.1.1</code>. The loader trace places the active upscaler library in the local OptiScaler directory. The live panel shows FSR 4.1.2 FP8, preset 1, DLSS Quality input and 2560 × 1440 output. We report the version shown by the host. "
        + link("data/evidence.csv", "See the load checks")
        + "."
    )
    h += line(
        "The .41 diagnostic history records an initial 1690 × 951 network build. A build event does not establish where inference ran. The active plan and both review status panels show 1705 × 960. Completed layer records in all 70 sampled processes list that resolution. The interrupted startup has no process sample."
    )
    h += host_audit()
    h += line(
        "The NR settings panel identifies placement. At some instants the sidebar shows FG off or zero active layers. We use completed GPU queries, the live layer view, the motion readback and the host’s generation status together. The sidebar alone does not resolve which passes ran on each rendered frame.",
        "note",
    )
    h += (
        "<h3>Look at the same view</h3>"
        + line(
            "The four stationary captures are from the first matched four-way block. The F6 comparisons show the ship with skip and dialogue with the default workarounds. Each pair comes from a single .41 launch. Characters continue moving during dialogue. Drag the divider or open either source at 2560 × 1440."
        )
        + image_switch()
    )
    first_restore = (
        f"The first restored image exactly duplicated the last off capture in {ndup} launches."
        if ndup
        else "Every first restored capture differed from its preceding off capture."
    )
    h += line(
        f"In {ok} of {len(toggle)} launches the change after switching NR off exceeded twice the on-to-restored difference in each of three regions, the tank, barrels and deck vents. We consistently used the later off and restored captures. {first_restore} We retained all F6 comparison results independently of the timing checks."
    )
    h += static_patches()
    h += (
        "<h3>Motion and the HUD</h3>"
        + line(
            f"Across {count:,} HUD samples in matched pans, the minimum red coverage in the fixed health-bar patch was {fmt(lowest * 100, 1)}%. In {changed} of {len(witnesses)} four-way and overlay pans, both off-center samples differed from the starting view by more than five gray levels on average. These checks can reveal a missing health bar or stationary view. They cannot rule out edge ghosting or brief damage to other elements."
        )
        + links(("Pan evidence", "data/motion-checks.csv"), ("Response samples", "data/response.csv"))
    )
    h += details(
        "Camera response and sensitivity",
        latency_table()
        + line(
            "The standard probe measures the first threshold-crossing image change after a relative mouse input in the XWayland game window. Twenty separate trials followed each pan. We reject waits of 250 ms or more and pre-input noise of 1.5 or above. At least 16 valid responses are required for a per-run median. The first column of medians pools accepted trials. The second also removes readings below 15 ms. The final column gives equal weight to each qualified launch."
        )
        + line(
            "Near-instant samples can reflect unrelated earlier changes. The image stream is upstream of the panel and the probe is sensitive to scene motion. Interpret this as a check for gross response changes only. No input-to-photon latency was measured."
        )
        + links(("Numerical summary", "data/latency.csv")),
    )
    return h


def display_sampling():
    subset = [r for r in read(data / "cadence.csv") if r["series"] in ("main", "cross", "opt")]
    missing = [r for r in subset if int(r["missed_sequences"])]
    if not missing:
        return line("The display sampler observed every vblank in the matched score windows.", "note")
    sum(int(r["missed_sequences"]) + int(r["complete_intervals"]) for r in subset)
    important = max(missing, key=lambda r: float(r["switches_max_extra_s"]))
    detail = tab(
        ["Launch", "Scene", "Missing", "Observed FB/s", "Upper bound FB/s"],
        [
            [
                r["run"],
                segments[r["segment"]],
                r["missed_sequences"],
                fmt(r["switches_observed_s"]),
                fmt(r["switches_upper_s"]),
            ]
            for r in missing
        ],
    )
    return details(
        "Could missed samples hide the pacing difference?",
        line(
            f"The sampler missed {sum(int(r['missed_sequences']) for r in missing)} vblanks across {len(missing)} of the {len(subset)} score windows. For a gap spanning several refreshes, we counted at most one ID change per refresh. The largest possible increase attributable to missed samples in a single window was {fmt(important['switches_max_extra_s'])} changes/s. This bound covers gaps in the sampler only. It cannot correct for buffer reuse or identify the image on the panel."
        )
        + detail,
    )


def review_table():
    table = []
    for arm in ["B", "D"]:
        for phase, name in [("traverse", "Walk to NPC"), ("npc", "Dialogue"), ("reloaded", "After reload")]:
            sel = keep(rows, series="review", arm=arm, segment=phase)
            if not sel:
                continue
            (r,) = sel
            table.append(
                [
                    condition[arm],
                    name,
                    fmt(r["seconds"], 1),
                    fmt(r["render_fps"]),
                    fmt(r["present_rate"]),
                    fmt(r["present_ratio"], 3),
                    fmt(r["present_p99_ms"]),
                    fmt(r["fb_changes_s"]),
                    fmt(r["nr_gpu_ms"], 3),
                ]
            )
    if not table:
        return ""
    return tab(
        [".41 review", "Scene", "s", "Render FPS", "Presents/s", "Ratio", "Gap p99 ms", "FB/s", "NR ms"],
        table,
    ) + line(
        "The traversal includes a turn and a door interaction. The dialogue and reload use short, separate windows. These exploratory observations check behavior beyond the stationary and camera tests. Their timings do not contribute to the matched estimates.",
        "note",
    )


def edge_table():
    if not (data / "edges.csv").is_file():
        return ""
    cells = []
    for tag in ["ax-review-41-base-final", "ax-review-41-skip-final"]:
        tests = keep(read(data / "edges.csv"), run=tag)
        if not tests:
            continue
        passive = [r for r in tests if int(r["dx"]) == 0]
        usable = [r for r in tests if int(r["dx"]) != 0 and int(r["detected"])]

        def middle(field, k=1, usable=usable):
            return fmt(st.median(float(x[field]) for x in usable), k) if usable else "—"

        cells.append(
            [
                ".41 + skip" if "-skip-" in tag else ".41 default",
                f"{len(usable)} / {len(tests) - len(passive)}",
                f"{sum(int(r['detected']) for r in passive)} / {len(passive)}",
                middle("previous_ms"),
                middle("first_ms"),
                middle("sample_width_ms"),
            ]
        )
    return (
        "<h3>Did the picture move in the requested direction?</h3>"
        + line(
            "The normal response probe occasionally counted extremely early image changes. In separate .41 reviews we also required a coherent horizontal displacement in the expected direction in two consecutive window reads. Six passive trials per launch sent no input."
        )
        + tab(
            [
                "Review",
                "Detected",
                "Passive detections",
                "Previous read · ms",
                "First shifted · ms",
                "Sample spacing · ms",
            ],
            cells,
        )
        + line(
            "Times are medians per launch. The first shifted image brackets the observed transition with the previous read. These observations include capture overhead. The two sampling intervals differ considerably. The brackets overlap and two launches cannot establish a latency effect."
        )
        + links(
            ("Additional procedure", "../data-guide/#camera-response"), ("Direction checks", "data/edges.csv")
        )
    )


def motion_table():
    table = []
    if not (data / "motion.csv").exists():
        return ""
    for r in read(data / "motion.csv"):
        tag = r["run"]
        arm = get(logs, run=tag)["arm"]
        proof = get(read(data / "diagnostics/readback.csv"), run=tag)
        table.append(
            [
                link("data/diagnostics/" + tag + "/motions.csv", condition[arm]),
                r["unique"] + " / " + r["tiles"],
                r["same_direction"] + " / " + r["shifts"],
                r["most_common_px"],
                r["tlas"],
                r["rays"],
                r["neural"],
                fmt(r["transitions_per_render"], 3),
                fmt(r["static_mae"], 2) + " → " + fmt(r["aligned_mae"], 2),
                proof["dispatch_warp"],
            ]
        )
    h = "<h3>Did the extra presents contain motion?</h3>" + line(
        "All four captures contained 320 distinct bands. All 319 transitions in each capture shifted in the expected direction. A displacement of three pixels was most common. We counted 106 or 107 ray calls over each readback and approximately three image transitions per measured render."
    )
    h += line(
        "The four continuous turns had the same sequence of 54 labeled Enabler dispatches in three command buffers. This agreement lets us use the same optical flow and interpolation timing markers. A matching sequence alone cannot tell us how the driver scheduled the work. No recognized frame-warp dispatch appeared."
    )
    return (
        h
        + line(
            "During a separate continuous turn we read a narrow strip from consecutive swapchain images before composition. Each transition was matched at 49 possible horizontal offsets. The table counts shifts in the dominant direction and compares median error at zero shift with the best fit. The band hashes test uniqueness independently of that fit."
        )
        + tab(
            [
                "Readback",
                "Unique / images",
                "Same way",
                "Mode px",
                "TLAS",
                "Rays",
                "NR",
                "Steps/render",
                "Error before → after",
                "Warp dispatches",
            ],
            table,
        )
        + line(
            "The turn and image copies perturb timing. These runs establish motion upstream of the compositor. They do not establish physical scanout of every generated frame. Open a build name for all transition costs. The warp count covers recognized Enabler labels only.",
            "note",
        )
        + links(("Readback counts", "data/diagnostics/readback.csv"), ("Shift summaries", "data/motion.csv"))
    )


def stages_table():
    if not (data / "phases.csv").exists():
        return ""
    timed = read(data / "phases.csv")
    only = [r for r in timed if r["run"].startswith("flow-")]
    body = []
    for k in ("stationary", "pan", "turn"):
        for a in ("A", "B"):
            cohort = [r for r in only if r["segment"] == k and get(logs, run=r["run"])["arm"] == a]
            if not cohort:
                continue

            def period(field, cohort=cohort):
                return fmt(st.mean(float(r[field]) for r in cohort), 4)

            body.append(
                [
                    segments[k] + " · " + condition[a],
                    len(cohort),
                    sum(int(r["triplets"]) for r in cohort),
                    *[
                        period(f)
                        for f in ("flow_ms", "first_ms", "second_ms", "pair_ms", "sum_ms", "sum_p95_ms")
                    ],
                ]
            )
    return (
        "<h3>GPU intervals in the generation path</h3>"
        + line(
            "We scheduled two timing launches per build in reverse pair order, with the default Unreal workarounds. The Runs column counts only captures that passed both motion and endpoint checks. Labels and dispatch dimensions were checked against the separate motion captures. We report the mean of the per-launch medians and of the per-launch 95th percentiles, in milliseconds."
        )
        + tab(
            ["Timing only", "Runs", "Triplets", "Flow", "First", "Second", "Both FI", "Sum", "Sum p95"], body
        )
        + line(
            "These GPU timestamp spans bracket the identified optical-flow and interpolation groups. They can include waiting and contention. The sum adds the three spans per triplet before taking the median. It is not a frame budget, critical path or estimate of the FPS cost. Diagnostic passes also enable <code>debug_utils</code> and never enter the main frame-rate averages.",
            "note",
        )
        + links(
            ("All pass summaries", "data/phases.csv"),
            ("Diagnostic acceptance checks", "data/diagnostic-checks.csv"),
            (
                "Vulkan timestamp rules",
                "https://docs.vulkan.org/spec/latest/chapters/queries.html#queries-timestamps",
            ),
        )
    )


def findings():
    n = ab("render_fps", "pan", "unflagged")["blocks"]
    a = ab("render_fps", "pan", "unflagged")
    p = ab("present_p99_ms", "pan", "unflagged")
    h = line(
        f"<strong>Across all {n} default pairs</strong>, the experimental build averaged {fmt(a['to_mean'])} rendered FPS in motion against {fmt(a['from_mean'])} for .40. It was faster in {a['n_positive']} pairs and slower in {a['n_negative']}. Individual differences ranged from {difference(a['min_delta'], 3)} to {difference(a['max_delta'], 3)} FPS. The average p99 present gap changed by {difference(p['delta'], 4)} ms. The readings do not support a meaningful speedup or penalty for the new file on this system."
    )
    h += line(
        "The direct test, the independent repetition within the four-way experiment and the pooled defaults all use the same game profile. The overlay check re-enables the OptiScaler counter and file logging together. Changes are calculated before rounding. CV is the coefficient of variation, the gap standard deviation as a percentage of the mean.",
        "note",
    )
    return h + repeatability() + fourth_block() + sensitivity_four()


def flag_findings():
    low = ab("render_fps", "pan", "cross", "BD")
    records = [
        r
        for r in keep(paired, series="cross", segment="pan", metric="present_p99_ms")
        if r["contrast"] in ("AC", "BD")
    ]
    positive = sum(float(r["delta"]) < 0 for r in records)
    h = line(
        f"<strong>The skip option shortened the p99 present gap in {positive} of {len(records)} within-build comparisons.</strong> In the .41 camera pan, rendered FPS fell by {fmt(-float(low['delta']))} ({fmt(-float(low['relative_pct']), 1)}%). The rate of Vulkan calls fell too. The calls were spaced much more evenly, and the display sampler saw a different framebuffer ID on nearly every refresh."
    )
    h += line(
        "“Default” means <code>VKD3D_CONFIG</code> was unset. “Skip” means it contained only <code>skip_application_workarounds</code>. The two runtime checks were the actual game environment and vkd3d-proton’s configuration log."
    )
    h += presentation_lanes() + flag_tables()
    h += cadence_table() + display_sampling()
    h += line(
        f"In the flagged .41 pan, XWayland reported {val('D', 'xp_distinct_msc_s', 1, 'pan', 'cross')} distinct completion counters per second on a 143.91 Hz display. This exceeds the physical refresh rate and illustrates why neither these counters nor the overlay FPS can measure physical output.",
        "caution",
    )
    return h


def queue_tables():
    if not (data / "queues.csv").exists():
        return ""
    traces = read(data / "queues.csv")
    out = []
    routes = []
    detail = []
    for seg in ("pan", "stationary", "turn"):
        for arm in "ABCD":
            sel = [r for r in traces if r["segment"] == seg and get(logs, run=r["run"])["arm"] == arm]
            if not sel:
                continue
            (r,) = sel
            t = r["run"]
            path = "data/diagnostics/" + t + "/"
            phase = get(read(data / "phases.csv"), run=t, segment=seg)
            title = condition[arm] + " · " + segments[seg]

            def number(d, key, places=3):
                return fmt(d[key], places) if d.get(key) else "—"

            out.append(
                [
                    link(path + "queues.csv", title),
                    phase["triplets"],
                    r["flow_queue"],
                    r["first_queue"],
                    r["second_queue"],
                    r["ray_queue"],
                    r["tlas_queue"],
                    r["present_queue"],
                    number(phase, "separate_submit_pct", 1),
                    number(phase, "second_minus_first_submit_us", 1),
                ]
            )
            detail.append(
                [
                    link(path + "passes.csv", title),
                    number(phase, "sum_ms"),
                    number(phase, "elapsed_ms"),
                    number(phase, "first_to_second_gap_ms"),
                    number(phase, "overlapping_interpolation_pct", 2),
                    number(r, "mfg_over_rt_pct", 2),
                    number(r, "mfg_over_nr_pct", 2),
                ]
            )
            for k, label in [
                ("flow", "Optical flow"),
                ("first", "First interpolation"),
                ("second", "Second interpolation"),
                ("ray", "RT dispatch"),
                ("tlas", "TLAS build"),
            ]:
                if seg != "pan":
                    continue
                routes.append(
                    [
                        condition[arm],
                        label,
                        r[k + "_n"],
                        r[k + "_queue"],
                        r[k + "_record_threads"],
                        r[k + "_submit_threads"],
                        number(r, k + "_record_to_submit_ms"),
                        number(r, k + "_submit_to_gpu_ms"),
                        number(r, k + "_median_ms"),
                    ]
                )
    text = "<h3>Which queues did the work?</h3>"
    text += line(
        "A separate set of launches traced the command buffers from recording to queue submission and GPU timestamps. F is the Vulkan queue family and Q is the queue index in that family. The last columns show how often the two interpolations were in different host submit calls and the median difference in call start times. A separate submission can still run on the same queue."
    )
    text += tab(
        ["Trace", "Sets", "Flow", "FI 1", "FI 2", "Ray", "TLAS", "Present", "Separate %", "Submit Δ µs"], out
    )
    text += details(
        "Recording, submission and GPU intervals during the pan",
        line(
            "Anonymous worker numbers identify threads within one process only. Record → call starts at the first marker of a group, before it finishes recording. Call → GPU is the calibrated estimate from host submission start to the GPU marker. Values are per-event medians. Each build uses a fresh process."
        )
        + tab(
            [
                "Pan",
                "Marker",
                "Count",
                "Queue",
                "Record ID",
                "Submit ID",
                "Record → call ms",
                "Call → GPU ms",
                "GPU span ms",
            ],
            routes,
        ),
    )
    text += "<h3>Did the recorded intervals overlap?</h3>"
    text += line(
        "For complete sets, span runs from the start of flow to the end of the second interpolation. The gap is the start of the second interpolation minus the end of the first. The FI overlap column counts sets where that gap is negative. The final columns give the share of measured generation time that also falls inside ray or top-level build markers, or inside neural evaluation. Intersecting merged intervals avoids counting overlaps twice."
    )
    text += tab(["Trace", "Sum ms", "Span ms", "FI gap ms", "FI overlap %", "With RT %", "With NR %"], detail)
    text += line(
        "GPU times can include dependencies and waits between the timestamps. The markers cover only part of the game’s work. The intersection cannot establish concurrent shader execution or hardware occupancy. A small or zero intersection does not rule out overlap with unmeasured game work. Extra markers and logging can shift scheduling.",
        "note",
    )
    text += links(
        ("Queue summaries", "data/queues.csv"),
        ("Pass timings", "data/phases.csv"),
        (
            "Timestamp comparisons",
            "https://docs.vulkan.org/spec/latest/chapters/queries.html#queries-timestamps",
        ),
    )
    return text


def engine_comparison():
    h = "<h3>Workload during the scored pan</h3>"
    h += line(
        "The card and game measurements below use the four balanced blocks with the overlay and file logging disabled. Engine busy time comes from the game’s AMDGPU client. Peak VRAM includes other applications and the desktop."
    )
    h += table_group(
        [
            ("GFX busy %", "gfx_busy_pct", 2),
            ("Compute busy %", "compute_busy_pct", 2),
            ("Compute ms/render", "compute_ms_per_render", 3),
            ("NR GPU ms", "nr_gpu_ms", 3),
            ("VRAM peak GiB", "peak_device_GiB", 3),
            ("Resident GiB", "resident_median_GiB", 3),
        ]
    )
    h += details("Power, clocks, temperature and GPU memory in the direct comparison", hardware())
    return h


def where_pacing_changed():
    c = ab("present_p99_ms", "pan", "cross", "CD")
    success = int(c["n_negative"])
    r = ab("render_fps", "pan", "cross", "CD")
    p = ab("present_call_p99_ms", "pan", "cross", "BD")
    h = "<h3>Inside the call or between calls?</h3>"
    h += line(
        f"In the .41 pan the p99 duration of a Vulkan present call was {fmt(float(p['from_mean']) * 1000, 1)} µs by default and {fmt(float(p['to_mean']) * 1000, 1)} µs with the option. Both are short compared with the millisecond gaps between call starts. Investigation of the bursts should include work leading up to each present."
    )
    h += table_group(
        [
            ("Call p99 ms", "present_call_p99_ms", 4),
            ("Gap p50 ms", "present_p50_ms", 3),
            ("Gap p95 ms", "present_p95_ms", 3),
            ("Gap p99 ms", "present_p99_ms", 3),
            ("3-gap SD ms", "present_triplet_sd_ms", 3),
            ("NR start p99 ms", "nr_p99_ms", 3),
        ]
    )
    h += line(
        "The three-gap standard deviation uses the time from each call start to the call three positions later. The windows overlap. They do not identify individual generated frames. NR start p99 describes base-frame cadence and can increase even while the gap between presentations shrinks.",
        "note",
    )
    h += line(
        f"With the flag on both builds, .41 had a shorter p99 gap in {success} of {c['blocks']} pan comparisons. The mean difference was only {difference(c['delta'], 3)} ms. The difference in rendered FPS was {difference(r['delta'], 3)} with individual pairs ranging from {difference(r['min_delta'], 3)} to {difference(r['max_delta'], 3)}. These shifts are small beside the effect of the flag itself."
    )
    return h


def host_audit():
    events = cover("host-events")
    lines = []
    for r in logs:
        if not int(r["opti_overlay"]):
            continue
        tag = r["run"]
        group = keep(events, run=tag)
        maximum = max(int(x["active_after"]) for x in group)

        def count(kind, group=group):
            return len([x for x in group if x["event"] == kind])

        lines.append(
            [
                tag,
                r["role"],
                r["build"],
                count("warning"),
                count("forward"),
                count("create"),
                count("release"),
                maximum,
            ]
        )
    return details(
        "What did the host log before and after the startup warning?",
        line(
            "With OptiScaler logging enabled both builds reported an early swapchain initialization warning. The host subsequently passed frame generation through to the DLSS-G replacement and created the feature. The observed feature lifetimes never overlapped. The log messages about a missing Enabler INI and a preloaded Streamline interposer are preserved in the provider files."
        )
        + tab(
            ["Launch", "Role", "Version", "Warnings", "Forwarded", "Created", "Released", "Peak live"], lines
        )
        + line(
            "The warning count covers the FGHooks swapchain message only. Each feature count covers the specific modified DLSS-G path. Other loaded modules can be inactive. The separate readback, execution checks and 3× ratio establish what reached the presentation path."
        )
        + links(("Selected host messages and feature events", "data/host-events.csv")),
    )


def gpu_events():
    """Draw timestamp intervals only within one calibrated device and capture."""
    if not (data / "queues.csv").exists():
        return ""
    datasets = []
    for path in sorted((data / "diagnostics").glob("ax-trace-*/queues.csv")):
        tag = path.parent.name
        arm = get(logs, run=tag)["arm"]
        q = read(path)
        if not q or {r["calibrated"] for r in q} != {"1"}:
            continue
        if not path.with_name("nr.csv").is_file():
            continue
        nr = read(path.with_name("nr.csv"))
        for segment in ["pan", "stationary", "turn"]:
            markers = {}
            for key in ["tlas", "ray", "nr", "flow", "first", "second"]:
                subset = keep(nr, segment=segment) if key == "nr" else keep(q, segment=segment, kind=key)
                assert len(subset) > 130
                times = sorted((int(r["gpu_start_ns"]), int(r["gpu_end_ns"])) for r in subset)
                ids = sorted({r.get("queue", "") for r in subset})
                markers[key] = {"q": " / ".join(ids), "spans": times}
            datasets.append(
                {
                    "arm": arm,
                    "name": condition[arm],
                    "s": segment,
                    "title": segments[segment],
                    "id": tag,
                    "lanes": markers,
                }
            )
    if len(datasets) != 12:
        raise ValueError("Incomplete GPU timelines")
    datasets.sort(key=lambda r: (r["arm"], ["pan", "stationary", "turn"].index(r["s"])))
    return datasets


def gpu_viewer():
    return """<div class="chart" id="gpu-view">
<h3>Explore a single GPU recording</h3>
<p class="subtle">Each bar spans a pair of GPU timestamps. Hover, focus or tap a bar for the full duration. The clock resets in each scene. These diagnostics include extra instrumentation and never enter the main averages.</p>
<div class="controls">
<label>Queue trace<select id="gpu-run"></select></label>
<label>Scene<select id="gpu-seg"><option value="pan">Alternating pan</option><option value="stationary">Stationary</option><option value="turn">One-way turn</option></select></label>
<label>Time span<select id="gpu-span"><option value="20">20 ms</option><option value="50" selected>50 ms</option><option value="100">100 ms</option><option value="200">200 ms</option></select></label>
<label class="gpu-slide">Recording position<input type="range" id="gpu-position" value="1500" step="1" min="0" max="4000"></label>
<output id="gpu-time" for="gpu-position"></output>
</div>
<div class="stage"><svg id="gpu-timing" viewBox="0 0 1040 285" aria-label="Selected timestamp spans on the GPU clock" role="group"></svg></div>
<output id="gpu-marker" aria-live="polite"></output>
<p class="note">The upper three tracks show selected game and neural work. The lower three show the frame generator. A gap can contain work outside these markers. Thin bars are at least one screen unit wide. The neural timer does not report its queue.</p>
<div class="downloads"><a id="gpu-csv" href="../data/pacing/queues.csv">Queue events</a><a id="gpu-nr" href="../data/pacing/queues.csv">Neural events</a><a id="gpu-sets" href="../data/pacing/queues.csv">Interpolation sets</a></div>
</div>"""


def complete():
    assert len(keep(stats, series="mechanism", segment="pan")) == 4
    assert len(cover("motion")) == 4 and len(cover("edges")) == 60
    valid_gpu = {r["run"] for r in logs if r["role"] in ("timing", "trace")}
    valid_queue = {r["run"] for r in logs if r["role"] == "trace"}
    assert valid_gpu == {r["run"] for r in cover("phases")}
    assert valid_queue == {r["run"] for r in cover("queues")}
    assert len(cover("phases")) == 3 * len(valid_gpu) and len(cover("queues")) == 3 * len(valid_queue)
    assert len(keep(rows, series="review", segment="npc")) == 2
    base_pan = ab("render_fps", "pan", "unflagged")
    flag = ab("present_p99_ms", "pan", "cross", "BD")
    lead = (
        f"The experimental .41 build performed much like .40. Across {base_pan['blocks']} unflagged pairs, rendered FPS changed by {difference(base_pan['delta'], 3)} during the camera pan. "
        f"On .41, skipping VKD3D application workarounds cut the p99 gap between presents from {fmt(flag['from_mean'])} to {fmt(flag['to_mean'])} ms. The cost was {fmt(-float(ab('render_fps', 'pan', 'cross', 'BD')['delta']))} rendered FPS. We saw a similar result on .40."
    )
    primary = (
        "We first changed only the Enabler DLL to test whether the experimental full-async build would improve performance or compete with the game for GPU time. "
        "The direct test contains three uninterrupted pairs from the same save. A break and two focus losses disrupted the fourth pair, which is documented separately."
    )
    caution = (
        "The 3× ratio counts successful Vulkan presents per rendered frame. The display refreshes at 143.91 Hz. "
        "Framebuffer changes provide a second observation closer to the display, but only an optical measurement could confirm what a viewer saw."
    )
    timing = "A long pause can follow two very short intervals even at 200 presents per second. Select “4-way · effect of skip on .41” and use the second chart to see where those gaps fall relative to the display refreshes."
    replication = findings()
    guidance = line(
        "<strong>Practical takeaway.</strong> Between these two builds, .40 with the game-specific option delivered nearly the same pacing and throughput as the experimental .41 with the option. It offers a way to try the pacing change without installing the experimental build. The regular .26 installation was left unchanged. This test did not evaluate the option on .26. Keep any trial limited to this title because the option also affects shader rules.",
        "caution",
    )
    flags = (
        flag_findings()
        + where_pacing_changed()
        + guidance
        + "<h3>Which setting mattered?</h3>"
        + submission_finding()
        + mechanism_table()
        + supplemental_misses()
    )
    gpu = gpu_finding() + engine_comparison() + stages_table() + queue_tables() + gpu_viewer()
    visual = (
        visual_checks()
        + motion_table()
        + "<h3>Walking, dialogue and reloading</h3>"
        + review_finding()
        + review_table()
        + gallery(selected_images())
        + edge_table()
    )
    return {
        "LEAD": lead,
        "PRIMARY": primary,
        "CAUTION": caution,
        "REPLICATION": replication,
        "TIMING": timing,
        "FLAG": flags,
        "GPU": gpu,
        "VISUAL": visual,
        "METHOD": methods(),
    }


def supplemental_misses():
    bad = cover("excluded-values", series="mechanism")
    if not bad:
        return ""
    cells = []
    for tag in dict.fromkeys(r["run"] for r in bad):
        a = get(bad, run=tag, segment="stable")
        b = get(bad, run=tag, segment="pan")
        motion = get(excluded, attempt=tag)
        start = motion["start_window_dx"] + " / " + motion["start_crate_dx"]
        stop = motion["end_window_dx"] + " / " + motion["end_crate_dx"]
        cells.append(
            [
                tag,
                start,
                stop,
                fmt(a["present_p99_ms"], 3),
                fmt(b["present_p99_ms"], 3),
                fmt(b["render_fps"]),
                fmt(b["fb_changes_s"]),
            ]
        )
    return details(
        "Which supplemental launches were excluded?",
        line(
            "A failed camera check excludes the entire launch, including the stationary window. The first .41 run with both options had a zero-pixel endpoint offset. None of its 20 response trials registered and all three motion patches changed by less than one gray level. Each pair of offsets below gives the horizontal error at the window and crate in pixels."
        )
        + tab(["Attempt", "Start", "End", "Still p99 ms", "Pan p99 ms", "Pan FPS", "Pan FB/s"], cells)
        + links(
            ("All excluded timings", "data/excluded-values.csv"), ("Camera offsets", "data/exclusions.csv")
        ),
    )


def sequence(a, b, k="present_p99_ms", decimals=2, phase="pan", group="mechanism"):
    return val(a, k, decimals, phase, group) + " → " + val(b, k, decimals, phase, group)


def reversal():
    for a, b in [("C", "X"), ("D", "Y")]:
        for seg in ["stable", "pan"]:
            assert avg(b, seg, "present_p99_ms", "mechanism") - avg(a, seg, "present_p99_ms", "mechanism") > 7
            assert avg(a, seg, "fb_changes_s", "mechanism") - avg(b, seg, "fb_changes_s", "mechanism") > 60
    return sequence("C", "X"), sequence("D", "Y")


def submission_finding():
    forty, private = reversal()
    h = line(
        f"<strong>Restoring one Unreal setting brought back the bursts.</strong> With the other workarounds still skipped, adding <code>no_staggered_submit</code> raised the p99 gap from {forty.replace(' → ', ' to ')} ms on .40 and from {private.replace(' → ', ' to ')} ms on .41 in motion. We saw the same reversal in the stationary windows."
    )
    h += line(
        "This points to submission scheduling in the tested vkd3d-proton path. The setting affects CPU waiting as well as staggered submission, so this experiment cannot separate those two branches. The result is specific to this executable, Proton build, display configuration and workload. Skipping all workarounds also bypasses other game and shader rules."
    )
    return h


def compact_card():
    a, b = reversal()
    return f"Adding no_staggered_submit to skip brought back the bursts on both builds. Pan p99 was {a} ms on .40 and {b} ms on .41. One follow-up pair per build."


def timings(phase="pan"):
    p = cover("phases", segment=phase)

    def build(arm):
        values = [
            float(x["sum_ms"])
            for x in p
            if x["run"].startswith("flow-") and get(logs, run=x["run"])["arm"] == arm
        ]
        assert len(values) == {"A": 1, "B": 2}[arm]
        return fmt(st.mean(values), 5)

    return build("A") + " → " + build("B")


def trace_values(arm, seg="pan"):
    run = get(logs, role="trace", arm=arm)["run"]
    args = {"segment": seg, "run": run}
    data = get(cover("queues"), **args)
    v = cover("queue-volume", **args)
    g = get(v, queue="F0Q0")
    c = get(v, queue="F1Q3")
    assert data["calibrated"] == "1"
    assert data["ray_n"] == g["ray_markers"] == c["ray_markers"]
    assert data["flow_queue"] == data["first_queue"] == data["second_queue"] == "F1Q3"
    assert data["tlas_queue"] == data["ray_queue"] == data["present_queue"] == "F0Q0"
    assert float(data["mfg_over_nr_pct"]) == 0 and float(data["mfg_over_rt_pct"]) == 0
    phase = get(cover("phases"), **args)
    assert float(phase["separate_submit_pct"]) == 100 and float(phase["overlapping_interpolation_pct"]) == 0
    return {
        "calls": g["calls_per_render"],
        "buffers": g["command_buffers_per_render"],
        "ratio": g["buffers_per_call"],
        "compute": c["calls_per_render"],
        "record": data["flow_record_to_submit_ms"],
        "wait": data["flow_submit_to_gpu_ms"],
        "sync": g["no_buffer_calls_per_render"],
        "count": g["ray_markers"],
        "total": g["calls"],
    }


def trace_delta(key, k=2, arms="BD"):
    return " → ".join(fmt(trace_values(a)[key], k) for a in arms)


def gpu_finding():
    h = line(
        f"<strong>The measured generation passes took about 0.82 ms during the pan on both builds.</strong> With the workarounds active, the mean of the per-run median sums was {timings()} ms for .40 → .41 and {timings('stationary')} ms at rest. Only one .40 and two .41 timing runs passed the camera checks. The other .40 slot failed three times. We kept it out of the comparison. This small sample cannot resolve a difference in the cost of the passes."
    )
    h += line(
        "All four queue traces used the same compute queue for flow and interpolation. The two interpolations used separate submissions and their measured GPU intervals ran in sequence. We saw no overlap with the marked ray-tracing or neural intervals. These markers leave other game work and internal scheduling unobserved."
    )
    h += "<h3>What changed in the command stream?</h3>"
    h += line(
        "The graphics queue received nearly twice as many submit calls per render with skip, even though the number of command buffers changed little. Each submit carried about half as many buffers on average. The compute queue carrying frame generation had close to seven submit calls per render in all four traces."
    )
    examples = []
    for arm in "ABCD":
        row = trace_values(arm)
        examples.append(
            [condition[arm], row["count"]]
            + [fmt(row[k]) for k in ("calls", "buffers", "ratio", "compute", "record", "wait")]
        )
    h += tab(
        [
            "Pan trace",
            "RT markers",
            "GFX calls/render",
            "GFX buffers/render",
            "GFX buffers/call",
            "Compute calls/render",
            "Flow record → call ms",
            "Flow call → GPU ms",
        ],
        examples,
    )
    h += line(
        f"On .41, the typical optical-flow submission happened later relative to recording ({trace_delta('record')} ms). We observed its first GPU marker sooner after the host call began ({trace_delta('wait')} ms). The two intervals have separate medians. The second uses calibrated timestamps and includes synchronization delays. Neither interval measures input latency."
    )
    h += details(
        "How we counted submits",
        line(
            "This is an exploratory analysis of one queue trace per condition. We counted host Vulkan submit calls with at least one submit record, including synchronization-only submissions. Each call can contain several batches. GFX and Compute refer to F0Q0 and F1Q3 here. We counted command-buffer entries in those batches. We divided counts by the number of ray markers, one per rendered frame in this scene, in windows trimmed by 100 ms at both ends. Call and marker assignment use the submit and recording times respectively, so boundary effects are possible."
        )
        + line(
            f"On .41 the graphics queue also carried roughly {fmt(trace_values('B')['sync'], 0)} synchronization-only calls per render in both cases. The change in graphics calls is consistent with a difference in batching. Establishing which implementation detail caused the pacing change would require further instrumentation."
        )
        + links(
            ("Counts and rates", "data/queue-volume.csv"),
            ("Diagnostic checks", "data/diagnostic-checks.csv"),
            ("Reading guide", "../data-guide/#pacing-protocol"),
        ),
    )
    return h


def selected_images():
    return ["hall", "dialogue", "reload", "graphics", "rt", "statusbase", "diagnosticbase", "diagnostic"]


def review_finding():
    def rate(arm, scene):
        return fmt(get(rows, series="review", segment=scene, arm=arm)["fb_changes_s"])

    h = line(
        "We walked to Niles Abara aboard the Incognito, entered dialogue, toggled neural rendering with F6, and reloaded the same save without choosing a reply. Both .41 runs returned to the main menu and exited cleanly. Both landmarks were back at their original positions after loading. The sampled HUD and dialogue options remained legible."
    )
    h += line(
        f"Presentation was more evenly spaced in both scenes with skip. With skip, the primary framebuffer changed {rate('D', 'traverse')} times per second on the walk and {rate('D', 'npc')} times per second during dialogue, compared with {rate('B', 'traverse')} and {rate('B', 'npc')} by default. A steady 143 updates per second across gameplay would overstate the evidence."
    )
    h += line(
        "An early image from the default review narrowly missed the scene tolerance. We left the lead-in still and pan out of both reviews. Only the separate walk, dialogue and reloaded windows appear below. "
        + link("data/review-checks.csv", "Check the landmarks")
        + "."
    )
    return h


def draw(title, unit, key, lim, marker, note):
    h = "<article><h2>" + title + '</h2><div class="unit">' + unit + "</div>"
    for a in ("A", "C", "B", "D"):
        v = avg(a, "pan", key, "cross")
        shade = "#7ee3c1" if a in "CD" else "#97c9ff"
        if a == "B":
            h += '<div class="rule"></div>'
        h += (
            '<div class="lane"><div>'
            + condition[a]
            + '</div><div class="bar"><i style="background:'
            + shade
            + ";width:"
            + str(100 * v / lim)
            + '%"></i>'
        )
        if marker:
            h += '<i class="ref" style="left:' + str(100 * marker / lim) + '%"></i>'
        h += "</div><strong>" + fmt(v, 2) + "</strong></div>"
    h += '<p class="foot">' + note + "</p></article>"
    return h


def card(
    headline,
    mechanism,
    result,
    subtitle="The Outer Worlds 2 · The Incognito · 2560 × 1440 · AMD Radeon RX 9070 XT · 143.91 Hz",
):
    template = (src / "pacing-summary.html").read_text()
    block1 = draw(
        "Rendered FPS",
        "Base frames per second",
        "render_fps",
        81,
        60,
        "White mark at 60 FPS. Higher is faster.",
    )
    block2 = draw(
        "Present gap p99",
        "Milliseconds between calls",
        "present_p99_ms",
        16,
        1000 / 143.912,
        "One refresh is 6.95 ms. Shorter gaps are better.",
    )
    block3 = draw(
        "Framebuffer changes",
        "Primary plane ID changes per second",
        "fb_changes_s",
        150,
        143.912,
        "White mark at 143.91 Hz. This is a proxy for panel activity.",
    )
    paired = []
    for group in ("main", "cross"):
        trial = ab("render_fps", "pan", group)
        tag = "Direct" if group == "main" else "Replication"
        paired.append(
            f"<tr><th>{tag}</th><td>{trial['blocks']}</td>"
            + "".join(
                "<td>" + difference(ab(k, "pan", group)["delta"], p) + "</td>"
                for k, p in [("render_fps", 3), ("present_p99_ms", 3), ("fb_changes_s", 2)]
            )
            + "</tr>"
        )
    if keep(effects, series="cross", contrast="CD"):
        trial = ab("render_fps", "pan", "cross", "CD")
        paired.append(
            f"<tr><th>With skip</th><td>{trial['blocks']}</td>"
            + "".join(
                "<td>" + difference(ab(k, "pan", "cross", "CD")["delta"], p) + "</td>"
                for k, p in [("render_fps", 3), ("present_p99_ms", 3), ("fb_changes_s", 2)]
            )
            + "</tr>"
        )
    contexts = {
        "HEADLINE": escape(headline),
        "SUB": escape(subtitle),
        "MECHANISM": escape(mechanism),
        "RESULT": escape(result),
        "BARS": block1 + block2 + block3,
        "COMPARISON": "".join(paired),
        "COUNT": ab("render_fps", "pan", "cross", "AB")["blocks"],
    }
    for k, v in contexts.items():
        template = template.replace("@@" + k + "@@", str(v))
    assert "@@" not in template
    return template


def summary_page():
    delta = ab("render_fps", "pan", "unflagged")
    flag = ab("render_fps", "pan", "cross", "BD")
    return card(
        "The VKD3D setting improved pacing on both builds",
        compact_card(),
        f"Experimental .41 averaged {difference(delta['delta'], 3)} rendered FPS versus .40 across seven default pairs. "
        f"With the option set, .41 gave up {fmt(-float(flag['delta']))} FPS and its p99 gap fell from "
        f"{val('B', 'present_p99_ms', 2, 'pan', 'cross')} to {val('D', 'present_p99_ms', 2, 'pan', 'cross')} ms.",
    )


def event_script():
    """Load these large numeric series separately so the main page can render first."""
    accepted = [
        stream(r)
        for r in rows
        if r["series"] in ("main", "cross", "opt", "mechanism") and r["segment"] in ("stable", "pan")
    ]
    lines = ["// Generated from docs/data/pacing by scripts/build_site.py."]
    for name, records in (("pacingEvents", accepted), ("pacingGpu", gpu_events())):
        encoded = [json.dumps(item, separators=(",", ":"), allow_nan=False) for item in records]
        lines.append(f"const {name} = [")
        lines.append(",\n".join(encoded))
        lines.append("];")
    return "\n".join(lines) + "\n"


def render(site, repo):
    """Compose the standalone report, preserving project-relative links."""
    h = (src / "pacing.html").read_text()
    context = dict(
        SITE=site,
        REPO=repo,
        CHOICES=choices(),
        PAIRS=rawpairs(),
        CARDS=cardset(),
        MAIN_TABLE=means_table(mainkeys),
        EXCLUSIONS=exclusions(),
        DELIVERY=delivery(),
        LOGS=logtable(),
        LOGTEXT=f"All {len(logs)} files are reviewed startup transcripts. Each file has 13 lines. Within each version all copies are identical after redaction. They record the initialized build and headless path. Timings and GPU activity come from separate instruments. Redaction replaced paths, timestamps and process and thread identifiers while preserving the messages and warnings. The labels “skip” and “debug” identify <code>skip_application_workarounds</code> and <code>debug_utils</code>. “No stagger” adds <code>no_staggered_submit</code>.",
        **complete(),
    )
    keys = set(re.findall(r"@@([A-Z_]+)@@", h))
    assert set(context) == keys, (set(context) - keys, keys - set(context))
    h = re.sub(r"@@([A-Z_]+)@@", lambda m: context[m[1]], h)
    assert "@@" not in h
    return h


def preview_ticks():
    """Return actual present offsets in milliseconds, including closely spaced calls."""
    start, stop = 1600, 1780
    for arm, title, color in (("B", "Default", "#69e7d0"), ("D", "With skip", "#ecaaff")):
        sample = get(rows, series="cross", arm=arm, block="1", segment="pan")
        presents = read(data / "runs" / sample["run"] / "pan" / "presents.csv")
        ticks = [
            int(item["t_ns"]) / 1e6 - start
            for item in presents
            if start * 1e6 <= int(item["t_ns"]) < stop * 1e6
        ]
        yield title, color, ticks, sample["run"]


def strip_svg():
    """GitHub preview based on exactly the two excerpts on the landing page."""
    chart = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="368" viewBox="0 0 1080 368" role="img" aria-labelledby="title desc">',
        '<title id="title">Spacing of Vulkan presents on DLSS Enabler 4.11.0.41</title>',
        '<desc id="desc">The first strip has tight bursts of calls. The skip setting spaces them more evenly over the same 180 milliseconds of a repeated camera pan.</desc>',
        '<rect width="1080" height="368" rx="18" fill="#0b1821"/>',
        '<g font-family="system-ui,sans-serif" fill="#e7f2f7">',
        '<text x="38" y="43" fill="#75e5cf" font-size="16" font-weight="650" letter-spacing="1.7">THE OUTER WORLDS 2   /   RADEON RX 9070 XT   /   1440p</text>',
        '<text x="38" y="89" font-size="32" font-weight="650">One tick per Vulkan present on experimental .41</text>',
    ]
    for j, (title, color, ticks, tag) in enumerate(preview_ticks()):
        y = 119 + j * 78
        chart.append(
            f'<text x="38" y="{y + 36}" font-size="21" fill="{color}" font-weight="620">{title}</text>'
        )
        chart.append(f'<rect x="174" y="{y}" width="864" height="58" fill="#142833" rx="5"/>')
        chart.append(f'<g stroke="{color}" stroke-width="3"><title>{tag} · {len(ticks)} calls</title>')
        for ms in ticks:
            x = 174 + ms * 4.8
            chart.append(f'<line x1="{x:.3f}" x2="{x:.3f}" y1="{y + 6}" y2="{y + 52}"/>')
        chart.append("</g>")
    for k in range(7):
        align = "start" if k == 0 else "end" if k == 6 else "middle"
        chart.append(
            f'<text font-size="16" fill="#aec4cf" x="{174 + 144 * k}" y="285" text-anchor="{align}">{1.6 + 0.03 * k:.2f} s</text>'
        )
    chart.extend(
        [
            '<text x="38" y="322" font-size="17" fill="#c2d3db">Block 1 · Two matched camera pans · Skip sets VKD3D_CONFIG=skip_application_workarounds</text>',
            '<text x="38" y="348" font-size="16" fill="#9cb0bb">Some ticks overlap. This trace measures the time between calls, upstream of the display.</text>',
            "</g></svg>",
        ]
    )
    return "\n".join(chart) + "\n"


def overview():
    """Show a fixed section of the first matched .41 pan with and without skip."""
    chart = []
    for title, color, ticks, tag in preview_ticks():
        lines = "".join(f'<line x1="{x:.3f}" x2="{x:.3f}" y1="1" y2="15"/>' for x in ticks)
        label = f"{title}, {len(ticks)} present calls in 180 milliseconds. Run {tag}."
        chart.append(
            f'<div class="event-strip"><b>{title}</b><svg viewBox="0 0 180 16" role="img" aria-label="{label}" stroke="{color}" stroke-width=".85">{lines}</svg></div>'
        )
    rate = ab("render_fps", "pan", "cross", "BD")
    gap = ab("present_p99_ms", "pan", "cross", "BD")
    changes = ab("fb_changes_s", "pan", "cross", "BD")
    direct = ab("render_fps", "pan", "unflagged")
    return f"""<section class="lead-study" aria-labelledby="pacing-head">
  <div>
    <p class="eyebrow">25 Dec &nbsp; / &nbsp; DLSS Enabler .40 vs experimental .41</p>
    <h2 id="pacing-head">More even pacing on both builds</h2>
    <p>The DLL change alone shifted rendered FPS by {difference(direct["delta"], 3)} across seven matched pans.
    Skipping VKD3D application workarounds shortened the p99 gap between presents on both builds.
    With .41 it fell from <strong>{fmt(gap["from_mean"])} to {fmt(gap["to_mean"])} ms</strong>.
    Rendering fell from {fmt(rate["from_mean"])} to {fmt(rate["to_mean"])} FPS.</p>
    <p class="muted">The framebuffer changed {fmt(changes["from_mean"])} times/s by default and {fmt(changes["to_mean"])} times/s with the option.
    This measures display activity. Visible FPS and latency remain unconfirmed.</p>
    <div class="archive-actions"><a href="pacing/">Read the study ↗</a><a href="pacing/summary.html">One-page chart ↗</a><a href="data/pacing/effects.csv" download>Paired results ↓</a></div>
  </div>
  <figure class="event-preview">
    <figcaption>Same build, different submission timing</figcaption>
    <p>Each tick marks one Vulkan present on .41. Close calls can overlap.</p>
    {"".join(chart)}
    <div class="time-axis"><span>1.60 s</span><span>1.69 s</span><span>1.78 s</span></div>
    <p>Block 1 · 180 ms of the same scripted pan in each launch. The reported averages use all four blocks.</p>
    <a href="pacing/#pacing">Inspect the two event streams →</a>
  </figure>
</section>"""
