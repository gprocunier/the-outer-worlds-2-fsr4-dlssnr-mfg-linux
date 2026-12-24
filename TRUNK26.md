# DLSS Enabler 4.11.0.26 on the RX 9070 XT

[Installed 4.11.0.26 log](docs/data/enabler-logs/4.11.0.26/2026-12-24/trunk/dlss-enabler.log) · [Relaunch log](docs/data/enabler-logs/4.11.0.26/2026-12-24/relaunch/dlss-enabler.log) · [All redacted logs](ENABLER_LOGS.md)

**24 December 2026 UTC · The Outer Worlds 2 · 2560 × 1440 · 143.91 Hz**

The update reduced interpolation time by **21.3% during camera movement**. That saved about **0.21 ms** in a frame that took roughly 15 ms to render. In the game, the camera pan went from **66.09 to 66.87 rendered FPS**. Stationary performance was effectively unchanged. The scripted pans differed slightly in duration, which limits the gameplay comparison. Neither camera response nor display delivery showed a clear benefit.

The comparison uses the previous installed build, 4.11.0.25 TRUNK. The supplied release notes describe gains relative to 4.10.2. These measurements isolate the newer change from .25 to .26. They cannot test the claim against 4.10.2 or establish a speedup for other games.

## What changed between builds

The tests used the same save aboard the Incognito on Steam build 27313734 with Side Effects Guaranteed mounted. Each run used Fedora 45 KDE Wayland, kernel 7.3.10, Mesa RADV 26.3.2, GE-Proton11-17, a Ryzen 9 9950X3D2, 96 GB DDR5 and the same 16 GiB RX 9070 XT. The gameplay comparisons kept all of the following byte-identical across the two versions.

- Game executable and saved graphics preferences
- OptiScaler proxy and configuration
- OptiPatcher and Vulkan DLSSNR-AMD ASI plugins
- Neural configuration, including the saved layer

Only the headless provider changed. The [file hashes](THIRD_PARTY.md) identify the tested archives and DLLs. Both DLLs were unsigned and the publisher could not be independently authenticated. Both exposed the same 688 export names and ordinals. In-game logs and the active module trace verified which version ran.

## Matched gameplay

The order was .25, .26, .26, .25. Each fresh process loaded the same copied save. Both versions used GhostBuster 3.7 with antighosting and Ignore UI texture enabled. The comparison averages the two run values for each build. The installed tests, default flags, latency request, GPU probes and motion readbacks were separate.

| Measure | 4.11.0.25 | 4.11.0.26 |
| --- | ---: | ---: |
| Stationary rendered FPS | 68.84 | 68.96 |
| Pan rendered FPS | 66.09 | 66.87 |
| Pan duration, s | 5.749 | 5.687 |
| Pan FPS in each run | 66.10, 66.08 | 66.84, 66.89 |
| Stationary Vulkan presents/s | 206.56 | 206.89 |
| Stationary DP-2 framebuffer changes/s | 69.90 | 70.16 |
| Pan DP-2 framebuffer changes/s | 63.68 | 65.53 |
| Stationary present gap p99, ms | 13.79 | 13.80 |
| Median neural work, ms | 2.344 | 2.346 |
| Peak whole-device VRAM, GiB | 9.21 | 9.25 |
| Camera response median by run, ms | 85.56, 76.36 | 85.79, 75.92 |

The stationary mean rose by 0.18%, less than the spread between the .25 runs. The measured pan rate was 1.17% higher on .26. Both .26 passes had higher FPS than either .25 pass. Two runs per build in one interior give limited evidence about other scenes.

**The pan duration also changed.** The [recorded leg times](docs/data/route-legs.csv) show that the same 380 requested inputs took 5.749 seconds on .25 and 5.687 seconds on .26, a 1.07% reduction. Both .25 runs covered 379 inferred render intervals. The .26 runs covered 380 and 379. The script waited after each input and its overhead varied. The rate difference is descriptive. We cannot separate a version effect from changes in the delivered camera motion with this comparison alone.

