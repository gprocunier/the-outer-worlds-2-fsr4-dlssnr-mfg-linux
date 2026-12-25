#!/usr/bin/env python3
"""Render the report and field guides without copying anything from a game installation."""

import argparse
import json
import re
import statistics as st
from html import escape
from pathlib import Path

import markdown

from enabler_logs import ARCHIVE, read_archive
from pacing import report as pacing
from replay import CANDIDATES, CONTROLS, rows

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPO = "https://github.com/gprocunier/the-outer-worlds-2-fsr4-dlssnr-mfg-linux"
SITE = "https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/"
GUIDES = {
    "BENCHMARK.md": (
        "benchmark",
        "Run your own benchmark",
        "Customize a portable prompt, establish a saved scene and compare builds in another game.",
    ),
    "ENABLER_LOGS.md": (
        "enabler-logs",
        "DLSS Enabler logs",
        "Inspect redacted startup logs by version, date and measurement.",
    ),
    "PACING.md": (
        "pacing",
        "Frame pacing · .40 vs .41",
        "Compare experimental .41 with .40, isolate a VKD3D setting and explore the GPU queues.",
    ),
    "TRUNK40.md": (
        "trunk-40",
        "4.11.0.40 benchmark",
        "Compare .40 with .26 in matched gameplay, GPU timings and Radeon memory use.",
    ),
    "TRUNK26.md": (
        "trunk-26",
        "4.11.0.26 benchmark",
        "Matched gameplay, interpolation timing, motion and delivery with the new build.",
    ),
    "ENABLER.md": (
        "enabler",
        "4.11.0.25 benchmark",
        "What changed with GhostBuster 3.7 and how the two builds compare.",
    ),
    "REPORT.md": ("report", "Technical report", "How the processing order and frame rates were verified."),
    "RUNBOOK.md": (
        "runbook",
        "Setup and rollback",
        "Stage private inputs, preview the changes and verify the install.",
    ),
    "DATA.md": ("data-guide", "Data and methods", "Download observations and reproduce the numbers."),
    "JOURNAL.md": ("journal", "Test journal", "Follow the seven controls and two pacing experiments."),
    "TROUBLESHOOTING.md": (
        "troubleshooting",
        "Troubleshooting",
        "Check misleading counters, missing modes and failed stages.",
    ),
    "ADAPTATION.md": (
        "adaptation",
        "Adaptation guide",
        "What carried over from Cyberpunk and what changed for UE5.",
    ),
    "THIRD_PARTY.md": ("sources", "Component references", "Upstream projects, file hashes and attribution."),
}
PAIRS = [
    (
        "4.11.0.40 · Neural rendering · F6",
        "rev40-off",
        "rev40-on",
        "NR off",
        "NR on",
        "F6 paused neural work and restored it at the same viewpoint. Compare the tank casing, the barrels and the deck vents. The small equipment display animates independently.",
    ),
    (
        ".26 vs .40 · Stationary view",
        "rev40-control",
        "rev40-before",
        "4.11.0.26",
        "4.11.0.40",
        "The first matched pair used the same save, Quality input and GhostBuster settings. The top-left counter belongs to the test overlay. Use the recorded timings to compare frame rates.",
    ),
    (
        ".26 vs .40 · End of camera pan",
        "rev40-pan26",
        "rev40-pan40",
        "4.11.0.26",
        "4.11.0.40",
        "Both builds received 380 relative inputs over 5.32 seconds. Small differences in the final view and animation phase are expected. A still cannot establish a change in ghosting.",
    ),
    (
        "4.11.0.40 · Before vs after FSR4",
        "rev40-before",
        "rev40-after",
        "Before FSR4",
        "After FSR4",
        "Compare the vents and distant edges. Processing before FSR4 used 1705 × 960. Processing after FSR4 used the 2560 × 1440 output.",
    ),
    (
        "4.11.0.40 · Ray-traced shadows",
        "rev40-before",
        "rev40-shadows",
        "Shadows off",
        "Shadows on",
        "Both scenes use hardware ray tracing. Only the shadow setting changes. Check the shadows beneath the machinery.",
    ),
    (
        "4.11.0.40 · Quality vs Native",
        "rev40-before",
        "rev40-native",
        "Quality",
        "Native",
        "Both outputs are 2560 × 1440. Native uses the full resolution for neural processing. Compare the railings and surface details.",
    ),
    (
        "4.11.0.40 · Dialogue · F6",
        "rev40-face-off",
        "rev40-dialogue",
        "NR off",
        "NR on",
        "Dialogue continues between captures. Compare the UI and texture detail with care because expression, lighting and pose can change.",
    ),
    (
        "4.11.0.26 · Neural rendering · F6",
        "rev26-off",
        "rev26-on",
        "NR off",
        "NR on",
        "F6 stopped and restored neural GPU work. Compare the deck vents, barrel ribs and tank. The equipment display animates independently.",
    ),
    (
        ".25 vs .26 · End of camera pan",
        "rev26-pan25",
        "rev26-pan26",
        "4.11.0.25",
        "4.11.0.26",
        "The same camera inputs ended here in two separate runs. Check the radar and health bar. Sampling can catch different animation and interpolation phases.",
    ),
    (
        ".25 vs .26 · Stationary view",
        "rev26-control",
        "rev26-before",
        "4.11.0.25",
        "4.11.0.26",
        "The game, settings and save matched. Both versions used GhostBuster 3.7. A still frame cannot establish a reduction in motion trails.",
    ),
    (
        "4.11.0.26 · Before vs after FSR4",
        "rev26-before",
        "rev26-after",
        "Before FSR4",
        "After FSR4",
        "Separate runs at FSR4 Quality. The effective neural resolution changed from 1705 × 960 to 2560 × 1440.",
    ),
    (
        "4.11.0.26 · Ray-traced shadows",
        "rev26-before",
        "rev26-shadows",
        "Shadows off",
        "Shadows on",
        "Compare the bases of the barrels and equipment. Hardware RT stayed on. The shadows pass doubled direct ray calls per render.",
    ),
    (
        "4.11.0.26 · Quality vs Native",
        "rev26-before",
        "rev26-native",
        "Quality",
        "Native",
        "The monitor output stayed at 2560 × 1440. Native ran the neural pass at full resolution.",
    ),
    (
        "4.11.0.26 · Dialogue · F6",
        "rev26-face-off",
        "rev26-dialogue",
        "NR off",
        "NR on",
        "Dialogue continued between captures. Look for changes in the face lighting and check the legibility of the choices.",
    ),
    (
        "4.11.0.26 · Reading NR Control",
        "rev26-status",
        "rev26-idle",
        "Running",
        "Idle present",
        "These two unpaused captures were taken with NR enabled throughout. The first shows 2.34 ms. The next capture shows no neural work on that present. Both report RenoDX before FSR4 at 1705 × 960.",
    ),
    (
        "4.11.0.25 · Neural rendering · F6",
        "trunk-off",
        "trunk-on",
        "NR off",
        "NR on",
        "Recorded on 4.11.0.25. Compare the deck vents, barrel ribs and the tank on the right. F6 stopped and restored the GPU work. The animated screen changes between captures.",
    ),
    (
        "4.9 · Neural rendering · F6",
        "nr-off",
        "nr-on",
        "NR off",
        "NR on",
        "Look at the barrel ribs, tank panels and deck vents. These are successive F6 captures. Animated elements can change between frames.",
    ),
    (
        "4.9 · Before vs after FSR4",
        "before-sr",
        "after-sr",
        "Before FSR4",
        "After FSR4",
        "The full-resolution pass emphasizes small scratches. These separate runs include timing overlays. Both use FSR4 Quality.",
    ),
    (
        "4.9 · Ray-traced shadows",
        "before-sr",
        "rt-shadows",
        "Shadows off",
        "Shadows on",
        "Compare shadow edges below the equipment and around the barrel bases. Both runs used hardware RT. Direct ray calls doubled with RT shadows.",
    ),
    (
        "4.9 · Quality vs Native",
        "before-sr",
        "full-size",
        "Quality",
        "Native",
        "Both outputs are 2560 × 1440. Native used full-resolution neural processing and a 1× reconstruction scale.",
    ),
    (
        "4.9 · Dialogue · F6",
        "face-off",
        "face-on",
        "NR off",
        "NR on",
        "The actor moved between F6 captures. Skin detail and lighting changed. Use these frames for visual inspection only.",
    ),
]
PROOF = [
    (
        "rev40-host",
        "FSR 4.1.2 and 3× MFG",
        "The active OptiScaler host reports FP8, Enabler 4.11.0.40 and static 3×",
    ),
    ("rev40-flags", "GhostBuster 3.7", "The active flags show antighosting and Ignore UI texture"),
    (
        "rev40-status",
        "Before FSR4 at 1705 × 960",
        "NR Control shows one optimized FP8 pass at internal resolution",
    ),
    ("rev40-diagnostics", "Neural execution", "Diagnostics showing completed evaluations during gameplay"),
    ("rev40-dialogue", "Dialogue and HUD", "Dialogue and options on the Incognito with NR enabled"),
    ("rev40-reload", "Return to the ship", "Gameplay resumed after loading the copied save"),
]
TRUNK26_PROOF = [
    (
        "rev26-host",
        "FSR 4.1.2 and 3× MFG",
        "The active OptiScaler host reports FP8, Enabler 4.11.0.26 and static 3×",
    ),
    ("rev26-flags", "GhostBuster 3.7", "The active flags show antighosting and Ignore UI texture"),
    (
        "rev26-status",
        "Before FSR4 at 1705 × 960",
        "NR Control shows one optimized FP8 pass at internal resolution",
    ),
    ("rev26-diagnostics", "Neural execution", "Diagnostics showing completed evaluations during gameplay"),
    ("rev26-dialogue", "Dialogue and HUD", "Dialogue and options on the Incognito with NR enabled"),
    ("rev26-reload", "Return to the ship", "Gameplay resumed after loading the copied save"),
]
PREVIOUS_PROOF = [
    (
        "trunk-host",
        "FSR 4.1.2 and 3× MFG",
        "OptiScaler reports FP8, static 3× generation and Enabler 4.11.0.25",
    ),
    (
        "trunk-flags",
        "GhostBuster 3.7",
        "Active dispatch flags show antighosting and Ignore UI texture checked",
    ),
    (
        "trunk-status",
        "Before FSR4 at 1705 × 960",
        "NR Status reports one optimized FP8 pass and 2.34 ms total GPU time",
    ),
    (
        "trunk-diagnostics",
        "Neural execution",
        "Diagnostics counts 5,791 completed evaluations in 5,799 enabled calls",
    ),
    (
        "trunk-dialogue",
        "Dialogue and HUD",
        "Dialogue choices remained legible during the F6 test on the Incognito",
    ),
    ("trunk-reload", "Return to the ship", "First-person view after loading the copied save from dialogue"),
]
ARCHIVE_PROOF = [
    ("optiscaler", "FSR 4.1.2 and static 3×", "OptiScaler reports FP8, 1705 × 960 input and Enabler ON 3×"),
    ("control", "Optimized FP8 network", "NR Control shows RenoDX at Quality before the upscaler"),
    ("diagnostics", "Inference history", "NR Diagnostics shows 7,379 of 7,387 enabled evaluations ran"),
    ("placement", "Effective placement", "NR Status at internal resolution with a single pass"),
    (
        "graphics",
        "Game input and motion blur",
        "Graphics settings at 2560 × 1440, Quality and zero motion blur",
    ),
    ("very-high", "Very High and hardware RT", "Very High preset with ray tracing on and RT shadows off"),
    ("watermark", "FSR4 control run", "AMD watermark on the independent Quality run"),
    ("reload", "Save reload", "First-person view after reloading the save from dialogue"),
    ("relaunch-control", "Second launch", "OptiScaler panel in the repeat installed launch"),
]


