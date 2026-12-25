# Data and measurement guide

Run `python3 scripts/replay.py` from the repository root with Python 3.11 or newer. The [replay script](scripts/replay.py) checks 217 intervals across five studies on four dates, the optical-flow and interpolation timings, strip displacements, HUD coverage and camera response medians. It reads only the files published here.

## Repeating the test and tracing a launch

The [portable benchmark prompt](BENCHMARK.md) explains how to select a different game, calibrate a scene and publish a new report. The [example route](docs/benchmark/route-example.json) records the requested camera deltas. The four pan legs requested 5.32 seconds of delays. The [earlier December 24 segments](docs/data/trunk26/segments.csv) include input and scheduling overhead. The [later study](docs/data/trunk40/inputs.csv) used absolute deadlines for each camera input.

The [versioned Enabler logs](ENABLER_LOGS.md) map each provider launch to a measurement or an exclusion. Use `dataset` and `key` in the [index](docs/data/enabler-logs/index.csv) for joins. The later December 24 study uses a `t40-` prefix in log paths because both studies tested .26 on the same day. Calibration runs have route checks but no score. The controls without Enabler have no provider log.

## December 25 · .40 vs experimental .41

The [frame-pacing study](PACING.md) adds 71 launches and 72 measured windows. Each launch has a [ledger entry](docs/data/pacing/launches.csv) with a purpose, build, parsed VKD3D settings, exit result and startup log. Use `run` to join it to [runtime evidence](docs/data/pacing/evidence.csv), [per-window observations](docs/data/pacing/samples.csv) and [landmark checks](docs/data/pacing/checks.csv). Resolve `log_path` relative to `docs/data/enabler-logs/`. The interrupted startup has a redacted log but no sampled game process.

### Pacing protocol

The December 25 [plan](docs/data/pacing/plan.csv) was recorded before the first launch. The test held the Incognito save, graphics settings, 143.91 Hz output and warm shader caches constant in an isolated game tree and cloned prefix. The launch order in the ledger includes every retry. Each accepted launch contributes equal weight. We computed percentiles within each launch before averaging. We report differences before rounding and positive percentage-point changes for larger proportions.

| Series | Comparisons | Contribution |
| --- | --- | --- |
| `main` | .40 then .41, followed by two .41 then .40 pairs | Three uninterrupted pairs with `VKD3D_CONFIG` unset |
| `cross` | ACDB, CBAD, BDCA, DABC | Four balanced blocks of four. Each condition appears in each position once |
| `unflagged` | A and B from `main` and `cross` | Seven pairs already counted above |
| `opt` | AB then BA | Two extra unflagged pairs with the host overlay and file logging enabled |
| `mechanism` | CX then DY as completed | Two additional submission comparisons |
| `unpaired` and `recovery` | One pre-break and two post-break | Sensitivity only |
| `review` | B then D | Two gameplay checks with three scenes each |

A and B use .40 and experimental .41 respectively with no VKD3D override. C and D add `skip_application_workarounds`. The main, four-way and overlay tests yield 52 matched windows, two per launch. The remaining 20 windows cover the submission check, interrupted-block controls and gameplay reviews. Pilots, failed attempts and GPU diagnostics never enter those averages. The [means](docs/data/pacing/means.csv), [paired differences](docs/data/pacing/paired.csv) and [effects](docs/data/pacing/effects.csv) keep these comparisons separate. BD means D minus B. The interaction is (D − B) − (C − A).

The measured still period lasts 30 seconds. Each of four legs sends 95 inputs at 14 ms intervals. Their horizontal deltas are +5, −5, −5 and +5 units respectively. Check the [first .41 pan](docs/data/pacing/runs/ax-main-41-base-12-r1/inputs.csv) for the scheduled and actual input times. Reject deviations of 0.25% or more in total duration, p99 delays of 3 ms or more or an individual delay of 14 ms or more. Both landmarks must be within 20 horizontal pixels, 10 vertical pixels and 30 gray levels of the reference before and after the sweep. An extra endpoint read one second later helps diagnose stale images. We retained the first result for acceptance.

### Pacing exclusions

The fourth direct block broke during the .41 startup. After two losses of window focus, the .40 control returned precisely to the original coordinates but produced no response on any of 20 camera checks. The .41 partner showed motion. Both restarted runs and the successful pre-break control are separate sensitivity observations. The later four-way and overlay experiments checked a small fixed patch at three points within every pan. [Motion checks](docs/data/pacing/motion-checks.csv) · [Camera failures](docs/data/pacing/exclusions.csv) · [Rejected timings](docs/data/pacing/excluded-values.csv)

