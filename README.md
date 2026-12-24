# The Outer Worlds 2 on Linux · FSR4, neural rendering and 3× MFG

[**Open the interactive report**](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/) · [Setup and rollback](RUNBOOK.md) · [4.11.0.26 benchmark](TRUNK26.md) · [Matrix CSV](docs/data/trunk26/matrix.csv)

[**Run this benchmark in another game**](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/benchmark/) · [Copy-ready TXT](docs/benchmark/prompt.txt) · [DLSS Enabler logs by version](ENABLER_LOGS.md) · [Log index CSV](docs/data/enabler-logs/index.csv)

Can an RX 9070 XT run DLSS 5 Neural Rendering through DLSSNR-AMD, reconstruct with FSR 4.1.2 Quality and generate two intermediate frames at the same time? **Yes, in this 1440p gameplay test.** The three stages ran together with hardware ray tracing on Fedora 45 and GE-Proton. Side Effects Guaranteed was installed and its content mounted. The test scene was aboard the Incognito.

**24 December 2026 UTC** · [DLSS Enabler 4.11.0.26 TRUNK](TRUNK26.md) passed two launches with the installed game. In matched camera pans, interpolation for two generated frames took **21.3% less GPU time** than on .25. That saved 0.21 ms. The pan measured 66.09 and 66.87 rendered FPS, a **1.17% difference**. The [same input sequence](docs/data/route-legs.csv) also finished 1.07% sooner on .26, so this comparison cannot isolate a gameplay speedup. Stationary FPS changed by 0.18%. The camera response tests showed no consistent improvement.

| Installed 4.11.0.26 profile · 30 seconds | Result | Observation |
| --- | ---: | --- |
| Base rendering | **68.92 FPS** | Two top-level acceleration structure builds per render in the no-FG control |
| Neural rendering | **2.341 ms** | Median GPU time including routing, 2,069 timed evaluations |
| Frame generation | **3.001×** | 6,204 present intervals over 2,067 inferred renders |
| Vulkan presentation | **206.87/s** | Successful present calls |
| Display-side estimate | **69.97 changes/s** | Primary framebuffer ID transitions across 4,318 vblanks at 143.91 Hz |
| Peak VRAM | **9.24 GiB** | Whole adapter, sampled four times per second |

> [!IMPORTANT]
> **120–144 visible FPS remains unconfirmed.** Presents arrived in bursts. A separate camera pan showed real intermediate motion before compositing, while the output refreshed at 143.91 Hz. Framebuffer changes are a proxy for display activity. No optical measurement was made.

[![OptiScaler showing FSR 4.1.2, active FP8 and 3× generation](docs/thumbs/rev26-host.webp)](docs/images/rev26-host.webp)

## What ran

1. Unreal Engine 5 rendered at Very High with hardware RT enabled, ray-traced shadows off and motion blur at zero.
2. DLSSNR-AMD v0.1.1-alpha-hotfix ran one RenoDX pass using `CC_SMALL_FP8_OPTIMIZED` at 1705 × 960, Quality, before upscaling.
3. The matching OptiScaler ASI host used the game's DLSS Quality input for FSR 4.1.2 FP8 reconstruction to 2560 × 1440.
4. Native Streamline DLSS-G input fed Artur's headless DLSS Enabler 4.11.0.26 TRUNK. Static 3× produced two intermediate frames. Only one generator was active.

