# Adapting the Cyberpunk method to Unreal Engine 5

Start with the [Cyberpunk 2077 implementation](https://github.com/gprocunier/cyberpunk-2077-fsr4-mfg-linux/tree/a89dfb3833e520d01b6031bb6b4754d42a55f236). Reuse the backup discipline and independent checks. Discover the actual executable and integration for each game before committing a profile.

| Decision | Cyberpunk 2077 | The Outer Worlds 2 |
| --- | --- | --- |
| Target | REDengine bin/x64 with existing loaders | Arkansas/Binaries/Win64 with local DXGI |
| Host | Pinned OptiScaler 0.10 pre-release | Matching v10 development host from DLSSNR-AMD |
| Reconstruction | FSR 4.1.1 | FSR 4.1.2 FP8, active preset 1 |
| Generation | Enabler 4.8.13.5 TRUNK | Enabler 4.11.0.26 TRUNK, static 3× (earlier 4.11.0.25 and 4.9.0.15 controls) |
| Streamline | Temporarily staged integration | Existing game libraries retained |
| Neural stage | Outside the earlier test | Vulkan ASI before reconstruction |
| Evidence | Built-in benchmark and lifecycle | Fixed save, GPU queries, motion and display probes |

For a new title, start with the [portable benchmark prompt](BENCHMARK.md) and [example route](docs/benchmark/route-example.json). The [versioned startup logs](ENABLER_LOGS.md) illustrate how to link a launch to its results without publishing the player's private paths.

## Establish ownership first

Identify the Steam build and library, shipping executable, actual Proton tool, renderer, upscaler input, supported FG modes, game configuration path and every existing proxy. Back up prefix and saves separately. Review launcher options before assuming a DLL override is needed. Use the same source files and hardware for the control and the candidate.

The profile in this repository checks a combined hash over sorted relative paths and SHA-256 digests of the final managed files. It rejects drift. The example is intentionally tied to one build. A port should use a new profile, clean staging root and independent restore journal.

## Separate the workloads

1. Record the stock game, including its current interpolation and shadow settings. Make a separate no-FG control at the proposed reconstruction quality.
2. Check the reconstruction provider's own active model or watermark. Confirm physical device and input and output dimensions.
3. Add NR alone. Verify actual hook placement, model, enabled evaluations, routing time and GPU execution. Test F6 against a still surface and repeat with NR restored.
4. Add MFG alone to the reconstruction control. Count actual game work and presented frames in the same interval. Confirm movement between consecutive pre-compositor images.
5. Combine the stages and test camera motion, dialogue, loading, menu transitions, exit and relaunch. Change shadows, Native and NR placement separately.

## Recalibrate on every engine and scene

Two TLAS builds per render was an empirical observation on the Incognito. Other games, loading screens, camera modes and ray-tracing settings can invalidate the estimate. Use independent timing or a render-thread marker and a no-FG control. Reconfirm the mapping before interpreting generated ratios.

Observe the display separately from API calls. Compositor policy and VRR influence the relationship. Record the refresh rate, vblank coverage, working set and latency endpoint. A frame counter, loaded DLL, spoofed adapter or checked INI cannot establish simultaneous operation.

## What to publish

Share selected screenshots, pinned hashes, settings excerpts, relative-time measurements, failure cases and the control runs. Exclude launcher logs, personal paths, registry data, saves, vendor packages, executable payloads and extracted weights. The [data guide](DATA.md) explains how to audit this project with the public files alone.
