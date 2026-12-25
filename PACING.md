# DLSS Enabler .40 vs experimental .41 on Radeon

[**Explore the frame timelines**](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/pacing/#pacing) · [One-page comparison](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/pacing/summary.html) · [Paired results](docs/data/pacing/effects.csv) · [Launch log index](docs/data/pacing/launches.csv)

**The VKD3D option improved frame pacing on both builds.** Changing only the headless DLL produced no clear gain or penalty on this RX 9070 XT. With `VKD3D_CONFIG=skip_application_workarounds`, long gaps between Vulkan presents shrank in all eight within-build pan comparisons. The renderer gave up about 2.5 FPS on .41.

[![Two 180 ms excerpts from the .41 camera pan. Default presents arrive in bursts. The skip option spaces them more evenly.](docs/assets/pacing-strip.svg)](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/pacing/#pacing)

## Changing the DLL alone

We first left `VKD3D_CONFIG` unset. The three uninterrupted .40 and .41 pairs averaged **67.89 and 67.82 rendered FPS** in motion. The p99 gap between Vulkan presents was 14.42 and 14.40 ms. An interruption broke the fourth pair, and the restarted .40 control lacked convincing camera motion. The [sensitivity checks](docs/data/pacing/all-attempts.csv) and [launch ledger](docs/data/pacing/launches.csv) preserve the failed attempts separately.

Four new unflagged pairs in a second experiment brought the total to seven. Across those pairs, .40 averaged **67.949 FPS** and .41 **67.905 FPS**. The individual differences ranged from −0.209 to +0.051 FPS. The mean p99 gap changed by +0.0011 ms. Two additional pairs with the host overlay and logging enabled averaged 67.80 FPS on both builds. No overlay or instrumented GPU launches entered the seven-pair result.

## Isolating the VKD3D change

The second experiment used four counterbalanced blocks. Each row below is the mean of four separate camera pans with the same graphics settings. Default means `VKD3D_CONFIG` was unset. Skip means its only value was `skip_application_workarounds`.

| DLSS Enabler | Render FPS | Presents/s | Present gap p99 | Gaps below 1 ms | Primary FB changes/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| .40 default | 68.00 | 204.04 | 14.39 ms | 47.79% | 69.16 |
| .41 default | 67.97 | 203.95 | 14.41 ms | 48.58% | 68.78 |
| .40 with skip | 65.40 | 196.09 | 5.68 ms | 0.00% | 142.55 |
| .41 with skip | 65.48 | 196.39 | 5.63 ms | 0.00% | 142.55 |

On .41 the standard deviation of the gaps as a percentage of the mean fell from 102.51% to 3.72%. At the Vulkan boundary, 30.10% of complete refresh intervals had no present call by default. With skip that fell to 0%. The p99 duration inside the present call itself was under 0.02 ms in both conditions. The long gaps occurred between calls. [Per-block comparisons](docs/data/pacing/paired.csv) · [Refresh intervals](docs/data/pacing/cadence.csv)

**There is a trade-off.** The p99 interval between neural evaluation starts on .41 rose from 15.51 to 16.12 ms. Total neural GPU time stayed close to 2.34 ms per render. Framebuffer IDs sampled at vblank provide a downstream check on the 143.91 Hz display. The counters cannot establish how many unique images a viewer saw or whether input latency improved.

## Which part of submission changed?

In one extra pair per build we kept skip enabled and added `no_staggered_submit`. The long gaps returned. The .40 pan p99 went from 5.63 to 14.46 ms and .41 from 5.58 to 14.46 ms. Both accepted controls ran first after a retry, so this check cannot isolate launch order. The setting affects both [CPU waits](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/libs/vkd3d/command.c#L24665-L24694) and [submission scheduling](https://github.com/HansKristian-Work/vkd3d-proton/blob/16ff748bd71a8662ac993fdf66f79370357608c4/libs/vkd3d/command.c#L25604-L25638). This gives a specific lead for this game and runtime.

The four [queue traces](docs/data/pacing/queues.csv) show a substantial shift in how graphics commands were grouped. During the .41 pan the graphics queue went from **39.27 to 74.18 submit calls per render** with about 260 command-buffer entries per render in both cases. The mean fell from 6.62 to 3.50 buffers per call. On .40 the calls per render went from 39.18 to 74.04. The compute queue carrying generation stayed near seven calls per render. [Submission counts](docs/data/pacing/queue-volume.csv)

Both builds recorded optical flow and both interpolations on F1Q3. The two interpolations used separate host submissions. Their GPU intervals ran sequentially. We observed no overlap between the measured generation passes and the marked ray-tracing or neural work. Unmeasured graphics work and internal scheduling could still overlap. The DLL hash identifies the experimental file. There was no independent full-async status field.

In separate unflagged timing launches, the summed GPU timestamps for flow and the two interpolation groups averaged **0.82030 ms on .40 and 0.81787 ms on .41** using each launch’s median. Only one .40 and two .41 captures qualified. The first .40 slot failed camera checks on all three attempts. This sample cannot establish a speedup. [GPU viewer](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/pacing/#gpu-view) · [Timing records](docs/data/pacing/phases.csv) · [Checks and exclusions](docs/data/pacing/diagnostic-checks.csv)

## Live gameplay and motion

The Outer Worlds 2 with Side Effects Guaranteed ran on Fedora 45 KDE Wayland, GE-Proton11-17 and Mesa RADV 26.3.2. The RX 9070 XT rendered at Very High with hardware RT on, RT shadows off and zero motion blur. DLSSNR-AMD ran a single optimized FP8 Quality pass at 1705 × 960 before FSR 4.1.2 Quality reconstructed 2560 × 1440. One headless DLSS-G replacement generated two intermediate frames. The save, game settings and cloned prefix were held constant.

- The [live network view](docs/images/pacing-status.webp) shows 2.26 ms for the network plus 0.08 ms for routing. [OptiScaler](docs/images/pacing-flags.webp) shows FP8 FSR 4.1.2 and .41 at 3×. In all 26 matched launches F6 stopped the timed evaluations and restored them outside the score windows.
- Each of the four [separate motion captures](docs/data/pacing/motion.csv) produced 320 unique image strips with 319 successive shifts in the requested direction across 106 or 107 renders. This establishes motion before compositing. The sampled health bar remained visible in all 5,513 matched pan observations. Edge ghosting remains possible.
- In two .41 gameplay reviews the primary framebuffer changed 62.81 vs 135.92 times/s on the walk to Niles Abara and 34.33 vs 89.26 times/s in dialogue, default vs skip. Both runs reloaded the same save with zero offset at both landmarks. These short scenes are exploratory. [Compare captures](https://gprocunier.github.io/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/pacing/#visuals) · [Per-window results](docs/data/pacing/samples.csv)

## Practical use

For the two tested builds, .40 with the option delivered essentially the same pacing as experimental .41 with it. The option also bypasses other application and shader workarounds. Keep any trial specific to this game, record existing options first and check other scenes. The installed .26 profile stayed unchanged. We did not test .26 with this setting.

The .41 sample is an experimental build. These results apply to the [tested file](THIRD_PARTY.md). The public installer retains its existing list of supported builds. Neither test payload is distributed here.

[Read the method](DATA.md) · [Review all versions](ENABLER_LOGS.md) · [64 .40 logs across two studies](docs/data/enabler-logs/4.11.0.40/all.txt) · [35 .41 logs](docs/data/enabler-logs/4.11.0.41/all.txt)

From the repository root, Python 3.11 or newer can verify the relative measurements and redacted startup text without a game installation.

```bash
python3 scripts/replay.py
python3 scripts/enabler_logs.py
```
