# Data and measurement guide

Run `python3 scripts/replay.py` from the repository root with Python 3.11 or newer. The [replay script](scripts/replay.py) checks 94 intervals across the three dates, the optical-flow and interpolation timings, strip displacements, HUD coverage and camera response medians. It reads only the files published here.

## Repeating the test and tracing a launch

The [portable benchmark prompt](BENCHMARK.md) explains how to select a different game, calibrate a scene and publish a new report. The [example route](docs/benchmark/route-example.json) records the requested camera deltas. The four pan legs requested 5.32 seconds of delays. The [December 24 segments](docs/data/trunk26/segments.csv) give measured elapsed time, which includes input and scheduling overhead.

The [versioned Enabler logs](ENABLER_LOGS.md) preserve startup messages from 33 gameplay launches and 19 other attempts. Join by date, build and run, since aliases such as `trunk` recur across dates. The [CSV index](docs/data/enabler-logs/index.csv) lists the exact dataset and key. The [log verifier](scripts/enabler_logs.py) checks the redacted records and versions separately from numerical replay. Raw application logs and private identities stay off GitHub.

## What the camera script actually did

The [leg timings CSV](docs/data/route-legs.csv) contains 201 commands across 63 movement intervals. Join by UTC date, run alias and segment. Forty gameplay pans correspond to the published pan rows. Six isolated GPU timing launches each contributed a pan and a turn. Eleven motion probes each contributed a forward sweep. Diagnostic aliases match the [log index](docs/data/enabler-logs/index.csv). No desktop input or wall-clock times appear in the export.

- Each row records one group of relative input updates. `dx` and `dy` are requested counts per update. `updates` is the requested repeat count and `delay_ms` is the requested pause per update.
- `command_ns` measures time from the segment start marker to the group command. `next_marker_ns` locates the next command or the segment end. The last value divided by a billion gives the measured interval in seconds. The first command can begin after zero. The logs did not record the delivery time of every individual update or the realized camera angle.
- The reference script slept after each relative movement. Its overhead varied with the workload. For example, the December 24 gameplay pans took 5.673 to 7.958 seconds for 5.32 seconds of requested delays. Check actual motion before comparing profiles. For the .25 and .26 comparison the mean gameplay duration differed by 1.07%, while the GPU probe pan differed by 0.05%.
- For a new run, calibrate travel with landmark captures and publish both requested and measured timing. Prefer an absolute schedule with bounded lateness. Reject a missed route or timing tolerance under the same rule for every build.

The numerical replay checks each command against the reference recipe and every gameplay pan duration against its exported segment. It recomputes the differences between builds without modifying the original performance data.

## December 24 update

The [4.11.0.26 report](TRUNK26.md) compares the new DLL with 4.11.0.25 on the same day. The first four complete measurements were .25, .26, .26, .25. In the data these runs are `control`, `full`, `repeat` and `controlrepeat`. The two runs using the installed files have their own rows, `trunk` and `relaunch`. All rates for a paired comparison give the two runs on each build equal weight. For the response distribution we also report pooled readings. A single run contains correlated observations, so sample counts do not represent independent launches.

| Records | What they measure |
| --- | --- |
| [Matrix](docs/data/trunk26/matrix.csv) and [segments](docs/data/trunk26/segments.csv) | The seven graphics profiles, placement, build comparisons, default flags, latency request, installed game and relaunch |
| [Presents](docs/data/trunk26/presents.csv), [neural](docs/data/trunk26/neural.csv), [GPU](docs/data/trunk26/gpu.csv), [display](docs/data/trunk26/display.csv) | Relative timing series for the new intervals, using the same clocks and units as December 22 |
| [XWayland](docs/data/trunk26/xpresent.csv) | Completion times and relative refresh counters before final desktop presentation |
| [Checks](docs/data/trunk26/checks.json), [camera inputs](docs/data/trunk26/response.csv) and [HUD](docs/data/trunk26/hud.csv) | Version, active flags, F6 sample counts, camera response and red health-bar coverage |
| [Dispatch readings](docs/data/trunk26/dispatch.csv) and [summaries](docs/data/trunk26/dispatch.json) | GPU nanoseconds for optical flow and each of two interpolation sequences per real frame |
| [Motion](docs/data/trunk26/motion.csv) and [probe summaries](docs/data/trunk26/probes.json) | Estimated pixel shifts, image differences and shader counts from separate, timing-sensitive readbacks |

The three `nr_interval` columns give the median, p95 and p99 gaps in milliseconds between successive GPU neural start times. They measure the cadence of a stage that ran once per rendered frame. The `nr_gpu_ms` field measures the work inside one such pass. The `present` gaps describe Vulkan calls, including generated frames. The `fb_change` gaps measure observed changes in the display controller’s primary framebuffer ID. These clocks answer different questions.

### Boundaries of the GPU measurements

In the disposable test copy we correlated local Enabler compute shader identities with VKD3D debug labels. A diagnostic Vulkan layer took GPU timestamps around three sequences on the RX 9070 XT. The first covered the same 21 dispatches on both versions, from the optical-flow input pyramid through its seventh level. For interpolation the first interval began at the first provider-specific 214 × 120 dispatch after that sequence and the second began at the corresponding dispatch in the next command buffer. Both ended just after the indirect UI cache dispatch. Each included the intervening GPU work and barriers within that buffer.

The analyzer checked the entire ordered set of labels and dispatch dimensions against an independent camera pan for each version. It used a complete consecutive optical-flow, first interpolation, second interpolation triplet from the same cycle. Unmatched or incomplete edges of the capture did not contribute. We trimmed 100 ms at each end of the stationary, alternating pan and continuous turn segments. Times use GPU ticks with a measured period of 10 ns.