The ledger includes 19 camera or image failures, two focus losses and one interrupted startup. [Order sensitivity](docs/data/pacing/order.csv) separates launch order and removes one pair at a time. [All attempts](docs/data/pacing/all-attempts.csv) first averages repeated trials within a slot, then recomputes matched differences. [Unpaired sensitivity](docs/data/pacing/sensitivity.csv) uses a simple mean across available attempts. The camera checks applied before evaluating the performance outcome.

### Frame timing and images

The folder `docs/data/pacing/runs/<run>/<segment>/` contains relative observations. The first [.41 default pan](docs/data/pacing/runs/ax-cross-41-base-14/pan/presents.csv) and [.41 skip pan](docs/data/pacing/runs/ax-cross-41-skip-13/pan/presents.csv) in the four-way study supply the homepage preview from 1.600 to 1.780 seconds. The histogram gives equal weight to each launch. The viewer rounds timestamps to microseconds. The replay uses nanoseconds.

- `presents.csv` records successful Vulkan present starts, call durations, top-level acceleration structure builds and ray calls. This scene issues two such builds and one ray call per render. We measure rendering over the first-to-last present span and compare it with `neural.csv`, which records network and total GPU times.
- `display.csv` contains changes of the primary framebuffer identity at vblank. Identities were remapped, retaining their equality and order. `xpresent.csv` contains relative XWayland observations. The [cadence table](docs/data/pacing/cadence.csv) counts empty intervals and provides a bound for missing samples. The sampler missed five vblanks across 52 matched windows. No optical measurement was available.
- `client.csv` includes the game’s DRM engine times, memory readings and board telemetry where available. `hud.csv` samples a fixed area of the health bar. [The image index](docs/data/pacing/images.csv) maps 20 full-resolution game captures to their run and frame. Image paths start at `docs/`. See the [fixed regions](docs/data/pacing/patches.csv), [stationary comparisons](docs/data/pacing/stationary-patches.csv) and [F6 checks](docs/data/pacing/pixels.csv).
- [Selected host events](docs/data/pacing/host-events.csv) preserve the DLSS-G replacement settings, early swapchain warning, feature creation and release with relative times and anonymous handles. The separate [readback](docs/data/pacing/diagnostics/readback.csv) uses a continuous turn. Each [motion result](docs/data/pacing/motion.csv) uses 49 offsets across 7,056 pixels per step. Only hashes and costs are published for those bands.

### Submission check