Use **Insert** for OptiScaler and **End** for NR Control. **F6** toggles neural rendering. **F7** requests the screenshot pair and leaves **F5** available for quicksave. The [comparison viewer](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/#compare) includes the F6 toggle, placement, shadows, Native and dialogue.

## Test another game

Open the [Astra-6.3 Persistent prompt builder](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/benchmark/), fill in the game and versions, then copy the full prompt into a local session on the test machine. Publication is optional. The [standalone guide](BENCHMARK.md) covers save protection, three pilot resets, a [camera route](docs/benchmark/route-example.json), matched version trials, visual checks, data export and a new GitHub Pages report. Keep this repository’s game-specific installer out of other titles.

## Inspect a DLSS Enabler launch

The [log archive](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/enabler-logs/) includes 52 redacted startup files. Download all logs for [4.11.0.26](docs/data/enabler-logs/4.11.0.26/all.txt), [4.11.0.25](docs/data/enabler-logs/4.11.0.25/all.txt) or [4.9.0.15](docs/data/enabler-logs/4.9.0.15/all.txt). The [index](docs/data/enabler-logs/index.csv) links each launch to its measurement or exclusion. The files preserve startup messages and warnings. The timing and motion data establish what executed after startup.

## Reproduce the analysis

Python 3.11 or newer can recompute the numeric results with no game, GPU, credentials or network access. The replay uses the relative event series in [docs/data](docs/data/) for 42 benchmark runs and 52 additional gameplay intervals across three dates. It also checks the separate GPU times, motion strips, HUD and camera probes.

```bash
python3 scripts/replay.py
python3 scripts/enabler_logs.py
```

For a pixel comparison with ImageMagick 7 and WebP support, run `python3 scripts/compare_captures.py --all`. This verifies the WebP and decoded RGB digests, then measures fixed regions of the new captures. The [data guide](DATA.md) explains the regions and timing measurements.

## Use the setup helper

The helper supports the measured Steam build 27313734 on the RX 9070 XT. Read the [runbook](RUNBOOK.md) before staging private inputs. The .26 input was privately supplied and unsigned. See the [tested fingerprints](THIRD_PARTY.md). The repository includes the original settings logic and rollback journal with a portable CLI. It distributes no game files, mod binaries or model weights.

```bash
scripts/tow2 --help
scripts/tow2 doctor --steamapps "$HOME/.local/share/Steam/steamapps"
```

Install and rollback both default to previews. Only `--apply` writes changes. The public helper manages installations it created. Keep the original journal and tool for any older install.

## Field notes

- [December 24 comparison](TRUNK26.md) covers .25 versus .26, including the two interpolation sequences, response and frame delivery.
- [December 22 comparison](ENABLER.md) covers 4.9 versus .25, including optical flow and GhostBuster 3.7.
- [December 19 report](REPORT.md) explains the evidence, display pacing and limits of the claim.
- [Runbook](RUNBOOK.md) covers the exact files, staging, verification and rollback.
- [Journal](JOURNAL.md) follows the tests and both reverted pacing experiments.
- [Troubleshooting](TROUBLESHOOTING.md) maps the misleading UI states and startup warnings to checks.
- [Adaptation guide](ADAPTATION.md) describes what carried over from [Cyberpunk 2077](https://github.com/gprocunier/cyberpunk-2077-fsr4-mfg-linux), which assumptions changed and how to repeat the experiment.
- [Data guide](DATA.md) defines the units, clock alignment, numerical replay and capture provenance.
- [Third-party notes](THIRD_PARTY.md) link to upstream projects and identify the tested artifacts.

## Develop the report

The prompt source is the delimited section of `BENCHMARK.md`. Regenerating the site updates both the printed guide and the plain text. The local form uses `src/benchmark.html` and `docs/assets/benchmark.js`. The log guide combines `ENABLER_LOGS.md` and the checked index. The verifier `scripts/enabler_logs.py` accepts only the reviewed formats. [Redaction notes](ENABLER_LOGS.md) describe the limits.

The static site starts at `docs/index.html`. Canonical guides live at the repository root. Edit `src/site.html`, `docs/assets/site.css`, `docs/assets/report.js` and the Markdown sources, then regenerate with `scripts/build_site.py`. Lossless 1440p screenshots live in `docs/images` and smaller previews live in `docs/thumbs`. The versioned data and assets are ready to serve from a checkout. Unit tests under `tests` create their own synthetic installation fixtures.

From a clean checkout with Python 3.11+ and a Linux filesystem, run

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/build_site.py --check
.venv/bin/python scripts/build_site.py
PYTHONPATH=src:scripts .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/replay.py
.venv/bin/python scripts/enabler_logs.py
.venv/bin/python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the local report](http://127.0.0.1:8000/). No environment variables are needed beyond the inline test path. The tested optional lint commands are `ruff check src tests scripts scripts/tow2` and `ruff format --check src tests scripts scripts/tow2` with Ruff 0.17.8. GitHub Pages serves `main` from `/docs`.

## Attribution

The Outer Worlds 2 © Microsoft Corporation. This independent Linux graphics report was created under Microsoft's [Game Content Usage Rules](https://www.xbox.com/en-US/developers/rules) using assets from The Outer Worlds 2. Microsoft does not endorse this report and has no affiliation with it.
