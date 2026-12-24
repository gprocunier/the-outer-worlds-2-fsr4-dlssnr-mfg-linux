# DLSS Enabler 4.11.0.40 on Radeon

**The clearest change was lower memory use.** In four matched pairs on the RX 9070 XT, .40 used about **0.49 GiB less peak adapter VRAM** than .26. Rendering rose **0.82%** at rest and **0.46%** in a camera pan. Framebuffer changes during the pan averaged **69.11/s on .26 and 69.13/s on .40**. This test gives little reason to expect smoother display delivery from the version change alone.

[Compare the images](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/#compare) · [Paired data](docs/data/trunk40/comparison.csv) · [All .40 startup logs](docs/data/enabler-logs/4.11.0.40/all.txt) · [Earlier .25 vs .26 test](TRUNK26.md)

## What was tested

The Outer Worlds 2, Steam build 27313734, ran under GE-Proton11-17 on Fedora 45, Plasma Wayland and Mesa RADV 26.3.2. The 16 GiB RX 9070 XT drove a 2560 × 1440 display at 143.91 Hz. The game mounted **Side Effects Guaranteed**. The route used a save aboard the Incognito, so this is a ship-interior test and does not cover an expansion mission.

The matched profile used Very High, hardware ray tracing, RT shadows off and zero motion blur. The only provider file that changed between builds was `OptiScaler/dlss-enabler-headless.dll`. The [unsigned .40 ZIP and DLL](THIRD_PARTY.md) were supplied privately. This comparison uses fresh .26 controls from the same session. The Steam installation stayed on .26 throughout. Both builds ran from a separate game copy with a cloned prefix and saves.

The [launch record](docs/data/trunk40/routes.csv) and [exclusions](docs/data/trunk40/exclusions.csv) account for all **50 game processes**. The analysis includes 24 gameplay runs, six motion probes and four GPU timing runs. Three pilots established the route. Of the 13 excluded attempts, 11 ended outside the camera tolerance, one had an open menu and one lacked image readback. All processes exited cleanly.

## Four matched pairs

A stands for .26 and B for .40. Fresh processes ran in the order **A B B A · B A A B**, after three calibration runs. Each process held the same view for 32 seconds, scoring the first 30. A pan followed in its own measurement window. Each mean below gives every launch equal weight. The [individual runs](docs/data/trunk40/matrix.csv) and [movement segments](docs/data/trunk40/segments.csv) include the controls. The overlay-off trials, GPU probes and readbacks are separate.

| Metric | .26 | .40 | Change |
| --- | ---: | ---: | ---: |
| Rendered FPS · still | 69.00 | 69.57 | +0.82% |
| Rendered FPS · pan | 67.56 | 67.87 | +0.46% |
| Vulkan presents/s · still | 206.99 | 208.73 | +0.84% |
| Framebuffer changes/s · still | 70.23 | 70.42 | +0.27% |
| Framebuffer changes/s · pan | 69.11 | 69.13 | +0.03% |
| Peak adapter GiB · still | 9.31 | 8.82 | -5.23% |
| Peak adapter GiB · pan | 9.37 | 8.89 | -5.18% |
| p99 neural interval, ms · still | 14.93 | 14.82 | -0.72% |
| p99 neural interval, ms · pan | 15.85 | 15.56 | -1.83% |
| p99 Vulkan gap, ms · pan | 14.35 | 14.29 | -0.40% |

All four pairs favored .40 by **0.47–0.63 FPS** while stationary and **0.24–0.43 FPS** in motion. The pan’s display-side difference ranged from **−1.03 to +1.69 framebuffer changes/s**. The p95 interval between framebuffer changes was approximately **20.85 ms** for both builds. A small, consistent render gain did not carry through to a consistent improvement in that output measure. Four pairs in one scene cannot establish a gain across other games or levels.

### Pair differences

Each value is .40 minus its paired .26 control. The [run keys](docs/data/trunk40/routes.csv) identify the original sequence. The peak GiB column uses the stationary interval.

| .26 / .40 launch | Δ still FPS | Δ pan FPS | Δ pan FB/s | Δ peak GiB |
| --- | ---: | ---: | ---: | ---: |
| `control` / `full` | +0.474 | +0.240 | +1.693 | -0.489 |
| `controlrepeat` / `repeat` | +0.632 | +0.426 | -0.474 | -0.457 |
| `controlthird` / `third` | +0.598 | +0.323 | -0.098 | -0.507 |
| `controlfourth` / `fourth` | +0.558 | +0.243 | -1.031 | -0.495 |

The [camera trace](docs/data/trunk40/inputs.csv) records 380 relative updates per pan. Each of these eight pans lasted **5.320135–5.320154 seconds** between markers. This round used absolute deadlines to avoid accumulating the delay after each input. In this group the [landmark checks](docs/data/trunk40/landmarks.csv) caught a menu covering the first control’s starting view and two endpoints outside the 20-pixel horizontal limit. We moved every menu and response check after the pan, then repeated the affected launches. For a sensitivity check, adding back the two endpoint misses gives **+0.84%** at rest and **+0.45%** in motion. The menu-obstructed run remains excluded. See [rejected attempts](docs/data/trunk40/exclusions.csv).

### Response and HUD

The median time from relative mouse input to a changed XWayland image was **75.89 ms on .26** and **74.73 ms on .40**. The p90 readings were 86.51 and 86.10 ms. The existing filter accepted 73 of 80 and 65 of 80 inputs respectively. Some early changes could be background animation. Excluding all accepted readings below 15 ms as a sensitivity check gave 76.27 and 75.06 ms. Different rejection rates, short readings and run-to-run variation make a latency improvement uncertain. This probe ends before the panel. [All response trials](docs/data/trunk40/response.csv)

In **1,698 samples** inside the eight pan windows the red area in the health-bar patch remained at full coverage. The [end frames on .26](docs/images/rev40-pan26.webp) and [.40](docs/images/rev40-pan40.webp) show a legible HUD. The patch check can catch a missing bar. It cannot rule out brief trails around weapons, the compass or moving text.

## Evidence for simultaneous operation

[![The OptiScaler control panel on the fourth .40 launch](docs/thumbs/rev40-host.webp)](docs/images/rev40-host.webp)

The fourth accepted .40 launch ties the [provider log](docs/data/enabler-logs/4.11.0.40/2026-12-24/t40-fourth/dlss-enabler.log) to the `fourth.stable` samples. The validation used game settings, loaded modules, diagnostic output, GPU queries, ray-tracing counters and captures from that process.

1. Unreal Engine rendered the scene with hardware RT. The 30-second interval had **4,168 top-level acceleration structure builds** and **2,084 direct ray calls**. The no-generation control calibrates two builds per rendered frame in this scene.
2. DLSSNR-AMD v0.1.1-alpha-hotfix evaluated one optimized FP8 pass in the OptiScaler ASI route, using Vulkan through Wine. The model was `CC_SMALL_FP8_OPTIMIZED`, Quality, with frame reuse disabled. The one saved `Layer1` agreed with the base RenoDX settings. Runtime diagnostics placed the pass **before reconstruction at 1705 × 960**. The [neural trace](docs/data/trunk40/neural.csv) contains **2,085** evaluations, with a median **2.259 ms** of network work and **2.343 ms** total. Counters can differ by a frame at interval boundaries.
3. [OptiScaler](docs/images/rev40-host.webp) showed active FSR 4.1.2 FP8 reconstructing DLSS Quality input to 2560 × 1440. The local provider took precedence over the Proton environment setting.
4. Native Streamline DLSS-G supplied the game input. One headless Artur provider reported .40 with GhostBuster 3.7. The primary profile requested two interpolated frames, with dynamic MFG disabled. The measured ratio was **2.99952 Vulkan present intervals per inferred render**. The module trace showed no second replacement or independent Unreal FSR interpolation thread.

These observations support the processing order. They do not trace a single image through the display’s physical scanout. The [startup log](ENABLER_LOGS.md) establishes initialization. It contains no performance measurements.

### F6 image check

In `fourth`, F6 reduced timed neural evaluations to **zero** and restored **59** in the first sampled second after re-enabling. Compare the [initial frame](docs/images/rev40-initial.webp), [off frame](docs/images/rev40-off.webp) and [restored frame](docs/images/rev40-on.webp). The mean absolute RGB change on the tank was **9.602 levels** out of 255 between initial and off, versus **0.516** between initial and restored. The corresponding deck-vent values were 5.224 and 0.731. These differences establish a visible change. They do not score image preference.

Every matched launch passed the GPU toggle check. Only **three of eight** also passed the fixed-region image check. XWayland sometimes returned identical pixels across a toggle or the view shifted after the response probe. The comparison consistently uses the second off and second restored capture. The [checks file](docs/data/trunk40/checks.json) preserves earlier readings and flags inconclusive sets. Later diagnostic runs added intervening region reads after performance sampling. No F5 or F7 comparison capture was used.

## Does the memory difference survive with the overlay off?

The four controls below used the same host configuration as the installed .26 game. The OptiScaler FPS overlay and file logging were off. Measurement probes stayed active. We ran **.26, .40, .40, .26** and sampled a single AMDGPU client for the game at 4 Hz. Matching the RX 9070 XT by PCI address excluded the integrated GPU.

| Overlay off | Still FPS | Pan FPS | Peak card GiB | Client still GiB | Client pan GiB | Pan FB/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| .26 overlay off 1 | 69.01 | 67.54 | 9.21 | 6.633 | 6.747 | 69.69 |
| .40 overlay off | 69.59 | 67.77 | 8.72 | 6.113 | 6.234 | 70.07 |
| .40 relaunch | 69.56 | 67.86 | 8.69 | 6.105 | 6.221 | 70.26 |
| .26 overlay off 2 | 68.97 | 67.50 | 9.22 | 6.622 | 6.746 | 69.23 |

The average of the two per-launch median resident VRAM readings was **6.628 GiB on .26 and 6.109 GiB on .40** (-0.519 GiB). During motion the readings averaged 6.746 and 6.228 GiB. The [client counter trace](docs/data/trunk40/client.csv) and the separate [adapter readings](docs/data/trunk40/gpu.csv) measure different scopes. These samples do not identify the individual buffers or establish a cause inside the provider.

This group averaged **68.99 → 69.58 rendered FPS** stationary and **67.52 → 67.81** in the pan. The [comparison CSV](docs/data/trunk40/comparison.csv) keeps both overlay states separate.

## The graphics controls

| Profile | Still FPS | Pan FPS | Presents/s | FB/s | NR ms | Card GiB | Response ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 43.36 | 42.39 | 86.75 | 4.63 | — | 8.75 | — |
| Original repeat | 43.45 | 42.52 | 86.94 | 4.43 | — | 8.63 | 111.52 |
| FSR4 Quality | 95.74 | 93.66 | 95.74 | 95.74 | — | 7.69 | 47.31 |
| Quality + NR | 76.72 | 74.86 | 76.72 | 76.72 | 2.334 | 8.04 | — |
| Quality + 3× | 84.60 | 82.42 | 253.77 | 44.58 | — | 8.35 | 57.62 |
| Quality + NR + 3× | 69.59 | 67.95 | 208.86 | 70.52 | 2.336 | 8.82 | 74.38 |
| Full + RT shadows | 66.28 | 64.69 | 198.86 | 67.69 | 2.351 | 8.78 | — |
| Full at Native | 39.55 | 38.17 | 118.68 | 40.51 | 4.937 | 9.69 | 135.95 |
| NR after FSR4 | 58.17 | 56.96 | 174.49 | 59.62 | 5.010 | 8.87 | 94.78 |

The first seven profiles in the [matrix](docs/data/trunk40/matrix.csv) repeat the original study. Each is a separate launch. This table also shows a second run of the original and a placement change. The full row here is the first matched .40 run. Still FPS and pan FPS count renders. The remaining columns are stationary measurements except for the separate input response probe. A dash in that column means fewer than 16 of 20 inputs passed the fixed filter. All trials remain in the [response data](docs/data/trunk40/response.csv). NR is total GPU time per evaluation, including routing.

[FSR4 Quality alone](docs/images/rev40-watermark.webp) established the no-generation render ratio. [NR Control](docs/images/rev40-neural.webp) confirmed FP8 Quality and pre-upscale placement with generation disabled. The [3×-only control](docs/images/rev40-generator.webp) had no neural evaluations. Compare the [normal profile](docs/images/rev40-before.webp), [ray-traced shadows](docs/images/rev40-shadows.webp), [Native](docs/images/rev40-native.webp) and [post-upscale NR](docs/images/rev40-after.webp) in the [interactive viewer](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/#compare).

[Processing after reconstruction](docs/images/rev40-post-control.webp) ran at 2560 × 1440, increasing the median neural time from **2.336 to 5.010 ms**. The Native test also ran NR at output resolution but kept the pass ahead of reconstruction. Native here uses DLAA input into FSR4 at 1:1. The original profile instead used the game’s Native FSR with built-in frame interpolation, RT shadows and 20% blur. Its exact FSR version was unverified. Those multiple changes prevent a provider-only comparison to the original.

**For a 60 FPS rendering target, use Quality with NR before FSR4.** The .40 matched pans averaged 67.87 rendered FPS. Moving NR after FSR4 lowered that to 56.96 FPS, and Native reached 38.17. The camera-response median at Native was 135.95 ms. Hardware RT shadows are viable in this room at 64.69 rendered FPS in motion. They leave less margin for a busier area. The ratio of direct ray calls per render increased from about one to two with the shadow option. I would leave it off for a general profile.

The placement comparison shows changes on the lit floor, around the doorway and on the cargo. The illuminated displays animate between runs. A pixel difference includes those changes and says little about temporal stability. The [full-size pairs](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/#compare) let readers decide whether the extra GPU time is worthwhile.

Two FSR4-only launches and two 3×-only launches missed the endpoint check. Both controls passed on their final permitted repeat. The 3× control added a 1.41-second pause **between** the stationary window and the pan. The 380 commands and deadlines stayed fixed. A second image one second after each accepted endpoint placed both landmarks within three pixels of the reference. In the [excluded attempts](docs/data/trunk40/exclusions.csv), FSR4 alone still rendered 95.77–96.29 FPS at rest and the 3× control rendered 84.59–84.63. Those values agree closely with the accepted stationary results. None of these single-feature trials enter the .26 vs .40 pairs.

The first shadow attempt rendered 66.26 FPS at rest and 64.61 in motion. Its worst horizontal offset was 21 pixels. A repeat after a 1.41-second pause between phases passed at five pixels. The same 20-pixel horizontal limit applied to every scored pan.

## What reached the display?

**120–144 distinct visible FPS remains unverified.** The measured refresh was 143.91 Hz. The [display audit](docs/data/trunk40/delivery.csv) connects three different points in the pipeline to the same event windows.

| Sample | Render FPS | Presents/s | MSC/s | FB/s | Short gaps | Max FB gap, ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline.pan | 42.39 | 84.78 | 81.76 | 43.32 | 0.00% | 27.80 |
| baseline.stable | 43.36 | 86.75 | 52.97 | 4.63 | 0.00% | 2383.43 |
| baselineagain.pan | 42.52 | 85.05 | 81.39 | 44.45 | 0.00% | 27.80 |
| baselineagain.stable | 43.45 | 86.94 | 52.47 | 4.43 | 0.00% | 2293.10 |
| controlfourth.stable | 68.94 | 206.82 | 138.27 | 70.32 | 66.68% | 62.54 |
| fourth.pan | 67.68 | 203.22 | 139.85 | 68.10 | 66.70% | 48.64 |
| fourth.stable | 69.50 | 208.47 | 138.83 | 70.10 | 66.69% | 62.54 |
| mfg.pan | 82.42 | 247.65 | 165.22 | 82.69 | 73.18% | 41.69 |
| mfg.stable | 84.60 | 253.77 | 91.60 | 44.58 | 79.84% | 55.59 |
| relaunch.stable | 69.56 | 208.66 | 139.10 | 71.09 | 66.76% | 34.74 |
| trunk.stable | 69.59 | 208.73 | 138.97 | 70.95 | 66.69% | 55.59 |

- **Presents/s** counts successful Vulkan presentation intervals. A short gap is shorter than one display period, about 6.95 ms.
- **MSC/s** counts distinct XWayland media stream counter values from non-skipped completions per second. Several calls can share a counter.
- **FB/s** counts observed primary framebuffer ID changes on DP-2 per second. Max FB gap uses consecutive observed changes. Framebuffer IDs cannot identify every visible image.

In the fourth .40 stationary interval, **6,251 present intervals**, **4,165 distinct XWayland counters** and **2,103 framebuffer changes** all came from one 30-second sample. About two thirds of the present intervals were shorter than a refresh period. The game generated frames, yet the DP-2 counter remained close to the rendering rate.

The original profile demonstrates the limitation. The two accepted stationary windows rendered **43.36 and 43.45 FPS** while the primary framebuffer ID changed only **4.63 and 4.43 times/s**. The corresponding pans showed **43.32 and 44.45 changes/s**. The display probe missed zero vblanks in all four intervals. A third launch, rejected for 25 pixels of endpoint drift, had 4.53 changes/s at rest and 43.83 in motion. Only two framebuffer IDs appeared in each stationary baseline. In a different profile, `mfg.pan`, the XWayland reading even exceeded the 143.91 Hz output rate. Neither counter can be converted directly to visible FPS.

## Gameplay and relaunch

| Activity | Seconds | Rendered FPS | Presents/s | Ratio | FB/s | NR ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stationary | 30.00 | 69.59 | 208.73 | 3.000 | 70.95 | 2.346 |
| Pan | 5.32 | 67.77 | 203.49 | 3.003 | 70.07 | 2.344 |
| Walk through the door | 9.40 | 64.19 | 192.78 | 3.003 | 62.06 | 2.346 |
| Dialogue | 10.76 | 64.04 | 192.31 | 3.003 | 35.98 | 2.362 |
| Reloaded scene | 10.10 | 69.60 | 208.90 | 3.001 | 71.31 | 2.347 |
| Relaunch · still | 30.00 | 69.56 | 208.66 | 3.000 | 71.09 | 2.339 |

The overlay-off .40 run (`trunk`) loaded the same save, opened [NR Diagnostics](docs/images/rev40-diagnostics.webp) and showed [a live layer](docs/images/rev40-status.webp) at 1705 × 960. The sampled Status frame showed 2.26 ms of network work and 0.08 ms of processing. Some other captures showed no active layer at that instant. The local FG field in NR Control can read Off with this host route. [OptiScaler’s controls](docs/images/rev40-flags.webp), the [game settings](docs/images/rev40-graphics.webp), the [ray-tracing menu](docs/images/rev40-rt.webp) and the time series together establish the active profile.

The first F6 toggle produced **0 then 60** timed evaluations in the off and restored windows. After the response probe and menu checks, a small camera correction aligned the starting view for the separate walk. It occurred outside every scored pan. The game moved through the door to Niles Abara, with **64.19 rendered FPS during traversal** and **64.04 in dialogue**. The [off](docs/images/rev40-face-off.webp) and [restored](docs/images/rev40-dialogue.webp) dialogue frames show readable replies. Head movement and animation prevent a fixed-pixel comparison. The second F6 test recorded **0 then 58** evaluations. No dialogue option was selected.

Loading the original save through the pause menu returned both tracked landmarks to their initial coordinates in the [reloaded scene](docs/images/rev40-reload.webp). The game returned to the title and quit through its menu. The [relaunch log](docs/data/enabler-logs/4.11.0.40/2026-12-24/t40-relaunch/dlss-enabler.log) belongs to a separate process. All measured launches started a new game process. The shader caches were kept warm, so this measures process startup with an existing cache.

## What changed on the GPU?

Separate timestamp runs used the order **.26, .40, .40, .26**. Each value is the mean of two launch medians, in milliseconds. We paired Vulkan timestamps around the observed optical-flow sequence and the two following interpolation sequences. The sum is formed per complete sample before taking the median. Lower times indicate less GPU work in the measured interval.

| GPU interval | .26 ms | .40 ms | Change |
| --- | ---: | ---: | ---: |
| Stationary · Optical flow | 0.11733 | 0.11771 | +0.32% |
| Stationary · Interpolation pair | 0.72582 | 0.59008 | -18.70% |
| Stationary · All three | 0.84142 | 0.70703 | -15.97% |
| Alternating pan · Optical flow | 0.12810 | 0.12859 | +0.38% |
| Alternating pan · Interpolation pair | 0.76636 | 0.69271 | -9.61% |
| Alternating pan · All three | 0.89280 | 0.82111 | -8.03% |
| Continuous turn · Optical flow | 0.12724 | 0.12786 | +0.49% |
| Continuous turn · Interpolation pair | 0.76463 | 0.69080 | -9.66% |
| Continuous turn · All three | 0.89094 | 0.81878 | -8.10% |

In the pan, two interpolation passes took **9.61% less GPU time** on .40, saving **0.074 ms per rendered frame** in those passes. Both comparisons agreed. The first measured 0.76424 → 0.69250 ms and the reverse-order pair 0.76848 → 0.69292 ms, expressed as .26 → .40. The reduction was 18.70% stationary and 9.66% in the continuous turn. Optical flow changed by +0.38% in the pan. A fraction of a millisecond saved inside interpolation is consistent with the much smaller change in the whole frame.

The four passes through the test produced 26,751 individual validated GPU intervals, including work between scored segments. After checking consecutive optical-flow and interpolation groups and trimming 100 ms from both ends of each measurement, **6,484 complete triplets** entered the analysis. An earlier .26 attempt finished 23 pixels from the start and is excluded.

The second interpolation pass began with the same kernel on both versions, but its grid changed from **214 × 120 to 40 × 23**. Matching only the old dimensions would have skipped that interval. The [sequence audit](docs/data/trunk40/cycle.csv) shows 21, 16 and 13 dispatches in the three timed regions on both builds. Six dispatches in the two interpolation regions changed grid size. These observations do not isolate the cause of the improvement.

The [per-sample durations](docs/data/trunk40/dispatch.csv) and [dispatch shapes](docs/data/trunk40/dispatch.json) allow independent recomputation. The intervals exclude gaps between command buffers and other GPU work outside the markers. Diagnostic processes supplied no gameplay FPS samples.

## Motion, HUD and latency mode

| Diagnostic | Shaders | Dispatches per cycle | Whole cycles | Warp dispatches | Distinct strips |
| --- | ---: | ---: | ---: | ---: | ---: |
| gb26 | 23 | 54 | 329 | 0 | 320 |
| gb40 | 23 | 54 | 331 | 0 | 320 |
| default | 19 | 46 | 330 | 0 | 320 |
| warp | 19 | 46 | 329 | 0 | 320 |
| text | 19 | 46 | 330 | 0 | 320 |
| module | 19 | 46 | 329 | 0 | 320 |

The `gb26` and `gb40` probes used the retained flags (`0x10100000`). Each observed **320 distinct 1536 × 16 strips** on consecutive Vulkan presents while the camera turned in one direction. Each window contained 212 TLAS builds and 106 direct ray calls. The neural query count was 107 on .26 and 106 on .40.

On .40, **311 of the 319 transitions** moved three pixels horizontally and the other eight moved four pixels in the same direction. Aligning the strips reduced the median absolute green-channel difference from 5.08 to 0.86 on a 255-point scale. On .26 the counts were 299 and 20, and the difference fell from 5.13 to 0.89. The consistent displacement supports intermediate scene motion. A changed hash alone could be caused by noise. These narrow strips cannot measure ghosting across the whole image or show which frames the monitor displayed. The readback disturbed timing, so its FPS is excluded.

A first .26 diagnostic recorded the provider dispatches but lacked image readback in the diagnostic build. It has its own [log](docs/data/enabler-logs/4.11.0.26/2026-12-24/t40-readback/dlss-enabler.log) and [exclusion](docs/data/trunk40/exclusions.csv). Both retained motion runs used the same corrected layer. The timed GPU and ordinary gameplay tests used different layers without image copies.

Both builds used GhostBuster 3.7. On .40, the retained flags yielded 54 labeled dispatches per cycle versus 46 under the defaults. This shows a change in GPU work without establishing how much ghosting was removed. The [full probe summary](docs/data/trunk40/probes.json) and [per-transition data](docs/data/trunk40/motion.csv) keep the experiments separate.

| .40 profile | Render FPS | Pan FPS | Ratio | Client response, ms | Pan FB/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Explicit flags | 69.59 | 67.95 | 3.001 | 74.38 | 70.36 |
| Host defaults | 69.28 | 67.31 | 3.000 | — | 69.42 |
| Latency request | 69.20 | 67.33 | 3.000 | 75.20 | 68.75 |
| Latency repeat | 69.23 | 67.52 | 3.001 | 75.13 | 68.19 |
| Defaults repeat | 69.26 | 67.40 | 3.001 | 75.29 | 69.32 |

For the two .40 defaults runs and two latency requests, the order was default, request, request, default. The optional INI set `OverdriveMode=3` with automatic dispatch flags. The [default log](docs/data/enabler-logs/4.11.0.40/2026-12-24/t40-standard/dlss-enabler.log) and [request log](docs/data/enabler-logs/4.11.0.40/2026-12-24/t40-latency/dlss-enabler.log) show different startup paths.

The default profile averaged 69.27 FPS at rest and 67.35 in motion. With the request those figures were 69.21 and 67.42 FPS. The initial default run had 15 valid response samples out of 20. The accepted repeat had 18. A separate attempt had 13 and missed the endpoint by 27 pixels, so it stays in the [exclusion record](docs/data/trunk40/exclusions.csv). Across the two accepted processes per profile, 33 of 40 default inputs and 35 of 40 requested-mode inputs met the individual filter. Pooled medians were 75.29 and 75.13 ms respectively. This is too little separation to claim reduced latency.

Three separate .40 motion probes tried the numeric request next to the executable (`warp`), `Overdrive=latency` there (`text`), and both entries next to the headless module (`module`). All three reported hybrid initialization. The [anonymized dispatch trace](docs/data/trunk40/cycle.csv) matched the default in all 46 positions, including grid and command-buffer order. None dispatched a shader from the set of seven candidates identified by warp-related resource names. This filter can miss implementations without those names.

**Warping was not verified.** I would keep the explicit flags and leave the optional latency request out of the headless profile. The trials do not test a full standalone Enabler installation.

## Reproduction

Use the [data guide](DATA.md) for the route, coordinate checks, physical storage units and counter definitions. The [screenshot map](docs/data/trunk40/captures.csv) joins each new image to its original process. The [versioned logs](ENABLER_LOGS.md) preserve startup lines with paths, times and identifiers removed. The [runbook](RUNBOOK.md) documents the tested inputs, setup and rollback. The [portable guide](BENCHMARK.md) adapts the experiment to another game.

From a checkout with Python 3.11 or later, run the following commands. The last command also needs ImageMagick 7 with WebP.

```bash
python3 scripts/replay.py
python3 scripts/enabler_logs.py
python3 scripts/compare_captures.py --build 40 --all
```
