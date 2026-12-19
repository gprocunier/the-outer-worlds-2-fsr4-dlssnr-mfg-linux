# The Outer Worlds 2 on Linux · FSR4, neural rendering and 3× MFG

[**Open the interactive report**](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/) · [Setup and rollback](RUNBOOK.md) · [Technical report](REPORT.md) · [Measurements](docs/data/matrix.csv)

Can an RX 9070 XT run DLSS 5 Neural Rendering through DLSSNR-AMD, reconstruct with FSR 4.1.2 Quality and generate two intermediate frames at the same time? **Yes, in this 1440p gameplay test.** The three stages ran together with hardware ray tracing on Fedora 45 and GE-Proton. Side Effects Guaranteed was installed and its content mounted. The test scene was aboard the Incognito.

| Installed profile · 30 seconds | Result | How it was measured |
| --- | ---: | --- |
| Base rendering | **68.42 FPS** | Two top-level acceleration structure builds per render, calibrated in a no-FG control |
| Neural rendering | **2.335 ms** | Median GPU time including routing, 2,052 timed evaluations |
| Frame generation | **3.000×** | 6,156 present intervals over 2,052 inferred game frames |
| Vulkan presentation | **205.26/s** | Successful present calls |
| Display-side estimate | **70.22 changes/s** | Primary framebuffer ID transitions across 4,317 vblanks at 143.91 Hz |
| Peak VRAM | **8.75 GiB** | Whole adapter, sampled four times per second |

> [!IMPORTANT]
> **The 120–144 visible FPS target remains unmet.** Presents arrived in bursts. A separate camera pan showed real intermediate motion before compositing, but the screen did not receive 205 distinct frames per second. Framebuffer changes are a proxy for display activity. No optical measurement was made.

[![OptiScaler showing FSR 4.1.2, active FP8 and 3× generation](docs/thumbs/optiscaler.webp)](docs/images/optiscaler.webp)

## What ran

1. Unreal Engine 5 rendered at Very High with hardware RT enabled, ray-traced shadows off and motion blur at zero.
2. DLSSNR-AMD v0.1.1-alpha-hotfix ran one RenoDX pass using `CC_SMALL_FP8_OPTIMIZED` at 1705 × 960, Quality, before upscaling.
3. The matching OptiScaler ASI host used the game's DLSS Quality input for FSR 4.1.2 FP8 reconstruction to 2560 × 1440.
4. Native Streamline DLSS-G input fed Artur's headless DLSS Enabler 4.9.0.15. Static 3× produced two intermediate frames. Only one generator was active.

Shadows reduced the controlled base rate to 65.18 FPS. Full-resolution neural processing after FSR yielded 57.35 FPS. Native resolution yielded 38.91 FPS. The [comparison viewer](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/#compare) includes the F6 toggle, placement, shadows, Native and dialogue.

## Reproduce the analysis

Python 3.11 or newer can recompute the numeric results with no game, GPU, credentials or network access. The replay uses the relative event series in [docs/data](docs/data/) for 12 benchmark runs and 16 gameplay intervals.

```bash
python3 scripts/replay.py
```

## Use the setup helper

The helper supports the measured Steam build 27313734 on the RX 9070 XT. Read the [runbook](RUNBOOK.md) before staging private inputs. The repository includes the original settings logic and rollback journal with a portable CLI. It distributes no game files, mod binaries or model weights.

```bash
scripts/tow2 --help
scripts/tow2 doctor --steamapps "$HOME/.local/share/Steam/steamapps"
```

Install and rollback both default to previews. Only `--apply` writes changes. The public helper manages installations it created. Keep the original journal and tool for any older install.

## Field notes

- [Report](REPORT.md) explains the evidence, display pacing and limits of the claim.
- [Runbook](RUNBOOK.md) covers the exact files, staging, verification and rollback.
- [Journal](JOURNAL.md) follows the tests and both reverted pacing experiments.
- [Troubleshooting](TROUBLESHOOTING.md) maps the misleading UI states and startup warnings to checks.
- [Adaptation guide](ADAPTATION.md) describes what carried over from [Cyberpunk 2077](https://github.com/gprocunier/cyberpunk-2077-fsr4-mfg-linux), which assumptions changed and how to repeat the experiment.
- [Data guide](DATA.md) defines the units, clock alignment, numerical replay and capture provenance.
- [Third-party notes](THIRD_PARTY.md) link to upstream projects and identify the tested artifacts.

## Develop the report

The static site starts at `docs/index.html`. Canonical guides live at the repository root. Edit `src/site.html`, `docs/assets/site.css`, `docs/assets/report.js` and the Markdown sources, then regenerate with `scripts/build_site.py`. Lossless 1440p screenshots live in `docs/images` and smaller previews live in `docs/thumbs`. The versioned data and assets are ready to serve from a checkout. Unit tests under `tests` create their own synthetic installation fixtures.

From a clean checkout with Python 3.11+ and a Linux filesystem, run

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/build_site.py --check
.venv/bin/python scripts/build_site.py
PYTHONPATH=src:scripts .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/replay.py
.venv/bin/python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the local report](http://127.0.0.1:8000/). No environment variables are needed beyond the inline test path. The tested optional lint commands are `ruff check src tests scripts scripts/tow2` and `ruff format --check src tests scripts scripts/tow2` with Ruff 0.17.8. GitHub Pages serves `main` from `/docs`.

## Attribution

The Outer Worlds 2 © Microsoft Corporation. This independent Linux graphics report was created under Microsoft's [Game Content Usage Rules](https://www.xbox.com/en-US/developers/rules) using assets from The Outer Worlds 2. Microsoft does not endorse this report and has no affiliation with it.
