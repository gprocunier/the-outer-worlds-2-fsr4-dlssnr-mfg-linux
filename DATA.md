# Data and measurement guide

Run `python3 scripts/replay.py` from the repository root with Python 3.11 or newer. The [replay script](scripts/replay.py) checks 28 intervals, the strip displacement summary, HUD sample coverage and camera response medians. It reads only the files published here.

## Download the observations

| File | What it records |
| --- | --- |
| [matrix.csv](docs/data/matrix.csv) | Seven requested tests, placement comparison, two pacing trials, installed run and relaunch |
| [segments.csv](docs/data/segments.csv) | Sixteen camera, walking, dialogue and reload intervals |
| [presents.csv](docs/data/presents.csv) | 81,444 Vulkan present timestamps with cumulative TLAS and direct ray-call counts relative to each sample |
| [neural.csv](docs/data/neural.csv) | 24,134 calibrated GPU evaluations, layer, zero-based pass index, network duration and total duration |
| [display.csv](docs/data/display.csv) | 46,937 observed vblanks, relative sequence and whether the primary plane framebuffer ID changed |
| [gpu.csv](docs/data/gpu.csv) | Adapter-wide VRAM in bytes and sampled GPU busy percentage |
| [response.csv](docs/data/response.csv) | Camera nudge trials, change threshold, last unchanged observation and first changed observation |
| [hud.csv](docs/data/hud.csv) | RGB means and red coverage for 530 observations of the health area |
| [motion.csv](docs/data/motion.csv) | Estimated horizontal shift and green-channel alignment errors for each adjacent pair |
| [motion-proof.json](docs/data/motion-proof.json) | Separate pre-compositor test counts and strip uniqueness summary |
| [f6.json](docs/data/f6.json) | NR toggle query counts and regional image differences |
| [Image checksums](docs/data/captures.csv) | SHA-256 of each full-size WebP and its decoded RGB pixels |

## Clock and interval boundaries

Join event files by `sample`, which concatenates the summary's `run` and `segment` fields with a dot, for example `installed.stable`. A segment has its own time origin. `t_ns` counts nanoseconds from the start of that interval. The published series omit process IDs, pointers, paths, desktop framebuffer handles and absolute machine clocks. Labels replace the original run directory names.

The stable windows last exactly 30 seconds. Only one full-size swapchain was accepted. The FPS denominator spans the first through last accepted present in each window. This normally differs slightly from the nominal window. Counts are deltas between endpoints. Blank fields mean a probe was unavailable or that feature was disabled. No values were imputed.

## Recompute the rates

The Quality control, with generation disabled, had 5,702 top-level acceleration structure builds and 2,851 present intervals. The resulting factor of two is specific to this build and view. The calculation never divides the submitted rate by the desired MFG multiplier.

```text
inferred renders = change in TLAS count / 2
base FPS         = inferred renders / elapsed seconds
present rate     = (present rows - 1) / elapsed seconds
measured ratio   = (present rows - 1) / inferred renders
```

The hardware RT trace counts commands recorded by the application. Boundaries can move a ray call across adjacent intervals. The independent timestamps from the neural GPU queries help validate the estimate. Each timed evaluation records the network and total GPU duration in nanoseconds. The route cost is the difference. The capture used the lowest-uncertainty sample in each batch of Vulkan calibrated timestamps on PCI 1002:7550 to align GPU ticks to monotonic time.

The display rate uses changes between consecutive observations of DP-2's primary framebuffer ID divided by the elapsed vblank interval. The first observation is the reference, so `changed` starts at zero. Gaps in the vblank sequence identify missed samples. ID changes can include compositor activity. A reused buffer may also change content. The probe cannot establish how many unique game images reached the panel.

Frame-time percentiles refer to present-call spacing. Framebuffer percentiles use only observed changes. NR GPU time includes routing unless labeled network. Peak GiB covers all adapter allocations visible at 250 ms sampling intervals. The camera probe used relative mouse events and the first XWayland image change above the noise threshold. It accepted trials below 250 ms with noise below 1.5. The endpoint excludes panel and peripheral hardware.

## Image checks

Full-size WebP images are 2560 × 1440. Their decoded RGB bytes matched the source captures before publication. Hash RGB as row-major 8-bit R, G, B samples with no alpha channel. Smaller preview images use lossy compression. Use the full-size pairs for inspection.

The stationary [on](docs/images/nr-on.webp), [off](docs/images/nr-off.webp) and [restored](docs/images/restored.webp) frames were captured using F6. The barrel region spans (370, 508) to (885, 743) and the tank spans (1510, 446) to (1772, 670), with the upper limits excluded. The error is the mean absolute difference over RGB channels on a 0–255 scale. The off/off and restored/restored entries summarize additional repeat exposures. F5 was excluded because its comparison function can change placement.

The optional motion probe copied a 1536 × 16 strip beginning at (512, 592) on 320 successive presents during a one-direction pan. It compared six interior rows across shifts from −24 to +24 pixels. The reported shift minimizes mean absolute green-channel error. The exported pairs reproduce the displacement statistics. The raw strips and machine logs remain private, so the distinct hash count and original clock calibration are recorded observations. GPU readback was isolated from the performance tests.
