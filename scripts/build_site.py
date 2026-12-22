#!/usr/bin/env python3
"""Render the report and field guides without copying anything from a game installation."""

import argparse
import json
import re
from html import escape
from pathlib import Path

import markdown

from replay import rows

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPO = "https://github.com/gprocunier/the-outer-worlds-2-fsr4-dlssnr-mfg-linux"
SITE = "https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/"
GUIDES = {
    "ENABLER.md": (
        "enabler",
        "DLSS Enabler 4.11",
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
        "4.11 · Neural rendering · F6",
        "trunk-off",
        "trunk-on",
        "NR off",
        "NR on",
        "Recorded on 4.11. Compare the deck vents, barrel ribs and the tank on the right. F6 stopped and restored the GPU work. The animated screen changes between captures.",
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
        "Before vs after FSR4",
        "before-sr",
        "after-sr",
        "Before FSR4",
        "After FSR4",
        "The full-resolution pass emphasizes small scratches. These separate runs include timing overlays. Both use FSR4 Quality.",
    ),
    (
        "Ray-traced shadows",
        "before-sr",
        "rt-shadows",
        "Shadows off",
        "Shadows on",
        "Compare shadow edges below the equipment and around the barrel bases. Both runs used hardware RT. Direct ray calls doubled with RT shadows.",
    ),
    (
        "Quality vs Native",
        "before-sr",
        "full-size",
        "Quality",
        "Native",
        "Both outputs are 2560 × 1440. Native used full-resolution neural processing and a 1× reconstruction scale.",
    ),
    (
        "Dialogue · F6",
        "face-off",
        "face-on",
        "NR off",
        "NR on",
        "The actor moved between F6 captures. Skin detail and lighting changed. Use these frames for visual inspection only.",
    ),
]
PROOF = [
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
            ("#compare", "Compare"),
            ("#matrix", "Results"),
            ("#pacing", "Timing"),
            ("#proof", "Evidence"),
            ("runbook/", "Runbook"),
        ]
        if not slug
        else [
            ("", "Overview"),
            ("report/", "Report"),
            ("runbook/", "Runbook"),
            ("data-guide/", "Data"),
            ("#reading", "All guides"),
        ]
    )
    nav = "".join(
        f'<a href="{up + path if path != "#reading" else path}">{label}</a>' for path, label in links
    )
    script = '<script defer src="assets/report.js"></script>' if not slug else ""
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
<meta property="og:image" content="{SITE}thumbs/nr-on.webp">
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


def article(filename):
    slug, label, description = GUIDES[filename]
    heading, content = (ROOT / filename).read_text().split("\n", 1)
    title = heading.removeprefix("# ")
    converter = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"])
    markup = converter.convert(content)
    markup = re.sub(r'href="([^"]+)"', lambda m: f'href="{escape(destination(m[1]))}"', markup)
    markup = markup.replace(
        "<table>", '<div class="scroll" tabindex="0" role="region" aria-label="Scrollable table"><table>'
    ).replace("</table>", "</table></div>")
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


def table(records, segment=False, archived=False):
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
    markup = []
    for row in records:
        picked = (
            ' class="picked"' if row["run"] == ("installed" if archived else "trunk") and not segment else ""
        )
        label = names[row["segment"]] if segment else escape(row["case"])
        if archived and not segment:
            label = f'<a href="images/{row["run"]}.webp">{label}</a>'
        cells = "".join(f"<td>{num(row, k)}</td>" for k in fields)
        markup.append(f'<tr{picked}><th scope="row">{label}</th>{cells}</tr>')
    return "\n".join(markup)


def timing(row, prefix=""):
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
    hidden = "" if key == "trunk" else " hidden"
    parts = [
        f'<div data-trace="{key}" data-summary="{summary}"{hidden}>',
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


def flow_chart():
    measured = json.loads((DOCS / "data/enabler/flow.json").read_text())["versions"]
    parts = []
    for key, caption in (
        ("stationary", "Stationary"),
        ("pan", "Alternating pan"),
        ("turn", "Continuous turn"),
    ):
        parts.append(f"<strong>{caption}</strong>")
        for version, label in (("4.9.0.15", "4.9"), ("4.11.0.25", "4.11")):
            ms = measured[version][key][1] / 1e6
            parts.append(
                f'<div><span>{label}</span><i aria-hidden="true" style="width:{100 * ms / 0.2:.2f}%"></i><span>{ms:.3f} ms</span></div>'
            )
    return "".join(parts)


def homepage():
    original = list(rows("matrix"))
    records = list(rows("enabler/matrix"))
    current = {r["run"]: r for r in records}
    selected = current["trunk"]
    traces = {key: timing(current[key], "enabler/") for key in ("trunk", "legacy", "standard", "full")}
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
    blocks = {
        "OPTICAL": flow_chart(),
        "BASE": num(selected, "render_fps"),
        "RATIO": num(selected, "ratio"),
        "COST": f"{float(selected['nr_gpu_ms']):.2f}",
        "FB": num(selected, "display_fb_changes_per_s"),
        "SUBMIT": num(selected, "presents_per_s"),
        "OPTIONS": "".join(options),
        "NOTE": escape(PAIRS[0][-1]),
        "PAIR_LINKS": pairs,
        "MATRIX": table(records),
        "TIMELINES": "".join(item[0] for item in traces.values()),
        "PACE_INITIAL": traces["trunk"][1],
        "PROOF": gallery(PROOF),
        "ORIGINAL_PROOF": gallery(ARCHIVE_PROOF),
        "ORIGINAL_MATRIX": table(original, archived=True),
        "NR_COUNT": f"{int(selected['nr_evals']):,}",
        "PRE_MS": num(current["full"], "nr_gpu_ms"),
        "POST_MS": num(current["post"], "nr_gpu_ms"),
        "POST_FPS": num(current["post"], "render_fps"),
        "NATIVE_FPS": num(current["native"], "render_fps"),
        "SHADOWS_FPS": num(current["shadows"], "render_fps"),
        "SEGMENTS": table([r for r in rows("enabler/segments") if r["run"] == "trunk"], True),
        "GUIDES": guide_links(),
    }
    for key, markup in blocks.items():
        content = content.replace("@@" + key + "@@", markup)
    if "@@" in content:
        raise ValueError("Unexpanded page token")
    return page(
        "The Outer Worlds 2 on Linux · FSR4, DLSS 5 NR and 3× MFG",
        "Compare gameplay captures, rendering rates, GPU timings and presentation on a Radeon RX 9070 XT at 1440p.",
        content,
    )


def output():
    yield DOCS / "index.html", homepage()
    for name, (slug, _, _) in GUIDES.items():
        yield DOCS / slug / "index.html", article(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, body in output():
        if args.check:
            if not path.is_file() or path.read_text() != body:
                raise SystemExit(f"Regenerate {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body)
    print("Checked" if args.check else "Built", len(GUIDES) + 1, "pages")


if __name__ == "__main__":
    main()
