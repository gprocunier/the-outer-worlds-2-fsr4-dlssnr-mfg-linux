# The Outer Worlds 2 · Graphics validation on Linux

[Installed 4.9.0.15 log](docs/data/enabler-logs/4.9.0.15/2026-12-19/installed/dlss-enabler.log) · [Relaunch log](docs/data/enabler-logs/4.9.0.15/2026-12-19/relaunch/dlss-enabler.log) · [All redacted logs](ENABLER_LOGS.md)

**December 24 update** · [Read the 4.11.0.26 measurements](TRUNK26.md) for the latest comparison and GPU timings.

**December 22 UTC update.** The [4.11 comparison](ENABLER.md) covers the previous installed profile. The December 19 results below preserve the original 4.9 validation.

**19 December 2026 · Steam 1449110 · Build 27313734 · Side Effects Guaranteed**

The installed build ran **FSR 4.1.2 Quality, DLSS 5 Neural Rendering through DLSSNR-AMD, static 3× generation and hardware ray tracing simultaneously**. Two measured launches of the installed executable, F6 comparisons and an independent pre-compositor motion test support this conclusion.

**The 120–144 visible FPS goal remains unmet.** In the main 30-second sample, the RX 9070 XT rendered about 68.42 frames/s. The application issued 205.26 successful Vulkan presents/s. At the 143.91 Hz DP-2 output the primary framebuffer ID changed 70.22 times/s. The display estimate has limitations explained below.