In the [supplemental design](docs/data/pacing/mechanism.csv), X and Y add `no_staggered_submit` to skip on .40 and .41 respectively. The intended order was C, X, Y, D. Y passed the endpoint check but showed no camera motion during the pan. D ran before we could replace Y. Both accepted controls therefore ran first. The result is a one-pair follow-up on each build. The [Unreal rules](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/libs/vkd3d/device_workarounds.c#L353-L393) include other workarounds. The setting also affects CPU waits. The observations cannot isolate individual branches.

The [diagnostic record](docs/data/pacing/diagnostic-checks.csv) includes all timing and trace attempts. Extra reads refreshed the window around the turn on retries. The pan and long turn each require a detectable image change. The first .40 timing slot failed all three attempts, leaving one .40 and two .41 launches for the [timing comparison](docs/data/pacing/phases.csv). Four separate traces, one per condition, add queue logging. All these diagnostic launches use `debug_utils`. They supply no matched gameplay scores.

Each `docs/data/pacing/diagnostics/<run>/` folder contains the relevant records. `passes.csv` groups optical flow and two interpolations. `queues.csv` links recording, submission and GPU timestamp pairs. `nr.csv` contains neural intervals on the shared device clock. `presentation.csv` lists present calls. We required one active logical device, calibrated clocks and an unchanged queue mapping after the first submission. Reuse of queue addresses during startup is recorded separately. The [queue summaries](docs/data/pacing/queues.csv) use merged intervals to avoid double counting. Only the labeled work can be compared.

The [submission volume analysis](docs/data/pacing/queue-volume.csv) was added after the captures. `volume.csv` groups host submit calls by queue, anonymous thread and 100 ms bucket. We included calls with at least one submit record, including synchronization-only calls. Command-buffer counts include every entry across all batches. We excluded 100 ms at both ends of each scene and divided by the ray markers in that window. Recording and submission times assign events to windows separately, so small boundary differences are expected.

### Camera response

The standard [response test](docs/data/pacing/response.csv) follows the scored pan. It measures time to a changed window patch and can pick up unrelated changes. The two .41 reviews add a [direction check](docs/data/pacing/edges.csv) using 24 active inputs and six passive controls per condition. The first two consecutive reads must show at least eight pixels of movement in the requested direction, an initial mean absolute difference of at least four levels and an error reduction of at least 45% after alignment.

Both runs detected all active inputs and no passive controls. Median sampling intervals differed at 10.0 and 2.3 ms. The medians of the last unshifted and first shifted reads were 65.4 and 75.2 ms by default, and 69.4 and 71.6 ms with skip. Those ranges overlap. This is a screen-readback check upstream of the panel.

The [review checks](docs/data/pacing/review-checks.csv) show an initial crate error of 30.2842 in the default run, above the limit of 30. Both reviews omit the lead-in still and pan. The walk, dialogue and reload are exploratory. The two landmarks returned to zero pixel offset on both reloads.

Use [the replay](scripts/pacing/verify.py) via `python3 scripts/replay.py` to check the [517 CSV digests](docs/data/pacing/checksums.csv), route constraints, joins and computed measurements. The replay cannot reproduce the original game process or validate optical output.

## December 24 · .26 vs .40

Read [the comparison](TRUNK40.md) for the results. The [matrix](docs/data/trunk40/matrix.csv) covers 24 separate launches, including two independent runs of the original settings. The [segments](docs/data/trunk40/segments.csv) add 24 camera pans plus traversal, dialogue and a reload. Each timed row identifies one launch and one segment. Join the streams below by `run.segment`. All times are relative to the corresponding measurement. A route and its stationary sample are dependent measurements from one process.

| Data | How to read it |
| --- | --- |
| [Paired comparison](docs/data/trunk40/comparison.csv) | .40 minus .26 for each metric. Columns give the two means, change in the original unit, percentage of the .26 mean, and smallest and largest paired changes. |
| [Presents](docs/data/trunk40/presents.csv) | Successful Vulkan presents in nanoseconds, cumulative TLAS builds and direct ray calls. Divide the change in builds by two in this calibrated scene. |
| [Neural evaluations](docs/data/trunk40/neural.csv) | Aligned start times, layer and pass index, network time and total time in ns. Percentiles between evaluations describe the cadence of neural work. |
| [Display](docs/data/trunk40/display.csv) · [XWayland](docs/data/trunk40/xpresent.csv) | Vblank sequence and primary framebuffer change flag on DP-2. Separate XWayland completion data uses relative microseconds, media stream counters and skip flags. Neither is an optical measurement. |
| [Delivery checks](docs/data/trunk40/delivery.csv) | One row per still or pan. The short-gap fraction counts successful Vulkan present intervals shorter than the observed mean display period. The MSC rate counts distinct XWayland media stream counters among non-skipped completions, divided by the full marker window. The longest framebuffer gap is between successive measured changes, excluding the edges of the window. |
| [GPU](docs/data/trunk40/gpu.csv) · [Game client](docs/data/trunk40/client.csv) | Whole-adapter readings and a separate 4 Hz sample of game-client buffers with the overlay off. Byte columns use 2³⁰ bytes per GiB. |
| [Response](docs/data/trunk40/response.csv) · [HUD](docs/data/trunk40/hud.csv) | All 20 alternating input trials per launch, including rejected trials, and sampled health-bar coverage. A pixel change in XWayland is a response proxy. Per-launch estimates require at least 16 of 20 valid samples. The pooled response comparison includes every accepted input from the matched version trials. |
| [Capture sources](docs/data/trunk40/captures.csv) | Each new screenshot links to exactly one launch, capture event and Enabler version. Match `capture` to the [image hashes](docs/data/captures.csv) and `run` to the matrix. |
| [Checks](docs/data/trunk40/checks.json) | Provider, host flags, overlay and file logging, response distribution, F6 counts, and image checks from outside the performance windows. |
| [Camera runs](docs/data/trunk40/routes.csv) · [Per-input trace](docs/data/trunk40/inputs.csv) · [Landmarks](docs/data/trunk40/landmarks.csv) | Launch order among accepted runs and pilots, requested deadlines, send and flush offsets, and measured image offsets. |
| [GPU samples](docs/data/trunk40/dispatch.csv) · [Dispatch checks](docs/data/trunk40/dispatch.json) | Three query durations per accepted GPU sequence in ns. Each device timestamp pair must match the observed command buffer, dispatch order and dimensions. |
| [Compute sequence](docs/data/trunk40/cycle.csv) | The observed repeating sequence for each motion probe. Kernel numbers are anonymous ordinals common to this study. Command buffer numbers start at zero within a cycle. A 0 × 0 × 0 entry represents an indirect dispatch. The warp flag identifies matches to the local resource-name filter. |
| [Image strip transitions](docs/data/trunk40/motion.csv) · [Probe results](docs/data/trunk40/probes.json) | Displacement and green-channel differences for consecutive pre-compositor strips in separate launches. |
| [Excluded launches](docs/data/trunk40/exclusions.csv) | Reasons and relevant measurements from rejected attempts. `replacement` links to the accepted profile. The comparison and profiles omit all rejected runs. The shared `launch_number` in the route and exclusion files gives the original sequence including retries. |

### Matched trials and timing

A is .26 and B is .40. The four adjacent pairs were A1/B1, B2/A2, B3/A3 and A4/B4. Pairing the nearest runs gives both versions equal coverage of the first and second positions. Each build gets four equally weighted launches in the main comparison. The overlay-off group uses A/B/B/A with two launches per build and is reported separately. Both groups retained the same external measurement probes. All four overlay-off runs used a 1.41-second pause between stationary sampling and the camera pan. The GPU timestamp and image readback experiments are separate again.

The fixed scene was the ship interior on the Incognito. The saved settings reported vertical FOV 59 and mouse sensitivity 0.114850. Three pilot launches started on the same view. After loading and recognizing the live health bar, the game held the view for 32 seconds, with the first 30 scored. Camera movement followed. Response inputs, F6, End and Insert came later. The pan used 95 updates per leg with horizontal deltas +5, −5, −5 and +5. Absolute monotonic deadlines were 14 ms apart. The minimum spacing was 75% of the nominal period, to prevent a burst after a missed step.

`window_ns` is the measured interval between the two game-event markers. It includes the small cost of logging the markers. `elapsed_ns` is the input loop duration, including the final delay. `deadline_ns`, `sent_ns` and `flushed_ns` are relative to that loop’s start. Flush records when Xlib sent the request. It does not identify when the game processed it. Lateness is send time minus deadline. The p99 uses sorted zero-based index `floor(0.99 × count)`. The pan gates were 380 events, less than 0.25% duration error, p99 lateness below 3 ms and maximum below 14 ms.

The reference was the first pilot's pre-pan frame. For each image we located two rigid features by minimizing mean absolute grayscale error, first on a four-pixel search grid and then within three pixels of its best match. Coordinates are x, y, width, height in the 2560 × 1440 image. The window edge used (805, 354, 195, 273) and the crate (1280, 445, 178, 176), sampled every third pixel along each axis. The limits were 20 pixels horizontally, 10 vertically and 30 intensity levels. The end check followed 350 ms of settling. These tests constrain the view and input schedule. They cannot prove identical camera angles on every intermediate frame.

The accepted FSR4-only and 3×-only controls also recorded a second endpoint one second later. On four retries (3× only, shadows, repeat of the original profile and default flags) the script waited an additional 1.41 seconds between the stationary sample and the first camera input. In these and several other single-profile runs, four region readbacks during the 350 ms settling period checked the XWayland image after the final input. All four overlay-off controls used those four reads during the 350 ms after the last camera input. None of the eight main matched runs used those extra readbacks. Both members of each version pair used the same timing procedure.

### Timing markers in .26 and .40

The motion probes located 54 labeled dispatches per complete cycle on each build with the explicit flags. Count from zero in the captured sequence. The [timestamped regions](docs/data/trunk40/dispatch.json) cover dispatches 0–20, 22–37 and 38–50 inclusive. The optical-flow region used identical dispatch grids. Both interpolation passes share an internal kernel that appeared on a 214 × 120 grid on .26 and a 40 × 23 grid on .40. The second pass starts with this kernel in a different command buffer. Looking only for the earlier 214 × 120 grid would miss that pass on .40.

After a 23-pixel endpoint miss in the first timing attempt, all four scored timing launches used a 1.41-second pause between the stationary window and pan. No GPU samples from that pause enter the medians. The diagnostic layer matched the kernel identity and command buffer, then the validator checked every recorded dispatch against that build’s sequence. The first interpolation interval contained 16 dispatches and the second 13. Each ended at the indirect UI cache dispatch. Six dispatches changed grid size between builds across the two lists. A [raw sample](docs/data/trunk40/dispatch.csv) holds three durations, excluding gaps between command buffers and all work outside the markers. The two interpolation times are summed within a sample before computing the launch median. The table averages two medians per build.

### Game-client VRAM

The overlay-off launches sampled the instrumented game’s [DRM client counters](https://docs.kernel.org/gpu/drm-usage-stats.html) on the RX 9070 XT. The reader matched the PCI device, deduplicated file descriptors by client ID and checked for the same single client at the beginning and end. Integrated graphics were excluded. The client columns distinguish resident VRAM, total requested VRAM, shared memory and resident GTT. Shared memory can already be part of resident VRAM. Do not add the two columns. `device_vram_bytes` is a simultaneous whole-adapter reading. The main matrix reports peak adapter use. The separate comparison uses the mean of the per-run client medians.

### Visual checks

The game window sometimes returned repeated images across a toggle. The raw GPU query counts remain separate from screenshot interpretation. Each numerical check compares the initial on frame, the second off frame and the second restored frame in fixed regions. The tank, barrel and deck-vent differences must all exceed twice their on-to-restored difference for a clear result. The checks retain earlier differences as well. An inconclusive visual check is excluded from visual claims. It does not change frame counts recorded earlier in that process.


## Camera timing in the first three studies

The [leg timings CSV](docs/data/route-legs.csv) contains 201 commands across 63 movement intervals. Join by UTC date, run alias and segment. Forty gameplay pans correspond to the published pan rows. Six isolated GPU timing launches each contributed a pan and a turn. Eleven motion probes each contributed a forward sweep. Diagnostic aliases match the [log index](docs/data/enabler-logs/index.csv). No desktop input or wall-clock times appear in the export.

- Each row records one group of relative input updates. `dx` and `dy` are requested counts per update. `updates` is the requested repeat count and `delay_ms` is the requested pause per update.
- `command_ns` measures time from the segment start marker to the group command. `next_marker_ns` locates the next command or the segment end. The last value divided by a billion gives the measured interval in seconds. The first command can begin after zero. The logs did not record the delivery time of every individual update or the realized camera angle.
- The reference script slept after each relative movement. Its overhead varied with the workload. For example, the earlier .26 gameplay pans took 5.673 to 7.958 seconds for 5.32 seconds of requested delays. Check actual motion before comparing profiles. For the .25 and .26 comparison the mean gameplay duration differed by 1.07%, while the GPU probe pan differed by 0.05%.
- For a new run, calibrate travel with landmark captures and publish both requested and measured timing. Prefer an absolute schedule with bounded lateness. Reject a missed route or timing tolerance under the same rule for every build.

The numerical replay checks each command against the reference recipe and every gameplay pan duration against its exported segment. It recomputes the differences between builds without modifying the original performance data.

## December 24 · .25 vs .26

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

For an optional pixel-level replay, install ImageMagick 7 with WebP support and run `python3 scripts/compare_captures.py --build 26 --all` from the checkout. The [capture comparison script](scripts/compare_captures.py) verifies encoded files and decoded RGB hashes. Without `--all` it verifies just the seven images needed by the comparison.

The December 24 stationary reference is [Quality before FSR4](docs/images/rev26-before.webp). Compare it with the [second Quality trial](docs/images/rev26-repeat.webp), [RT shadows](docs/images/rev26-shadows.webp), [Native](docs/images/rev26-native.webp) and [post-upscale processing](docs/images/rev26-after.webp). The barrel-base crop spans (302, 610) to (1162, 835), the tank spans (1510, 446) to (1772, 670), and the deck vents span (751, 1007) to (1800, 1150). Each crop excludes its right and bottom edges. The script also compares [F6 off](docs/images/rev26-off.webp) with [F6 restored](docs/images/rev26-on.webp) in the installed run. The average absolute channel difference describes how much pixels changed. It cannot measure artistic quality or estimate ghosting.

Full-size WebP images are 2560 × 1440. Their decoded RGB bytes matched the source captures before publication. Hash RGB as row-major 8-bit R, G, B samples with no alpha channel. Smaller preview images use lossy compression. Use the full-size pairs for inspection.

The stationary [on](docs/images/nr-on.webp), [off](docs/images/nr-off.webp) and [restored](docs/images/restored.webp) frames were captured using F6. The barrel region spans (370, 508) to (885, 743) and the tank spans (1510, 446) to (1772, 670), with the upper limits excluded. The error is the mean absolute difference over RGB channels on a 0–255 scale. The off/off and restored/restored entries summarize additional repeat exposures. The original F5 comparison shortcut was excluded because it can change placement. The update uses F7 for capture and F6 for A/B.

The optional motion probe copied a 1536 × 16 strip beginning at (512, 592) on 320 successive presents during a one-direction pan. It compared six interior rows across shifts from −24 to +24 pixels. The reported shift minimizes mean absolute green-channel error. The exported pairs reproduce the displacement statistics. The raw strips and machine logs remain private, so the distinct hash count and original clock calibration are recorded observations. GPU readback was isolated from the performance tests.
