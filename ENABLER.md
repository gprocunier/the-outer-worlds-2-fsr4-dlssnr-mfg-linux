# DLSS Enabler 4.11.0.25 TRUNK on the RX 9070 XT

[Installed 4.11.0.25 log](docs/data/enabler-logs/4.11.0.25/2026-12-22/trunk/dlss-enabler.log) · [Relaunch log](docs/data/enabler-logs/4.11.0.25/2026-12-22/relaunch/dlss-enabler.log) · [All redacted logs](ENABLER_LOGS.md)

**December 24 update** · [Read the 4.11.0.26 measurements](TRUNK26.md) for the latest comparison and GPU timings.

**December 22, 2026 UTC · Steam build 27313734 · 2560 × 1440**

The update reduced the GPU time of the measured optical-flow sequence by **28% during camera movement** and **34% in a stationary view**. It saved about 0.05–0.06 ms per rendered frame. The complete game averaged **68.91 rendered FPS** with 4.11 and GhostBuster 3.7 against **68.61 FPS** with the previous 4.9 profile. That small difference gives little reason to expect a perceptible speedup.

The installed build passed simultaneous gameplay validation with FSR 4.1.2 FP8 Quality, DLSSNR-AMD running one neural pass before reconstruction, static 3× generation and hardware ray tracing. **120–144 visible FPS remains unconfirmed.** The 143.91 Hz display recorded about 70 primary framebuffer changes per second. Vulkan submissions arrived in bursts.

## What changed in the game

Only two managed files changed in the existing installation. The new headless DLL replaced 4.9.0.15 and the host configuration enabled antighosting. Save files, the installed Proton prefix and the game's own graphics preferences were outside this update. The capture key was already F7. The helper for new installations now uses the same mapping.

- [OptiScaler](docs/images/trunk-host.webp) reported FSR 4.1.2, active FP8, preset 1 and 1705 × 960 input reconstructed to 2560 × 1440. The native DLSS-G input fed Enabler 4.11.0.25 at 3×.
- [Active dispatch flags](docs/images/trunk-flags.webp) showed GhostBuster 3.7 antighosting enabled. The host's existing Ignore UI texture bit (`0x10000000`) plus antighosting (`0x00100000`) gave `0x10100000`. Debug tint and HUD interpolation stayed off. The [host menu source](https://github.com/optiscaler/OptiScaler/blob/a1e0e19335c1da2366d12ee2fdb9276daec7d080/OptiScaler/menu/menu_common.cpp#L6816-L6834) identifies these bits.
- [NR Status](docs/images/trunk-status.webp) showed RenoDX before the upscaler, optimized FP8 at Quality, one pass and 2.34 ms on a rendered frame. [Diagnostics](docs/images/trunk-diagnostics.webp) counted 5,791 completed evaluations in 5,799 enabled attempts. Network startup accounted for seven skips and plan creation for one.
- The game mounted Side Effects Guaranteed. The route covered the Incognito and [dialogue](docs/images/trunk-dialogue.webp), followed by [reloading the copied save](docs/images/trunk-reload.webp), title return and clean exit. There was no expansion-specific mission benchmark.

## The two installed launches

| 30-second gameplay window | First launch | Relaunch |
| --- | ---: | ---: |
| Rendered FPS | 69.10 | 69.04 |
| Vulkan presents/s | 207.33 | 207.16 |
| Presents per render | 3.000 | 3.000 |
| DP-2 framebuffer changes/s | 70.19 | 69.35 |
| Timed neural evaluations | 2,073 | 2,071 |
| Median neural GPU time, ms | 2.343 | 2.340 |
| Peak device VRAM, GiB | 8.78 | 8.76 |
| Present gap p50 / p99, ms | 1.20 / 13.77 | 1.25 / 13.76 |

Both launches used the installed Steam game and isolated player data. The first had 4,144 top-level acceleration structure builds, 2,072 direct ray calls and 2,073 neural query pairs. The calibrated game-frame estimate uses two builds per render. The named RX 9070 XT swapchain, module trace, timed evaluations, frame counts and images independently support the processing order. They cannot specify every asynchronous GPU scheduling detail.

The F6 off interval recorded zero neural samples on both launches. Each subsequent one-second interval recorded 61. The [off](docs/images/trunk-off.webp) and [restored](docs/images/trunk-on.webp) captures show the lighting change. The first run's tank region differed by 10.03 RGB levels from on to off, versus 1.67 between on and restored. The camera pan kept the sampled area of the red health bar filled in all 523 readings and all 496 on relaunch. Text and choices stayed legible in the reviewed dialogue captures. Those observations cannot rule out ghosting elsewhere.

## Why keep the neural pass before FSR4?

In the disposable copy, Quality with the neural pass at 1705 × 960 delivered **68.96 rendered FPS**. Moving the same pass after reconstruction raised its median GPU time from 2.34 to 5.00 ms and reduced rendering to 57.87 FPS. Native reached 39.22 FPS. Both full-resolution options fell below the 60 FPS goal in this interior. In a 1:1 crop the post-upscale image gave a few worn edges more contrast. Both placements resolved the vent slots and console fasteners. The small visual difference in this scene did not justify the extra GPU time.

Ray-traced shadows were viable at 65.67 FPS. They doubled direct ray calls from one to two per render. We kept them off for additional headroom during movement. Hardware ray tracing stayed on throughout these four tests.

## Matched comparisons