[Compare captures](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/#compare) · [Runbook](RUNBOOK.md) · [Matrix](docs/data/matrix.csv) · [Gameplay intervals](docs/data/segments.csv) · [Data guide](DATA.md)

## What was installed

- The test PC paired a Ryzen 9 9950X3D2 with an RX 9070 XT 16 GB and 96 GB DDR5. It ran Fedora 45 KDE Wayland, GE-Proton11-17-x86_64, Steam Linux Runtime 4, VKD3D-Proton and Mesa RADV 26.3.2. The measured swapchain was on the RX 9070 XT, GFX1201, PCI 1002:7550. The driver meets the 26.2 floor. The host also enumerated an integrated GPU.
- [Very High](docs/images/very-high.webp), [2560 × 1440 with 0% blur](docs/images/graphics.webp), [hardware RT enabled](docs/images/rt-settings.webp), RT shadows disabled, unlimited FPS and the existing VSync setting off. The game shows DLSS Quality and DLSS-G 3× as inputs. The mod supplies the actual reconstruction and generation.
- [DLSSNR-AMD Linux x86_64 v0.1.1-alpha-hotfix](https://gitlab.com/mochizuki0323/DLSSNR-AMD/-/releases/v0.1.1-alpha-hotfix) at `94190508` supplied the Vulkan ASI route and matching [OptiScaler host](https://github.com/optiscaler/OptiScaler/tree/a1e0e19335c1da2366d12ee2fdb9276daec7d080) v10.0.0-dev. The host's local FidelityFX implementation reported 4.1.2 FP8 preset 1. Steam's existing 4.1.1 upgrade hint was left in place.
- The earlier Cyberpunk setup used 4.8.13.5 TRUNK. That cached version was unavailable. This run used **Artur 4.9.0.15** after checking [the source](https://github.com/artur-graniszewski/dlss-enabler-main/tree/62d32511805396d284bf5d60478f964d0ba8d228) and matching the payload byte-for-byte against the version.dll member of the [4.9.0.15 stable mirror](https://github.com/Optiscaler-Client/OptiScaler-DlssEnabler/releases/tag/v4.9.0.15). The matching hashes identify the files, without independently authenticating mirror ownership.
- [OptiPatcher](https://github.com/optiscaler/OptiPatcher/releases/tag/rolling) was loaded as an ASI alongside NR. Its source checkout is `4acc9a65`. The working route exposed DLSS-G 3× on this Radeon without replacing the game's Streamline libraries. A separate test without OptiPatcher was not run, so its necessity remains unverified.
- The private source for the model was NVIDIA 310.9.16. The upstream Linux extractor read the DLL **as data** and matched its pinned SHA-256 `2bc19bc09a7b89dd44f73e2ac0108fcc586e2154bdd0830f242f4f040e28789f`. It verified 599 and 255 model entries and built the optimized networks. The selected optimized FP8 model SHA-256 is `af5190597f1b5765d19b5d5881e23d3727ba0e0e2a0217d84778d90b932ac4f4`. The [component inventory](THIRD_PARTY.md) records the other hashes. No DLLs or weights were published.

The [adaptation](ADAPTATION.md) follows the [Cyberpunk runbook, adaptation notes, journal and scripts](https://github.com/gprocunier/cyberpunk-2077-fsr4-mfg-linux/tree/a89dfb3833e520d01b6031bb6b4754d42a55f236). It reuses the private-cache approach, checksum checks, collision checks and restore journal while using UE's Win64 directory and existing native Streamline integration. The installed tests succeeded with no extra DXGI override.

## Processing order and evidence

1. **UE5 renders with hardware RT.** The installed interval in the [Vulkan event series](docs/data/presents.csv) contains 4,104 top-level acceleration-structure builds and 2,051 direct trace-ray calls in the measured interval. The no-FG Quality control established two TLAS builds per game frame. The shadow test doubled the direct ray calls per frame. These are application command-recording counters. Independent neural GPU timestamps support the rendered-frame estimate.
2. **RenoDX runs before reconstruction.** The NR log reports OptiScaler's D3D12 evaluation, Wine Vulkan, the optimized Quality network serving and completed 1705 × 960 evaluations. [NR Control](docs/images/control.webp) and [Status](docs/images/placement.webp) confirm effective placement. The pinned parser accepts NRFrameReuse, which was absent from the supplied template. Both Layers values are 0 for Quality. Enabled and NeuralUplift are 1, hook point 1, passes 1 and frame reuse 0. No LayerN section was active at launch or exit.
3. **FSR4 reconstructs to 2560 × 1440.** The [independent Quality control](docs/images/watermark.webp) showed AMD's own local 4.1.2 Quality watermark. The [installed live OptiScaler panel](docs/images/optiscaler.webp) shows the active FP8 model, preset, ratio, resolution and Enabler ON 3× in the same scene.
4. **Artur supplies the two intermediate frames.** The instrumented host log confirms Artur initialization and a replacement DLSS-G feature. The installed Enabler log identifies its headless path. Dx12Upscaler is ffx, FGInput nvngxfg, FGOutput auto, FGNvngxReplacement Arturs, interpolation count 2, forced dynamic MFG false. The competing replacement was excluded. UE's AMD interpolation thread was observed on the original baseline and absent from the installed trace. There was one effective generator.
5. **Presentation is the limiting step.** The successful presents gave 6,156 intervals over 2,052 inferred renders, exactly 3.000×. The separate [motion test](docs/data/motion-proof.json) read the same 1536 × 16 strip before presentation in the disposable game copy. All 320 strips had distinct SHA-256 hashes. Every consecutive transition moved left, 282 by 3 px and 37 by 4 px. The interval contained 106 ray calls, 212 TLAS builds and 106 neural evaluations. This rules out simple duplicate frames in the sampled moving region. GPU readback disturbed timing, so that run was excluded from the performance table.

The processing order follows the observed hooks, resolutions, GPU timestamps, selected providers and changing image content. It does not establish the precise scheduling of every asynchronous GPU instruction.

## Test matrix

Each row uses the first uninterrupted 30 seconds after its stable marker at the same save on the Incognito. The stock input used Native FSR, AMD interpolation, 20% blur and RT shadows. Its exact active FSR version was unconfirmed. Subsequent Quality rows used 1705 × 960 input. Native used DLAA input at 2560 × 1440. NR times include routing. GiB is peak adapter-wide VRAM, sampled every 250 ms.

| Run | Render FPS | Presents/s | Ratio | DP-2 changes/s | NR ms | GiB | Present p50 / p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 Original | 43.19 | 86.35 | 2.00 | — | — | 8.78 | 11.49 / 12.14 |
| 2 FSR4 Quality | 95.08 | 95.08 | 1.00 | — | — | 7.81 | 10.51 / 12.90 |
| 3 Quality + NR | 76.71 | 76.71 | 1.00 | — | 2.34 | 8.10 | 13.02 / 15.42 |
| 4 Quality + 3× | 82.87 | 248.67 | 3.00 | — | — | 8.44 | 1.23 / 11.19 |
| 5 Quality + NR + 3× | 68.49 | 205.51 | 3.00 | 70.07 | 2.33 | 8.79 | 1.42 / 13.56 |
| 6 Full + RT shadows | 65.18 | 195.53 | 3.00 | 65.92 | 2.34 | 8.90 | 1.48 / 14.33 |
| 7 Full at Native | 38.91 | 116.73 | 3.00 | 39.81 | 4.92 | 9.65 | 2.79 / 24.57 |
| Full, NR after FSR | 57.35 | 172.10 | 3.00 | 58.42 | 4.99 | 8.94 | 1.43 / 16.38 |
| 186/s cap | 62.00 | 185.99 | 3.00 | 59.22 | 2.37 | 8.75 | 5.35 / 13.53 |
| Forced sync | 35.98 | 107.80 | 3.00 | 107.70 | 3.69 | 8.69 | 6.95 / 13.96 |
| **Installed** | **68.42** | **205.26** | **3.00** | **70.22** | **2.33** | **8.75** | **2.58 / 13.71** |
| Installed relaunch | 68.48 | 205.55 | 3.00 | 69.32 | 2.33 | 8.81 | 1.28 / 13.70 |

The first baseline process received SIGTERM and was excluded. The completed repeat used a transient user unit and its later idle-camera interruption occurred after 56 seconds. The DP-2 probe began at run 5. Missing display observations are left blank. The shadow and Native scans missed six and one vblanks respectively. The installed scans had zero missing vblanks. The CSV uses a common analyzer across all cases and supersedes early summary formats.

## Neural A/B, stability and responsiveness

The [expanded diagnostics](docs/images/diagnostics.webp) counted 7,379 of 7,387 enabled evaluations. Eight initial frames waited for model or plan construction. The instantaneous NR sidebar sometimes showed FG off or zero layers and Status could show no run on a particular present. The panel's own diagnostic history reported game DLSS-G 3×. Its per-present count alone is unreliable for the replacement route.

The 30-second installed sample contained 2,052 calibrated GPU query records for layer 1, pass index 0. [Network timing](docs/data/neural.csv) median was 2.251 ms, routing 0.084 ms, total 2.335 ms and total p95 2.350 ms. With F6 off there were zero records in the settled interval, then 60 in the one-second window after restoring. F5 was never used. The [stationary A/B/A comparison](docs/data/f6.json) showed mean absolute RGB changes on the barrel region of 6.14/255 between on and off versus 2.30 between two on captures. The tank patch changed by 9.78 versus 1.49. Animated screens were excluded from that patch.

The installed run averaged 66.36 rendered FPS during camera movement, 63.41 walking through the door, 63.13 during [Niles Abara dialogue](docs/images/face-on.webp) and 68.46 after [reloading](docs/images/reload.webp). The red health area remained present in all 530 HUD samples. Subtitles and choices stayed legible. The actor moved across F6 captures, so they only support visual review. No sustained HUD loss was seen. Brief ghosting or errors elsewhere remain possible.

During dialogue, the display-side estimate fell to 33.66 changes/s with five missed vblank samples. The GPU render rate alone would miss this behavior. See the [gameplay data](docs/data/segments.csv).

Both installed runs used the Steam game files and unchanged launch hint with a cloned prefix, cloned saves and independent shader cache. The title, main menu, gameplay, dialogue, manual reload, return to menu, clean exits and relaunch were exercised. The Proton trace shows ARX1pakchunk15-Windows.pak mounted. No DLC-specific mission or late-game combat benchmark was performed. Steam's ordinary Play button and the live save directory were deliberately left out of the instrumented tests.

## Why the pre-upscaling profile was retained

- The full-resolution pass gave more pronounced scratches and a coarser surface appearance at 57.35 rendered FPS. Running it before FSR saved about 2.66 ms. Native cost too much response headroom. Shadows looked subtly different at a cost of 3.31 FPS. They remain off for heavier scenes.
- Static 3× at 60 rendered FPS produces 180 submissions/s, exceeding the panel rate. The installed present gaps had a 13.99 ms p99. Across 4,317 DP-2 vblanks there were 2,106 framebuffer ID changes. The median gap was 13.90 ms and p95 was 20.85 ms. XWayland image sampling on relaunch independently found 319 distinct strips in 4.5 seconds. Neither framebuffer IDs nor XWayland images directly count unique game frames reaching the panel. Compositor work, repeated images and reused buffers can affect both estimates.
- Two pacing changes were tested and reverted. An upper limit of 186/s gave 62.00 rendered FPS and 59.22 framebuffer changes/s. Forced sync gave 35.98 rendered FPS and 107.70 changes/s, with a 2.27× ratio during movement. The median software camera-input to XWayland image response grew from 85.46 ms to 139.16 ms. This probe excludes panel and physical input latency. No pacing override remains.
- The logs include an FSR API descriptor warning, a separate OptiScaler FG-output initialization warning, optional DeepDVC warnings and no standalone Enabler INI. The successful provider-specific watermark, runtime panels, replacement feature creation, GPU queries and motion capture informed the assessment. No matching AMD GPU reset, timeout or fault was found in the checked kernel journal.

## Preservation

A real rollback restored the original Win64 tree before reinstalling the final profile. File integrity checks covered the snapshot, 28 original game/integration files, 58 Cyberpunk references, 16 save-related files and three registry files. A recursive comparison of the original and current live prefix differed only at GameUserSettings.ini. Its seven edited keys are MotionBlurScale, UpscalingMethod, FSR3QualityMode, DLSSQualityMode, DLSSFrameGenerationMode, FrameGenerationMethod and bHardwareRayTracedShadows. Normal Steam activity can update last-played metadata. No Steam launch configuration, OS or global driver settings were edited.