The camera response probe measured the time from injected input to a changed XWayland image. The first pair differed by +0.24 ms and the second by −0.44 ms. Pooling 37 accepted inputs per version gives medians of 76.42 and 85.33 ms. Two .25 readings were unusually short at 3.75 and 4.32 ms. Excluding both gives 76.43 ms. These results are sensitive to which frame is sampled and exclude physical input and panel delay.

## Where the GPU time went

In four more launches, a diagnostic Vulkan layer timed three compute sequences per game frame. In this separate test the mean pan durations were 5.420 and 5.418 seconds. Continuous turns took 4.943 and 4.942 seconds. The two builds differed in mean duration by less than 0.06% for both movements. The 21 optical-flow dispatches retained their dimensions and order. The two interpolation sequences went from 19 + 16 labeled dispatches to 16 + 13. Each table entry averages two independent run medians. The interpolation medians use the sum of the two intervals for each rendered frame.

| GPU work | .25, ms | .26, ms | Change |
| --- | ---: | ---: | ---: |
| Interpolation, stationary | 0.76533 | 0.73140 | −4.4% |
| Interpolation, alternating pan | 0.97724 | 0.76867 | −21.3% |
| Interpolation, continuous turn | 0.97362 | 0.76670 | −21.3% |
| Optical flow, stationary | 0.11716 | 0.11732 | +0.1% |
| Optical flow, alternating pan | 0.12827 | 0.12883 | +0.4% |
| Optical flow, continuous turn | 0.12714 | 0.12730 | +0.1% |

During the pan the first interpolation interval fell from 0.53262 to 0.44024 ms and the second from 0.44500 to 0.33025 ms. Optical flow and both interpolation intervals together fell from 1.10491 to 0.89637 ms. These are bounded GPU timings. They exclude work outside the selected dispatches and gaps between command buffers. The [method](DATA.md) describes the marker boundaries, trimming and validation. Download the [GPU readings](docs/data/trunk26/dispatch.csv) and [per-run distributions](docs/data/trunk26/dispatch.json).

The [December 22 test](ENABLER.md) found faster optical flow when moving from 4.9 to .25. The additional savings measured here came from interpolation.

## Graphics matrix

The first seven rows repeat the original matrix. The final row moves the neural pass after reconstruction. All tested configurations used hardware ray tracing. The original used Native FSR with AMD frame interpolation, ray-traced shadows and 20% motion blur. The remaining profiles used Very High and zero blur.

| Profile | Render FPS | Pan FPS | Presents/s | FB/s | NR ms | GiB | Response ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 43.41 | 42.54 | 86.83 | 44.27 | — | 8.68 | 111.74 |
| FSR4 Quality | 96.12 | 92.88 | 96.12 | 96.10 | — | 7.70 | 81.65 |
| Quality + NR | 76.70 | 74.49 | 76.70 | 76.69 | 2.339 | 8.05 | 104.42 |
| Quality + 3× | 83.82 | 81.65 | 251.49 | 84.84 | — | 8.91 | 59.39 |
| Full .26 | 68.93 | 66.84 | 206.84 | 69.99 | 2.348 | 9.24 | 85.79 |
| Full + RT shadows | 65.77 | 63.89 | 197.30 | 66.35 | 2.358 | 9.33 | 89.55 |
| Full at Native | 39.12 | 38.13 | 117.36 | 39.91 | 4.934 | 10.09 | 152.73 |
| NR after FSR4 | 57.72 | 56.22 | 173.15 | 58.87 | 5.009 | 9.38 | 95.53 |

Each row represents one stationary 30-second measurement, a separate camera pan and a response test. FB/s counts changes in the primary framebuffer ID on DP-2. NR ms is the median GPU duration including routing. GiB is peak device-wide VRAM. Response is the median delay to an XWayland image change. The measurements are sensitive to presentation timing and background work. [Download the full matrix](docs/data/trunk26/matrix.csv) or [inspect the response trials](docs/data/trunk26/response.csv).

The [original scene](docs/images/rev26-original.webp) and the [Quality-only control](docs/images/rev26-watermark.webp) establish the baseline and the upscaler. The watermark identified local FSR 4.1.2 Quality and the host showed FP8 active. With generation off, the control produced 5,766 top-level acceleration structure builds across 2,883 present intervals. This calibrated two builds per rendered frame in this scene. [NR alone](docs/images/rev26-neural.webp) added a single optimized FP8 pass, with 2,301 GPU evaluations. [Generation alone](docs/images/rev26-generator.webp) produced 3.000 presents per render without neural work.