Each sample's combined interpolation time is the sum of its two GPU intervals. We calculated each run's median and p95 from those sums. The chart averages the two run medians on each build. The timers exclude queue gaps between command buffers and other frame-generation work outside the markers. These separate diagnostic launches contribute no samples to the gameplay FPS or input-response averages.

The motion probe counted the provider’s labeled dispatches between consecutive starts of the same optical-flow sequence. The reported number of complete cycles excludes the open interval at the end. These counts include work outside the three timed regions. The public files contain summary counts for this test. Matching the original shader identities requires the private recording.

The public replay checks all reported dispatch medians and p95 values against the reading series. It can also check the marker counts and grid dimensions. The binary-to-label mapping and original game logs stay private. The isolated probes measure the selected work on this host and cannot establish the provider's internal explanation for a change or performance in other games.

## December 22 update

The [4.11 report](ENABLER.md) uses a separate set of measurements. All timestamps in the shared event files are relative to the start of each interval. Private paths, absolute times, game IDs, buffer handles and shader identifiers are excluded.

| File | Contents |
| --- | --- |
| [Matrix](docs/data/enabler/matrix.csv) and [gameplay](docs/data/enabler/segments.csv) | 15 stable windows and 18 movement, dialogue and reload intervals |
| [Vulkan](docs/data/enabler/presents.csv), [neural](docs/data/enabler/neural.csv), [GPU](docs/data/enabler/gpu.csv) and [display](docs/data/enabler/display.csv) | Inputs to the same replay used for December 19 |
| [XWayland Present](docs/data/enabler/xpresent.csv) | Relative completion times, counter deltas and skip flag for the original profile and two installed runs |
| [Checks](docs/data/enabler/checks.json), [response](docs/data/enabler/response.csv) and [HUD](docs/data/enabler/hud.csv) | Host options, F6 checks, accepted camera trials and red health-bar coverage |
| [Motion](docs/data/enabler/motion.csv) and [probe summaries](docs/data/enabler/probes.json) | Per-transition displacement with GhostBuster and aggregate dispatch observations from the diagnostic trials |
| [Optical-flow timings](docs/data/enabler/flow.csv) and [reference values](docs/data/enabler/flow.json) | Elapsed GPU nanoseconds, dispatch grid sequence, counts, median and p95 by segment and build |

The optical-flow probe used two bottom-of-pipe GPU timestamps around one labeled dispatch sequence in the same Vulkan command buffer. The timing period was 10 ns. A fresh query pair was used on each occurrence. Results were collected asynchronously with availability checks. All 2,060 and 2,054 pairs completed, respectively. The tables use only the stationary, alternating-pan and continuous-turn windows, with a 100 ms margin removed at each end. Elapsed time includes any intervening barriers and scheduling. The diagnostic runs were separate from the performance matrix.

The probe summary counts Enabler compute labels followed by dispatches in the same command buffer. The optical, HUD and warp fields there are counts of labels associated with recognizable resources. They are neither pass durations nor an exhaustive classification. The GPU timer uses a separate, contiguous 21-dispatch sequence.

On the original profile the display probe sampled 4,317 consecutive vblanks with 142 framebuffer ID changes, 4.73/s. The same window had 88.27 X Present completion events/s and 51.87 distinct completion counters/s. The installed runs had 137.10 and 137.43 distinct counters/s while primary framebuffer IDs changed 70.19 and 69.35 times/s. These observations describe different stages. Compositing and buffer reuse make both poor substitutes for an optical count of unique images. In particular, the original profile did not establish 4.73 visible FPS.

## December 19 observations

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

For an optional pixel-level replay, install ImageMagick 7 with WebP support and run `python3 scripts/compare_captures.py --all` from the checkout. The [capture comparison script](scripts/compare_captures.py) verifies encoded files and decoded RGB hashes. Without `--all` it verifies just the seven images needed by the comparison.

The December 24 stationary reference is [Quality before FSR4](docs/images/rev26-before.webp). Compare it with the [second Quality trial](docs/images/rev26-repeat.webp), [RT shadows](docs/images/rev26-shadows.webp), [Native](docs/images/rev26-native.webp) and [post-upscale processing](docs/images/rev26-after.webp). The barrel-base crop spans (302, 610) to (1162, 835), the tank spans (1510, 446) to (1772, 670), and the deck vents span (751, 1007) to (1800, 1150). Each crop excludes its right and bottom edges. The script also compares [F6 off](docs/images/rev26-off.webp) with [F6 restored](docs/images/rev26-on.webp) in the installed run. The average absolute channel difference describes how much pixels changed. It cannot measure artistic quality or estimate ghosting.

Full-size WebP images are 2560 × 1440. Their decoded RGB bytes matched the source captures before publication. Hash RGB as row-major 8-bit R, G, B samples with no alpha channel. Smaller preview images use lossy compression. Use the full-size pairs for inspection.

The stationary [on](docs/images/nr-on.webp), [off](docs/images/nr-off.webp) and [restored](docs/images/restored.webp) frames were captured using F6. The barrel region spans (370, 508) to (885, 743) and the tank spans (1510, 446) to (1772, 670), with the upper limits excluded. The error is the mean absolute difference over RGB channels on a 0–255 scale. The off/off and restored/restored entries summarize additional repeat exposures. The original F5 comparison shortcut was excluded because it can change placement. The update uses F7 for capture and F6 for A/B.

The optional motion probe copied a 1536 × 16 strip beginning at (512, 592) on 320 successive presents during a one-direction pan. It compared six interior rows across shifts from −24 to +24 pixels. The reported shift minimizes mean absolute green-channel error. The exported pairs reproduce the displacement statistics. The raw strips and machine logs remain private, so the distinct hash count and original clock calibration are recorded observations. GPU readback was isolated from the performance tests.
