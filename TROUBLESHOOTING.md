# Troubleshooting by observation

Use the [runbook](RUNBOOK.md) for exact versions and rollback. Change one variable at a time, with a maximum of two evidence-based repairs for a failed stage. Restore that stage before testing an independent alternative.

## The preview refuses to install

- **Different build or GPU.** Check the Steam library, build 27313734, shipping executable and the physical device in `vulkaninfo --summary`. A newer build needs a fresh compatibility check. Never bypass the payload fingerprint to silence a mismatch.
- **Existing proxy.** Inspect the named Win64 files. Another loader may own DXGI, Vulkan, version.dll or an ASI directory. Restore through its own journal or reproduce in an isolated copy before changing anything.
- **Hash or layer mismatch.** Recreate an empty kit using the pinned archive. Check for an unintended LayerN section and verify the default INI as well as the live copy. A previously booted staging directory may contain logs or caches.
- **Missing FP8 network.** The old 310.8.0 input lacks the required small model. Use the upstream extractor with a verified 310.9.16 source. A DLL filename cannot establish its contents.

## Verification changes after opening NR Control

NR Control can append a `[Layer1]` section and rewrite line endings when saving settings. In the [hotfix parser](https://gitlab.com/mochizuki0323/DLSSNR-AMD/-/blob/94190508acf079c8aa330c7bd2d778fdc0ca24b9/linux/src/pe/nr_pe_config.cpp#L1432-1476), `Layers=0` runs the first numbered layer when one exists. Its own placement takes priority. The December 24 setup had `Processing=RenoDX` and `Placement=before`. The log identified that layer as `1 RenoDX before`. An installation using the unexpanded template logged `0 RenoDX before`. Both ran one pass.

The verifier accepts a saved layer only when the original section data still matches the installation hash after normalizing line endings, the placement agrees with the hook point and every layer setting mirrors its RenoDX value. It rejects extra layers, duplicate keys, missing values and changed processing. Back up any intentional edits before resolving a mismatch. The kit itself must always be clean.

## The game lists DLSS instead of FSR4

This is expected for this route. UE supplies the DLSS input. Check the [active model in OptiScaler](docs/images/rev40-host.webp) with Insert. The reference run showed AMD FSR 4.1.2 FP8 at preset 1. Steam's existing FSR4 upgrade hint was 4.1.1. The [Quality control](docs/images/rev40-watermark.webp) identified the effective local version.

## NR Control reports zero layers or FG off

Open End, then inspect Diagnostics over time and check Status for the effective resolution. Generated presents may have no NR evaluation. Initial model and plan construction also produced eight skips. A settled interval should show increasing completions and nonzero GPU time. Toggle F6 off and on, keep the view steady and check both changes. Use F6 for A/B. Avoid the NR paired screenshot key during placement tests. It is F7 in this profile and F5 in the original package. If timing stays at zero, leave the combined stack unconfirmed.

## DLSS-G is missing or the multiplier is wrong

Check OptiPatcher loading, the game's own Streamline files, the single headless Enabler path and the [game's generation method](docs/images/rt-settings.webp). Confirm 3× in OptiScaler. Disable other frame-generation providers in the test profile. Interpolation count 2 requests two intermediate frames. A 3× menu label still requires a measured ratio.

The test logs contained a FidelityFX version-descriptor warning, an OptiScaler output initialization warning, optional DeepDVC warnings and a missing standalone Enabler INI. Later replacement feature creation, the provider watermark, query timings and moving-frame evidence established operation here. Treat any warning without corresponding runtime evidence as unresolved.

## High FPS still feels uneven

Look at the [display observations](docs/data/display.csv) and base rendering separately. At 60 base FPS, 3× submits 180 frames every second to a 144 Hz panel. The measured bursts can cost visible updates. Forced synchronization and a 186/s cap were tested and reverted. Results depend on the game, compositor, display and load. The report makes no claim of 120–144 distinct visible frames/s.

## Uninstall encounters a modified file

Keep the journal. Confirm whether a game update, manual edit or another mod owns the changed file. Preserve a copy of the changed file outside the game, reconcile it with the matching private kit and repeat the rollback preview. A rollback should leave unrelated settings, saves and untracked mods intact. Avoid restoring an old prefix over newer saves.


## A camera pan fails the endpoint check

Check the [per-input timestamps](docs/data/trunk40/inputs.csv) and [starting and ending landmarks](docs/data/trunk40/landmarks.csv) separately. A precise schedule can still end with the view off target. In the .40 study a 3×-only run was 56 pixels from the reference after the last input. A second image one second later still showed a 56-pixel miss. Repeating from the same save with a pause before the pan passed within three pixels. That result does not identify the cause of the drift.

Keep menus, hotkey checks and response probes outside the timed route. Recheck the starting view before sending mouse movement. Preserve each [failed attempt](docs/data/trunk40/exclusions.csv) and its original settings. If the scene cannot be repeated, separate the stationary result from the unusable pan.

## The displayed rate conflicts with the overlay

A 3× ratio can coexist with large gaps between updates to the primary framebuffer. Compare the [Vulkan, XWayland and display counts](docs/data/trunk40/delivery.csv) in one window. Check skipped completions, missing vblanks and the actual refresh period. Even distinct XWayland counters can exceed the physical refresh rate in this setup. A framebuffer ID can also repeat. Report each signal separately and use a panel measurement for claims about visible frames.

## Generated presents arrive in bursts

The [December 25 study](PACING.md) compared unset `VKD3D_CONFIG` with `VKD3D_CONFIG=skip_application_workarounds` on .40 and experimental .41. Skipping workarounds improved present spacing on both builds and reduced rendered FPS by about 2.5 in the test pan. On .41, p99 present gaps fell from 14.41 to 5.63 ms. The [submission comparison](docs/data/pacing/queue-volume.csv) gives a clue about the change in scheduling.

Keep this trial local to the title. Record the current Steam launch options and any existing `VKD3D_CONFIG` first. With the variable otherwise unset, add `VKD3D_CONFIG=skip_application_workarounds` to that game’s existing environment assignments before `%command%`. Preserve the command, wrappers and other options. If a wrapper manages the variable, check the effective value in the launched game. Compare the same save and movement, check shader behavior and restore the exact prior options after testing. This setting skips other workarounds as well. The study did not test it on .26 or establish an input latency gain.

## Enabler loads and Overdrive appears inactive

Check that the OptiScaler panel shows the selected Enabler build (.40, .26 or .25), GhostBuster 3.7 and static 3×. The headless adapter uses a subset of Enabler features. The tested antighosting flag is `0x00100000` alongside the host default `0x10000000` for ignoring the separate UI texture. The resulting `0x10100000` leaves HUD interpolation and debug tint off. A version label alone cannot prove the correction ran.

On .40, the [three latency requests](TRUNK40.md) produced a hybrid startup signal, yet their [46-dispatch sequences](docs/data/trunk40/cycle.csv) matched automatic flags without a request. No identified warp shader appeared. A startup log can verify the load path and still leave warping unconfirmed.

On 4.11.0.26, both the numeric and textual requests cleared the missing-INI warning. Each trace still matched the default set of 19 Enabler compute shaders. None of seven warp-specific candidates appeared. The module-directory follow-up produced the same result. Leave the optional latency preset out of this profile. A second proxy could conflict with the active generator. See the [.26 comparison](TRUNK26.md) for the traces and the [previous .25 study](ENABLER.md) for the earlier result.