### Where to run the neural pass

Running [before FSR4](docs/images/rev26-before.webp) at 1705 × 960 took 2.35 ms. Running [after FSR4](docs/images/rev26-after.webp) at 2560 × 1440 took 5.01 ms. The latter lowered the render rate by 11.21 FPS. [Native](docs/images/rev26-native.webp) also ran at full neural resolution. Both full-resolution choices fell below 60 rendered FPS.

At full size, the parallel deck vents, two floor fasteners and the rings on the tank were distinct in all three captures. Native showed more fine texture on the curved pipe at the right. Both full-resolution variants made the worn upper rim of the grille more pronounced. The pre-upscale pass preserved the main details and kept the render rate above 60 FPS.

### How much did the still image change?

Each entry gives the mean absolute difference per RGB channel against the first .26 Quality image, on a 0–255 scale. Smaller numbers indicate a closer match to that image. They say nothing about which picture looks best.

| Capture | Barrel bases | Tank | Deck vents |
| --- | ---: | ---: | ---: |
| [Repeat with identical settings](docs/images/rev26-repeat.webp) | 0.695 | 0.487 | 0.815 |
| RT shadows enabled | 0.705 | 0.605 | 0.762 |
| Native | 3.495 | 2.956 | 3.190 |
| After FSR4 | 2.671 | 3.858 | 2.713 |

At the barrel bases, turning shadows on changed the image about as much as repeating the same settings. The small difference in this area gives little reason to spend more GPU time here. Lighting in other areas can change that trade-off. The [capture replay](scripts/compare_captures.py) measures the same three regions in the lossless images.

The [ray-traced shadow test](docs/images/rev26-shadows.webp) doubled the direct ray calls per render from one to two and reached 65.77 FPS. It gave up 3.16 rendered FPS while stationary and 2.95 FPS during movement. We kept shadows off for the extra headroom and retained hardware RT.

### The saved layer matters