def page(title, desc, body, slug=""):
    up = "../" if slug else "./"
    links = (
        [
            ("pacing/", "Pacing study"),
            ("#compare", "Compare"),
            ("#matrix", "Results"),
            ("#pacing", "Timing"),
            ("#proof", "Evidence"),
            ("enabler-logs/", "Logs"),
            ("runbook/", "Runbook"),
        ]
        if not slug
        else [
            ("", "Overview"),
            ("pacing/", "Pacing study"),
            ("benchmark/", "Benchmark"),
            ("enabler-logs/", "Logs"),
            ("runbook/", "Runbook"),
            ("data-guide/", "Data"),
            ("#reading", "All guides"),
        ]
    )
    nav = "".join(
        f'<a href="{up + path if path != "#reading" else path}">{label}</a>' for path, label in links
    )
    script = '<script defer src="assets/report.js"></script>' if not slug else ""
    if slug == "benchmark":
        script = '<script defer src="../assets/benchmark.js"></script>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#09131a">
<meta name="description" content="{escape(desc)}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:image" content="{SITE}thumbs/rev40-on.webp">
<meta property="og:type" content="article">
<link rel="canonical" href="{SITE}{slug + "/" if slug else ""}">
<link rel="icon" href="{up}assets/mark.svg" type="image/svg+xml">
<title>{escape(title)}</title>
<link rel="stylesheet" href="{up}assets/site.css">
{script}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<nav aria-label="Report navigation"><div class="wrap top">
<a class="brand" href="{up}"><img src="{up}assets/mark.svg" alt="" width="30" height="30"> Linux graphics</a>
<div class="links">{nav}</div>
<a class="repo" href="{REPO}">GitHub <span aria-hidden="true">↗</span></a>
</div></nav>
{body}
<footer class="wrap">
<div><a href="{REPO}">gprocunier / GitHub</a><a href="{up}sources/">Third-party notes</a><a href="{up}data-guide/">Data guide</a><a href="#top">Back to top ↑</a></div>
<p>The Outer Worlds 2 © Microsoft Corporation. This independent Linux graphics report was created under Microsoft's <a href="https://www.xbox.com/en-US/developers/rules">Game Content Usage Rules</a> using assets from The Outer Worlds 2. Microsoft does not endorse this report and has no affiliation with it.</p>
</footer>
</body>
</html>
""".replace("<body>", '<body id="top">')


def guide_links(up=""):
    return "".join(
        f'<a href="{up}{slug}/"><strong>{label} <span aria-hidden="true">↗</span></strong>'
        f"<span>{escape(description)}</span></a>"
        for slug, label, description in GUIDES.values()
    )


def destination(link):
    if link in GUIDES:
        return "../" + GUIDES[link][0] + "/"
    if link.startswith("docs/"):
        return "../" + link[5:]
    if link.startswith(("scripts/", "config/", "src/")):
        return REPO + "/blob/main/" + link
    if link.startswith(SITE):
        return "../" + link[len(SITE) :]
    return link


def prompt_text():
    source = (ROOT / "BENCHMARK.md").read_text()
    start, end = "<!-- PROMPT START -->", "<!-- PROMPT END -->"
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError("Missing or duplicated prompt delimiters")
    return source.split(start)[1].split(end)[0].strip() + "\n"


def archive_table(version, records):
    selected = [r for r in records if r["version"] == version]
    examples = []
    lines = []
    for r in selected:
        path = "docs/data/enabler-logs/" + r["path"]
        date = r["date_utc"]
        identity = f"{version}-{date}-{r['run']}"
        signal = "Missing INI" if r["ini_signal"] == "missing" else "Hybrid"
        if r["run"] in {
            "installed",
            "trunk",
            "latency",
            "t40-trunk",
            "t40-latency",
            "t40-control",
            "ax-cross-41-base-14",
            "ax-cross-41-skip-13",
            "ax-cross-40-skip-12",
        }:
            name = "installed run" if signal == "Missing INI" else "latency request"
            if r["run"] == "t40-trunk":
                name = "overlay-off .40"
            elif r["run"] == "t40-control":
                name = ".26 control"
            elif r["run"].startswith("ax-cross-"):
                name = "25 Dec · " + r["label"]
            payload = (ARCHIVE / r["path"]).read_text()
            examples.append(
                f'<details class="log-sample"><summary>Read the {name} log · {signal}</summary>'
                f'<pre tabindex="0">{escape(payload)}</pre></details>'
            )
        href = f'<a href="docs/data/{r["dataset"]}">{escape(r["key"])}</a>' if r["dataset"] else "Excluded"
        lines.append(
            f'<tr><td>{date[-2:]} Dec</td><th scope="row"><a href="{path}" '
            f'download="{identity}-dlss-enabler.log" aria-label="Download {identity} log">'
            f"{escape(r['run'])} ↓</a></th><td>{r['kind'].title()} · {escape(r['label'])}"
            f"<br><small>Flags {escape(r['dispatch_flags'])}</small></td>"
            f"<td>{signal}</td><td>{href}</td></tr>"
        )
    return (
        "".join(examples)
        + f'<div class="scroll log-gallery" tabindex="0" role="region" aria-label="{version} launch records">'
        + f'<table><caption class="sr">All {len(lines)} launches with {version} in December 2026</caption>'
        + '<thead><tr><th scope="col">UTC</th><th scope="col">Log by run</th><th scope="col">Test</th>'
        + '<th scope="col">Startup</th><th scope="col">Data key</th></tr></thead><tbody>'
        + "".join(lines)
        + "</tbody></table></div>"
    )


def article(filename):
    slug, label, description = GUIDES[filename]
    heading, content = (ROOT / filename).read_text().split("\n", 1)
    title = heading.removeprefix("# ")
    if slug == "benchmark":
        # The editor and the plain-text download must always carry the same complete instructions.
        content = "<!-- BUILDER -->\n\n" + prompt_text().split("\n", 1)[1]
    converter = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"])
    markup = converter.convert(content)
    markup = re.sub(r'\b(href|src)="([^"]+)"', lambda m: f'{m[1]}="{escape(destination(m[2]))}"', markup)
    markup = markup.replace(
        "<table>", '<div class="scroll" tabindex="0" role="region" aria-label="Scrollable table"><table>'
    ).replace("</table>", "</table></div>")
    if slug == "benchmark":
        editor = (ROOT / "src/benchmark.html").read_text().replace("@@PROMPT@@", escape(prompt_text()))
        markup = markup.replace("<!-- BUILDER -->", editor)
    if slug == "enabler-logs":
        records = read_archive()
        for version in sorted({r["version"] for r in records}):
            tag = f"<!-- LOGS {version} -->"
            if markup.count(tag) != 1:
                raise ValueError("Missing log group " + version)
            markup = markup.replace(tag, archive_table(version, records))
        markup = re.sub(r'href="docs/data/', 'href="../data/', markup)
    body = f"""<main id="main" class="wrap reading">