These four complete trials kept the cloned save, host configuration apart from the two Enabler settings, timing setup and scripted actions fixed. Their chronological order was 4.9, 4.11, 4.11, 4.9. The means below average two independent 30-second runs per version. The two installed launches above used normal host logging settings and were excluded from these means.

| Test | 4.9.0.15 | 4.11.0.25 with GB |
| --- | ---: | ---: |
| Rendered FPS | 68.61 | 68.91 |
| Vulkan presents/s | 205.88 | 206.74 |
| DP-2 changes/s | 69.46 | 70.15 |
| Present gap p99, ms | 13.65 | 13.65 |
| Peak device VRAM, GiB | 8.28 | 8.75 |
| Input response medians by run, ms | 76.07, 86.28 | 81.02, 86.11 |
| Pan changes/s by run | 32.25, 61.03 | 68.60, 62.17 |

The response probe measured camera input to a changed XWayland image. There were 20 accepted inputs per run. Pooling 40 readings per version gave medians of 76.53 and 86.09 ms. The second pair nearly coincided. Neither input latency nor the initial pan difference showed a repeatable benefit. Each instrumented GB run included a single worst gap around 48–50 ms. Both installed runs stayed below 15 ms. Peak VRAM covers the whole device.

An earlier 4.11 run lost its HUD trace when the test harness stopped after the pan. That run exited normally after manual menu navigation. Its complete repeat supplies the data above. The first 4.9 control finished through the same menu controls after an orchestration interruption. Its measurement files were intact.

## Responsiveness at the same save

| Profile | Rendered FPS | DP-2 changes/s | Median response |
| --- | ---: | ---: | ---: |
| FSR 4.1.2 Quality | 96.33 | 96.30 | 50.34 ms |
| Quality plus neural rendering | 76.77 | 76.79 | 64.29 ms |
| Installed Quality, neural rendering and 3× | 69.10 | 70.19 | 85.98 ms |
| Installed relaunch | 69.04 | 69.35 | 80.35 ms |

For this scene the neural pass without frame generation was the more responsive high-fidelity option. Static 3× remains the selected profile for the simultaneous rendering test. The software probe excludes physical mouse and panel delays. These comparisons use 20 accepted camera inputs per row and are sensitive to frame timing. [Inspect the individual samples](docs/data/enabler/response.csv).

## Where the optical-flow speedup appears

The optical-flow timing tests used identical settings, including the default antighosting flags, in a disposable game copy. Only the headless provider changed between those two runs. A temporary Vulkan layer timed a matching sequence of 21 dispatches inside a single command buffer. It started at the optical-flow input pyramid and ended after the seventh level. The provider shader identities were matched locally to VKD3D compute labels. Both builds used the same grid dimensions in the same order. This bounds a specific section of GPU work, including intervening barriers. It does not measure all Enabler work or the full cost of a generated frame.

| Camera action | 4.9 median | 4.11 median | Time saved | Samples, old / new |
| --- | ---: | ---: | ---: | ---: |
| Stationary | 0.17748 ms | 0.11648 ms | 34.4% | 958 / 957 |
| Alternating pan | 0.17848 ms | 0.12888 ms | 27.8% | 348 / 347 |
| Continuous turn | 0.17852 ms | 0.12814 ms | 28.2% | 325 / 324 |

The stationary sequence took 1.52 times as long on 4.9. During motion the ratio was about 1.39. Each version had one isolated timing run. Multiple samples within one run do not establish performance in other scenes or on other GPUs. [Download the per-interval timings](docs/data/enabler/flow.csv) and [the dispatch dimensions](docs/data/enabler/flow.json).

## GhostBuster, motion and Overdrive

The headless path reported GB 3.7 even at its default settings. Explicitly enabling antighosting changed the observed set of Enabler compute shaders from 21 to 25 during a pan. This is evidence that the flag changed execution. It cannot quantify how much ghosting it removed. The 4.11 default trial rendered 68.86 FPS. The saved profile keeps antighosting enabled.

In a separate image test with the retained flags, every one of 320 consecutive 1536 × 16 strips captured before compositing had a different hash. Motion shifted left 3 pixels on 316 transitions and 4 pixels on 3 transitions. That interval contained 212 top-level structure builds, 106 ray calls and 107 neural evaluations. The local motion rules out repeated identical pictures in this region. The readback perturbs timing and was excluded from the performance results.

The new low-latency mode could not be confirmed through this host. The first test requested `OverdriveMode=3` in the executable directory. The two follow-ups tried the textual `Overdrive=latency` request alongside the numeric key there, then the numeric setting in the module directory. The two instrumented attempts showed the same 21 Enabler shader identities as the default and no matches among eight warp-specific candidates. The latency trial rendered 68.84 FPS and had an 86.46 ms response median. A missing label cannot prove every possible implementation inactive. No warp setting or second loader was installed.

The release notes also describe camera matrix, HUD, NVAPI and CPU changes. The observations here cover this GPU, the headless route and this game. No isolated CPU or NVAPI improvement was established.

## Reproduce and inspect

Use the [runbook](RUNBOOK.md) and [component hashes](THIRD_PARTY.md) to identify private inputs. F5 is the game quicksave. F6 toggles neural rendering. F7 requests the screenshot pair and can change placement temporarily. End opens NR Control. Insert opens OptiScaler. Check the Status and Diagnostics tabs after comparison.

The [new matrix](docs/data/enabler/matrix.csv), [gameplay intervals](docs/data/enabler/segments.csv), [motion evidence](docs/data/enabler/probes.json) and [method notes](DATA.md) accompany the report. Run `python3 scripts/replay.py` from a checkout to recalculate the measurements without the game.