NR Control had written a numbered layer since the last test. The [hotfix parser](https://gitlab.com/mochizuki0323/DLSSNR-AMD/-/blob/94190508acf079c8aa330c7bd2d778fdc0ca24b9/linux/src/pe/nr_pe_config.cpp#L1432-1476) uses the first numbered layer when one exists with `[NRControl] Layers=0`. The saved `[Layer1]` mirrored all 121 applicable RenoDX fields, with `Processing=RenoDX` and `Placement=before`. The update preserved that file byte for byte. The post-upscale experiment changed the saved placement and the global hook together in the disposable copy. The [post-upscale menu](docs/images/rev26-post-control.webp) shows the selected placement. Its instantaneous layer count was zero on that present. The GPU log confirmed actual 2560 × 1440 evaluations at the render rate.

## GhostBuster and the HUD

With the host’s default flags, Enabler still reported GB 3.7. The raw value was `0x10000000`. The retained profile added the antighosting bit `0x00100000`, leaving Ignore UI texture enabled, HUD interpolation off and debug tint off. The resulting value was `0x10100000`. The [host menu source](https://github.com/optiscaler/OptiScaler/blob/a1e0e19335c1da2366d12ee2fdb9276daec7d080/OptiScaler/menu/menu_common.cpp#L6816-L6834) identifies the bits.

| Diagnostic pan | Distinct Enabler compute shaders | Labeled dispatches per complete cycle | Complete cycles |
| --- | ---: | ---: | ---: |
| .25 with antighosting | 25 | 60 | 332 |
| .26 with antighosting | 23 | 54 | 337 |
| .26 defaults | 19 | 46 | 336 |

The default .26 trial rendered 68.84 FPS. The two antighosting trials averaged 68.96 FPS. The [separate probes](docs/data/trunk26/probes.json) show that the setting changed the executed work. The gameplay trials show little difference in performance.

In the separate .25 and .26 motion tests with antighosting enabled, each run produced **320 distinct strips on 320 consecutive presents**. The scene shifted left by three pixels on 310 transitions and by four pixels on nine. Each sequence overlapped 210 top-level structure builds, 105 direct ray calls and 106 neural evaluations. This supports actual intermediate motion before compositing. The readback affected timing, so none of these frames contributed to the FPS measurements.

After compensating for the horizontal shift, the median green-channel error fell from 0.849 to 0.800 levels per pixel. That statistic measures local agreement within the 1536 × 16 strip. It cannot distinguish sharper interpolation from blur or establish a reduction in ghosting. The [pan on .25](docs/images/rev26-pan25.webp) and [pan on .26](docs/images/rev26-pan26.webp) kept the radar and health bar visible. No sustained HUD loss was apparent in the reviewed scenes. Brief trails, weapon motion and behavior in other games remain untested.

## Did the latency request enable frame warping?

For the experimental latency mode, the [earlier settings reader](https://github.com/artur-graniszewski/dlss-enabler-main/blob/62d32511805396d284bf5d60478f964d0ba8d228/Utils/SettingsPersistence.cpp#L505-L510) and [mode list](https://github.com/artur-graniszewski/dlss-enabler-main/blob/62d32511805396d284bf5d60478f964d0ba8d228/Utils/OverdriveController.h#L29-L35) identify `[Performance] OverdriveMode=3`. The [persistence code](https://github.com/artur-graniszewski/dlss-enabler-main/blob/62d32511805396d284bf5d60478f964d0ba8d228/Utils/SettingsPersistence.cpp#L378-L386) also gives a reason to test the module directory. This older public source informed the experiments. It does not establish what the private TRUNK build implements.

The initial test placed the numeric setting in the executable directory. Two follow-ups used the release-note spelling, `Overdrive=latency`, there and then both keys together beside the headless module. Each test used default flags and a single provider in the disposable copy. The missing-INI warning cleared, but no warp-specific dispatch was observed. All three traces contained the same 19 matched Enabler compute shaders as the default. None matched the seven warp-related candidates identified locally in .26.

The default trial measured 68.84 rendered FPS with a 75.95 ms median response. With the numeric request it measured 68.83 FPS and 76.29 ms. Each had 20 accepted inputs. This is insufficient evidence that the headless host applied the requested mode. The probe cannot rule out other implementations. The temporary settings were removed. No extra loader or latency override was installed.

## Installed game and relaunch

Only `OptiScaler/dlss-enabler-headless.dll` changed among managed game files. The two launches used the actual Steam game directory, an isolated Proton prefix and cloned saves. They used the regular graphics configuration with additional process-local measurement tools. Neither launch cleared driver caches.

| Stationary 30-second window | First launch | Relaunch |
| --- | ---: | ---: |
| Rendered FPS | 68.92 | 68.89 |
| Vulkan presents/s | 206.87 | 206.67 |
| Presents per render | 3.001 | 3.000 |
| DP-2 framebuffer changes/s | 69.97 | 69.84 |
| Timed neural evaluations | 2,069 | 2,067 |
| Median neural GPU time, ms | 2.341 | 2.336 |
| Neural interval p50 / p99, ms | 14.50 / 14.96 | 14.51 / 14.97 |
| Vulkan gap p50 / p99, ms | 3.59 / 13.92 | 1.14 / 13.93 |
| Framebuffer gap p50 / p95, ms | 13.90 / 20.85 | 13.90 / 20.85 |
| Peak whole-device VRAM, GiB | 9.24 | 9.24 |

### What executed together

1. [Very High](docs/images/rev26-rt.webp) kept hardware RT enabled and ray-traced shadows off. [Game settings](docs/images/rev26-graphics.webp) showed 2560 × 1440, DLSS Quality input, DLSS-G 3× and 0% motion blur. The first window recorded 4,134 top-level structure builds and 2,067 direct ray calls.
2. [NR Control](docs/images/rev26-status.webp) identified RenoDX before reconstruction at 1705 × 960. DLSSNR-AMD v0.1.1-alpha-hotfix ran `CC_SMALL_FP8_OPTIMIZED` at Quality with one pass and reuse disabled. The median network took 2.257 ms, with 2.341 ms including routing. [Diagnostics](docs/images/rev26-diagnostics.webp) recorded the evaluation history.
3. [OptiScaler](docs/images/rev26-host.webp) showed FSR 4.1.2 with FP8 active, reconstructing to 2560 × 1440. The native DLSS-G input fed one headless Enabler 4.11.0.26 provider. [Active flags](docs/images/rev26-flags.webp) included GhostBuster 3.7 antighosting and Ignore UI texture. The first run counted 6,204 successful Vulkan present intervals across 2,067 inferred renders. A separate moving-image test confirmed intermediate motion before compositing.
4. The RX 9070 XT swapchain, GPU query timings, real-frame counts, configuration, active modules and images agree on this processing order. They do not establish exact scheduling between asynchronous GPU queues.

F6 reduced measured evaluations to zero in each disabled interval. The first measured second after restoration recorded 60 on the initial launch and 61 on relaunch. Compare [off](docs/images/rev26-off.webp) and [restored](docs/images/rev26-on.webp). The tank region differed by 9.74 RGB levels between on and off and 0.54 between on and restored. The screenshot-pair key, F7, was excluded from placement checks. F5 remains the game’s quicksave.

The Diagnostics capture showed 5,527 completed evaluations out of 5,535 enabled attempts. Seven startup skips came from preparing the network and one from building the plan. The [running Status capture](docs/images/rev26-status.webp) and [the next capture](docs/images/rev26-idle.webp) were taken 203 ms apart during gameplay. The first shows 2.34 ms and the second shows no work on that present. Both show the same model, resolution and placement. The sidebar’s instantaneous FG indicator can also read Off. Only the underlying timings, module and presentation traces establish sustained operation.

### Walking, dialogue and loading a save

| Installed activity | Render FPS | Vulkan presents/s | DP-2 changes/s | NR ms |
| --- | ---: | ---: | ---: | ---: |
| Camera pan | 66.95 | 201.19 | 70.28 | 2.338 |
| Walk through the door | 63.73 | 190.88 | 61.61 | 2.347 |
| Dialogue with Niles Abara | 63.64 | 190.82 | 34.98 | 2.359 |
| After reloading | 69.15 | 207.34 | 70.12 | 2.341 |

The health bar retained full coverage in all 479 first-launch pan samples. During dialogue, another F6 test measured zero neural samples while disabled and 55 after restoration. Compare [dialogue off](docs/images/rev26-face-off.webp) and [dialogue restored](docs/images/rev26-dialogue.webp). The face lighting changed and the text stayed legible. The actor moved and dialogue choices appeared between exposures. The test selected no reply. A copied autosave [returned to first-person play](docs/images/rev26-reload.webp). Both launches returned to the title and exited normally. The expansion mounted, but this route did not cover an expansion-specific mission.

The [gameplay intervals](docs/data/trunk26/segments.csv) show the sharp decline in display activity during dialogue. All four intervals had complete vblank coverage. The first installed response median was 75.62 ms from 18 accepted readings. One implausibly fast 0.67 ms reading survived the original noise filter. Excluding it gives 75.67 ms.

## How many frames reached the display?

**The 120–144 visible FPS target remains unconfirmed.** In the first installed run 50.0% of Vulkan present gaps were under 3 ms. Distinct XWayland completion counters advanced at 137.87/s and 137.40/s. The 143.91 Hz DP-2 output recorded 69.97 and 69.84 primary framebuffer changes/s. Compositor activity and buffer reuse complicate both measurements. No optical sensor measured unique images reaching the panel.

The [interactive timing view](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/#pacing) separates ray-tracing work, neural evaluations, Vulkan presents and display-side changes. The same probes in the unmodified configuration gave 85.33 distinct XWayland completion counters/s and 44.27 framebuffer changes/s. This is why a 3× ratio alone cannot establish visible smoothness.

## Reproduce the comparison

Run `python3 scripts/replay.py` from the [public repository](https://github.com/gprocunier/the-outer-worlds-2-fsr4-dlssnr-mfg-linux) with Python 3.11 or newer. The [measurement guide](DATA.md) links the event series and documents the limits of the replay. The [setup and rollback guide](RUNBOOK.md) covers privately supplied inputs. The installation, verification and rollback commands were exercised in a separate Steam tree, including compatibility checks for earlier .25 and 4.9 journals.