<article><p class="eyebrow"><a href="../">The Outer Worlds 2</a> &nbsp; / &nbsp; {label}</p>
<h1>{escape(title)}</h1>
{markup}
</article>
<aside class="toc"><h2>On this page</h2>{converter.toc}<a href="{REPO}/blob/main/{filename}">Read on GitHub ↗</a></aside>
<section id="reading"><h2>Project guides</h2><div class="guides">{guide_links("../")}</div></section>
</main>"""
    return page(label + " · The Outer Worlds 2 on Linux", description, body, slug)


def num(row, key):
    if not row[key]:
        return "—"
    places = 3 if key in ("ratio", "nr_gpu_ms") else 2
    return f"{float(row[key]):.{places}f}"


CURRENT_CAPTURES = {
    "baseline": "original",
    "quality": "watermark",
    "nr": "neural",
    "mfg": "generator",
    "full": "before",
    "shadows": "shadows",
    "native": "native",
    "post": "after",
    "control": "control",
    "trunk": "host",
}


LATEST_CAPTURES = {
    **CURRENT_CAPTURES,
    "repeat": "repeat",
    "fourth": "host",
    "trunk": "status",
}


def table(records, segment=False, archived=False, current=False, latest=False):
    fields = [
        "render_fps",
        "presents_per_s",
        "ratio",
        "display_fb_changes_per_s",
        "nr_gpu_ms",
        "peak_device_GiB",
        "present_p50_ms",
        "present_p95_ms",
        "present_p99_ms",
    ]
    if segment:
        fields = ["seconds", "render_fps", "presents_per_s", "display_fb_changes_per_s", "nr_gpu_ms"]
    names = {
        "pan": "Camera pan",
        "traverse": "Walk through the door",
        "npc": "Dialogue",
        "reloaded": "Save reload",
    }
    day = "2026-12-19" if archived else "2026-12-24" if current or latest else "2026-12-22"
    markup = []
    for row in records:
        picked = (
            ' class="picked"' if row["run"] == ("installed" if archived else "trunk") and not segment else ""
        )
        label = names[row["segment"]] if segment else escape(row["case"])
        if archived and not segment:
            label = f'<a href="images/{row["run"]}.webp">{label}</a>'
        if latest and not segment and (capture := LATEST_CAPTURES.get(row["run"])):
            label = f'<a href="images/rev40-{capture}.webp">{label}</a>'
        if current and (capture := CURRENT_CAPTURES.get(row["run"])):
            label = f'<a href="images/rev26-{capture}.webp">{label}</a>'
        if not segment and row["frame_generation"].startswith("Artur "):
            version = row["frame_generation"].removeprefix("Artur ")
            run = ("t40-" if latest else "") + row["run"]
            path = f"data/enabler-logs/{version}/{day}/{run}/dlss-enabler.log"
            name = f"{version}-{day}-{run}-dlss-enabler.log"
            label += (
                f' <a class="log-ref" href="{path}" download="{name}" aria-label="Download {name}">log ↓</a>'
            )
        cells = "".join(f"<td>{num(row, k)}</td>" for k in fields)
        markup.append(f'<tr{picked}><th scope="row">{label}</th>{cells}</tr>')
    return "\n".join(markup)


def timing(row, prefix="", *, trace=None):
    key = row["run"]
    series = [[], [], [], []]
    last = None
    for name in ("presents", "neural", "display"):
        for r in rows(prefix + name):
            if r["sample"] != key + ".stable":
                continue
            t = int(r["t_ns"]) - 10_000_000_000
            if name == "presents":
                changed = r["tlas"] != last
                last = r["tlas"]
            if not 0 <= t < 300_000_000:
                continue
            if name == "presents":
                series[2].append(t)
                if changed:
                    series[0].append(t)
            elif name == "neural":
                series[1].append(t)
            elif int(r["changed"]):
                series[3].append(t)
    summary = f"{num(row, 'render_fps')} rendered FPS · {num(row, 'presents_per_s')} presents/s · {num(row, 'display_fb_changes_per_s')} framebuffer changes/s over 30 seconds"
    if row.get("nr_interval_p50_ms"):
        summary += (
            f" · Between neural passes (p50 / p99) {float(row['nr_interval_p50_ms']):.2f}"
            f" / {float(row['nr_interval_p99_ms']):.2f} ms"
        )
    trace = trace or key
    hidden = "" if trace == "trunk" else " hidden"
    parts = [
        f'<div data-trace="{trace}" data-summary="{summary}"{hidden}>',
        f'<svg viewBox="0 0 1100 230" role="img" aria-label="{escape(row["case"])} timing over 300 milliseconds">',
    ]
    for ms in range(0, 301, 50):
        x = 155 + ms * 3
        parts.append(
            f'<path d="M{x},10v180" stroke="#30414d"/><text x="{x}" y="218" text-anchor="middle">{ms} ms</text>'
        )
    for i, (label, color) in enumerate(
        zip(
            ("RT batches", "NR queries", "Presents", "DP-2 changes"),
            ("#5ee3c4", "#d1abff", "#92c5ff", "#fac879"),
        )
    ):
        y = 33 + i * 45
        parts.append(f'<text x="0" y="{y + 5}" fill="{color}">{label}</text>')
        for t in series[i]:
            parts.append(
                f'<path d="M{155 + 3 * t / 1e6:.2f},{y - 12}v24" stroke="{color}" stroke-width="2.5"/>'
            )
    return "".join(parts) + "</svg></div>", summary


def comparison_charts(current):
    """Keep the same trials behind the GPU and gameplay views of the update."""
    timed = json.loads((DOCS / "data/trunk40/dispatch.json").read_text())
    pans = {row["run"]: row for row in rows("trunk40/segments") if row["segment"] == "pan"}
    headings = ("Stationary", "Alternating pan", "Continuous turn")
    groups = (CONTROLS, CANDIDATES)

    def timings(key):
        for phase in ("stationary", "pan", "turn"):
            values = []
            for build in ("26", "40"):
                runs = [v["segments"][phase][key][0] for v in timed.values() if v["build"] == build]
                if len(runs) != 2:
                    raise ValueError(f"Expected two isolated GPU runs for .{build}")
                values.append(st.mean(runs) / 1e6)
            yield values

    def matched(key):
        for source in (current, pans):
            yield [st.mean(float(source[run][key]) for run in group) for group in groups]

    changes = {(r["profile"], r["segment"], r["metric"]): r for r in rows("trunk40/comparison")}

    def amounts(profile, segment, metric):
        row = changes[profile, segment, metric]
        return [float(row["mean_26"]), float(row["mean_40"])]

    views = [
        ("render", "Rendering", "Rendered frames per second", list(matched("render_fps")), 80, "FPS"),
        (
            "memory",
            "VRAM",
            "Resident game buffers and peak adapter use · lower is better",
            [
                amounts("overlay_off", "stable", "client_median_GiB"),
                amounts("overlay_off", "pan", "client_median_GiB"),
                amounts("instrumented", "stable", "peak_device_GiB"),
            ],
            10.5,
            "GiB",
        ),
        (
            "interpolation",
            "Interpolation",
            "GPU time for two frames · lower is better",
            list(timings("combined")),
            1.1,
            "ms",
        ),
        (
            "optical",
            "Optical flow",
            "GPU time for 21 dispatches · lower is better",
            list(timings("flow")),
            0.15,
            "ms",
        ),
        (
            "delivery",
            "Display",
            "DP-2 framebuffer changes per second",
            list(matched("display_fb_changes_per_s")),
            80,
            "/s",
        ),
    ]
    controls, panels = [], []
    for key, name, title, values, peak, unit in views:
        checked = " checked" if key == "render" else ""
        controls.append(
            f'<input class="sr" type="radio" name="metric" id="metric-{key}" aria-controls="plot-{key}"{checked}>'
            f'<label for="metric-{key}">{name}</label>'
        )
        parts = [f'<div class="plot" id="plot-{key}"><p>{title}</p>']
        captions = (
            ("Game client · stationary", "Game client · pan", "Whole card · stationary")
            if key == "memory"
            else headings
        )
        for caption, pair in zip(captions, values):
            delta = 100 * (pair[1] / pair[0] - 1)
            parts.append(f"<strong>{caption} · {delta:+.2f}%</strong>")
            for label, value in zip((".26", ".40"), pair, strict=True):
                if not 0 < value <= peak:
                    raise ValueError("Bar is outside chart range")
                shown = (
                    f"{value:.5f} ms" if unit == "ms" else f"{value:.2f}{' ' if unit != '/s' else ''}{unit}"
                )
                parts.append(
                    f'<div class="measure"><span>{label}</span><i aria-hidden="true" style="width:{100 * value / peak:.2f}%"></i><span>{shown}</span></div>'
                )
        panels.append("".join(parts) + "</div>")
    return "".join(controls + panels), changes


def homepage():
    original = list(rows("matrix"))
    prior = list(rows("enabler/matrix"))
    december26 = list(rows("trunk26/matrix"))
    records = list(rows("trunk40/matrix"))
    current = {r["run"]: r for r in records}
    selected = current["trunk"]
    traces = {
        key: timing(current[key], "trunk40/")
        for key in ("trunk", "control", "standard", "full", "nr", "quality", "shadows", "native", "post")
    }
    traces["rev26"] = timing(next(r for r in december26 if r["run"] == "trunk"), "trunk26/", trace="rev26")
    traces["dec22"] = timing(next(r for r in prior if r["run"] == "trunk"), "enabler/", trace="dec22")
    traces.update({r["run"]: timing(r) for r in original if r["run"] in ("installed", "cap", "sync")})
    options = []
    for i, (title, a, b, left, right, note) in enumerate(PAIRS):
        options.append(
            f'<option value="{i}" data-a="{a}" data-b="{b}" data-left="{escape(left)}" data-right="{escape(right)}" data-note="{escape(note)}">{escape(title)}</option>'
        )
    pairs = "".join(
        f'<p>{escape(name)} · <a href="images/{a}.webp">{left}</a> / <a href="images/{b}.webp">{right}</a></p>'
        for name, a, b, left, right, _ in PAIRS
    )

    def gallery(entries):
        return "".join(
            f'<a href="images/{src}.webp"><img loading="lazy" src="thumbs/{src}.webp" width="720" height="405" alt="{escape(alt)}"><span>{label} ↗</span></a>'
            for src, label, alt in entries
        )

    content = (ROOT / "src/site.html").read_text()
    chart, changes = comparison_charts(current)

    def pair(profile, segment, metric):
        r = changes[profile, segment, metric]
        return float(r["mean_26"]), float(r["mean_40"])

    still_a, still_b = pair("instrumented", "stable", "render_fps")
    pan_a, pan_b = pair("instrumented", "pan", "render_fps")
    peak_a, peak_b = pair("instrumented", "stable", "peak_device_GiB")
    fb_a, fb_b = pair("instrumented", "pan", "display_fb_changes_per_s")
    client_a, client_b = pair("overlay_off", "stable", "client_median_GiB")
    gpu = json.loads((DOCS / "data/trunk40/dispatch.json").read_text())
    fi_a, fi_b = [
        st.mean(r["segments"]["pan"]["combined"][0] for r in gpu.values() if r["build"] == v) / 1e6
        for v in ("26", "40")
    ]
    proof = json.loads((DOCS / "data/trunk40/probes.json").read_text())["gb40"]["motion"]
    blocks = {
        "PACING": pacing.overview(),
        "COMPARISON": chart,
        "MATCHED": (
            f"Across four pairs of launches, .40 used <strong>{peak_a - peak_b:.2f} GiB less peak VRAM</strong> "
            f"at rest. Rendering rose from {still_a:.2f} to {still_b:.2f} FPS "
            f"({100 * (still_b / still_a - 1):+.2f}%). During the 5.32-second pan it rose from {pan_a:.2f} "
            f"to {pan_b:.2f} FPS ({100 * (pan_b / pan_a - 1):+.2f}%). Framebuffer changes in motion "
            f"were nearly identical at {fb_a:.2f} and {fb_b:.2f} per second."
        ),
        "GPU_RESULT": (
            f"With the overlay off, the game’s resident VRAM went from <strong>{client_a:.2f} to "
            f"{client_b:.2f} GiB</strong> at rest. A separate GPU test timed the two interpolation passes "
            f"at {fi_a:.3f} ms on .26 and {fi_b:.3f} ms on .40 during the pan."
        ),
        "STRIPS": str(proof["unique_sha256"]),
        "STRIP_RAYS": str(proof["trace_rays_calls"]),
        "STRIP_NR": str(proof["nr_evaluations"]),
        "TRUNK26_MATRIX": table(december26, current=True),
        "TRUNK26_PROOF": gallery(TRUNK26_PROOF),
        "BASE": num(selected, "render_fps"),
        "RATIO": num(selected, "ratio"),
        "COST": f"{float(selected['nr_gpu_ms']):.2f}",
        "FB": num(selected, "display_fb_changes_per_s"),
        "SUBMIT": num(selected, "presents_per_s"),
        "OPTIONS": "".join(options),
        "NOTE": escape(PAIRS[0][-1]),
        "PAIR_LINKS": pairs,
        "MATRIX": table(records, latest=True),
        "TIMELINES": "".join(item[0] for item in traces.values()),
        "PACE_INITIAL": traces["trunk"][1],
        "PROOF": gallery(PROOF),
        "PREVIOUS_PROOF": gallery(PREVIOUS_PROOF),
        "PREVIOUS_MATRIX": table(prior),
        "ORIGINAL_PROOF": gallery(ARCHIVE_PROOF),
        "ORIGINAL_MATRIX": table(original, archived=True),
        "NR_COUNT": f"{int(selected['nr_evals']):,}",
        "PRE_MS": num(current["full"], "nr_gpu_ms"),
        "POST_MS": num(current["post"], "nr_gpu_ms"),
        "POST_FPS": num(current["post"], "render_fps"),
        "NATIVE_FPS": num(current["native"], "render_fps"),
        "SHADOWS_FPS": num(current["shadows"], "render_fps"),
        "SEGMENTS": table([r for r in rows("trunk40/segments") if r["run"] == "trunk"], True),
        "GUIDES": guide_links(),
    }
    for key, markup in blocks.items():
        content = content.replace("@@" + key + "@@", markup)
    if "@@" in content:
        raise ValueError("Unexpanded page token")
    return page(
        "The Outer Worlds 2 on Linux · FSR4, DLSS 5 NR and 3× MFG",
        "Compare experimental DLSS Enabler .41 with .40 and explore 1440p frame pacing, neural rendering and GPU traces on the RX 9070 XT.",
        content,
    )


def output():
    yield DOCS / "index.html", homepage()
    for name, (slug, _, _) in GUIDES.items():
        if name == "PACING.md":
            yield DOCS / slug / "index.html", pacing.render(SITE, REPO)
            yield DOCS / slug / "summary.html", pacing.summary_page()
        else:
            yield DOCS / slug / "index.html", article(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = [
        *output(),
        (DOCS / "benchmark/prompt.txt", prompt_text()),
        (DOCS / "assets/pacing-events.js", pacing.event_script()),
        (DOCS / "assets/pacing-strip.svg", pacing.strip_svg()),
    ]
    for path, body in files:
        if args.check:
            if not path.is_file() or path.read_text() != body:
                raise SystemExit(f"Regenerate {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body)
    print(
        "Checked" if args.check else "Built",
        len(GUIDES) + 2,
        "pages, event timelines and the portable prompt",
    )


if __name__ == "__main__":
    main()
