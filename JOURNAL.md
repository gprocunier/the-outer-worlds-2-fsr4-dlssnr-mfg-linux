# Test journal

The first series took place on 19 December 2026. Each change addressed a question that the previous observation could not answer.

## Establish a clean reference

A snapshot preserved the game's Win64 directory, NVIDIA plugins, Steam metadata, prefix, saves and reference hashes. A separate prefix and disposable game directory isolated the matrix. The first baseline received SIGTERM. A transient user service isolated the game from the launching terminal, and the repeat produced a complete interval. The baseline retained Native FSR, AMD interpolation, 20% blur and RT shadows.

## Establish the rate of real work

With FSR4 Quality alone, the [AMD watermark](docs/images/watermark.webp) identified the local 4.1.2 reconstruction path. In the no-FG control, each presented frame corresponded to two top-level acceleration structure builds. The same scene supplied the calibration for later rows. Enabling just NR changed the rate from 95.08 to 76.71 FPS. Enabling just MFG gave 82.87 rendered FPS and 248.67 presents/s. This was enough to test the features independently.

## Combine the stages

The combined test measured 68.49 rendered FPS and 205.51 presents/s. The NR sidebar sometimes showed zero layers or FG off while the [history](docs/images/diagnostics.webp) counted completed evaluations. Per-present text was ambiguous. GPU timings and the F6 off/on sequence made execution independently visible. A second frame-generation replacement stayed outside the payload.

## Spend GPU time where it matters

RT shadows doubled direct ray calls per frame. Their contribution in this interior was subtle. Native rendering increased median neural GPU time from 2.33 to 4.92 ms. Moving neural processing after reconstruction cost 4.99 ms and dropped base rendering below 60 FPS. The retained profile runs NR at the internal resolution, with hardware RT on and RT shadows off.

## Test two pacing changes

The display probe measured far fewer framebuffer changes than submitted frames. A cap of 186 presents/s yielded 62 rendered FPS but only 59.22 framebuffer changes/s. Forced sync improved the latter to 107.70/s while cutting base rendering to 35.98 FPS. During a pan the ratio fell to 2.27×. The camera response estimate also rose to 139.16 ms. Both changes were removed.

## Verify the actual installation

The first live rollback restored the Win64 tree and settings. After reinstallation the actual game files were run twice through Steam Runtime on the isolated prefix. The two stable intervals measured 68.42 and 68.48 rendered FPS. Dialogue, movement, save reload, return to menu, normal exit and relaunch were checked. The results apply to this scene with the expansion mounted.

## Check for duplicated images

Sampling the XWayland window alone could miss generated frames. An independent diagnostic in the disposable copy read a small strip from 320 consecutive swapchain images. The first readiness check rejected the swapchain because it carried extra timing flags. The revised diagnostic required an existing transfer-source capability and excluded protected and split-instance images. It made no changes to the normal benchmark layer.

Every adjacent strip moved in the same direction during the one-way pan. The [motion data](docs/data/motion.csv) support intermediate image generation before compositing. The diagnostic serialized readback, so it contributed no FPS estimates to the matrix.

[Read the report](REPORT.md) · [Data guide](DATA.md) · [Troubleshooting](TROUBLESHOOTING.md)


## December 22 UTC · DLSS Enabler 4.11.0.25 TRUNK

Verified a privately supplied single-DLL archive. Checked PE architecture, file version, export compatibility and hashes. Preserved the working 4.9 state before changing either managed file. The updated public helper retains compatibility with original journals and recognizes both pinned releases for new installs.

Repeated the same Incognito scene with 4.9, 4.11 defaults, an Overdrive request and explicit GhostBuster 3.7 antighosting. The first 4.9 orchestration stopped after collecting camera responses and was finished using the game controls. The initial GB run lost HUD data when its harness stopped. It exited through the game menu and was replaced with a full repeat. A later pair reversed the order of 4.9 and 4.11 with GB.

The installed test changed the headless provider and OptiScaler flags. Both installed launches used cloned player data. The first included a walk through the ship, dialogue, an F6 comparison, loading a copied save and returning to the main menu. The second repeated the 30-second measurement, F6 check, camera pan and clean exit. The [update report](ENABLER.md) gives both results.

A separate timer around 21 compute dispatches measured a reduction of 0.061 ms while stationary and about 0.050 ms during movement. The two follow-ups on the optional Overdrive request produced no matching warp dispatches. The retained profile has static 3× and antighosting. The original December 19 data stays available for comparison.

## December 24 UTC · DLSS Enabler 4.11.0.26 TRUNK

**Preparation.** A new snapshot covered the live game directory, original Steam prefix, separate test prefix, saved games, plugin directory, configuration and installation journal. The archive contained one unsigned 64-bit DLL with the expected version. All 688 export names and ordinals matched the .25 build.

**A saved neural layer.** The player’s NR Control settings had saved a `[Layer1]` section since the previous tests. The verifier initially refused the changed file. We checked the hotfix parser and found the saved layer could override the main placement. In this instance all 121 shared settings matched. The two additional fields selected RenoDX before reconstruction. The updated helper checks the original settings against the journal and accepts only a fully matching layer. A changed placement still fails. No live NR setting was rewritten.

**Matched builds.** The four isolated game trials ran in the order .25, .26, .26, .25. Two diagnostic camera turns sampled image motion and established the compute sequences. Four separate GPU timing runs used the same build order as the gameplay comparison. During a camera pan, the two interpolation sequences used 0.21 ms less GPU time. The gameplay comparison recorded 0.77 more rendered FPS, with a 1.07% shorter movement interval on .26. The optical-flow timing stayed within half a percent.

**Graphics matrix.** The same original save and seven graphics profiles were retested. For the after-upscaling case, both the global hook and the saved layer were changed in the disposable copy. F6 tests used actual GPU samples. The screenshot-pair shortcut stayed out of these measurements.

**Reversibility.** The public instructions were exercised with a copied Steam directory and an isolated home. The upstream tools re-extracted the model from the supplied 310.9.16 source and the optimized network matched the known hash. The game directory and prefix matched their initial state after rollback. The new helper also verified and reversed .25 and 4.9 installs made with the earlier helper. A separate rehearsal of the in-place switch checked that the saved NR file and unrelated edits survived upgrades and downgrades.

**Making the route repeatable.** The [motion markers](docs/data/route-legs.csv) show the actual timings of all published gameplay pans and the separate diagnostic motions. The [portable prompt](BENCHMARK.md) recommends fixed deadlines and checks on both elapsed time and visible travel for new studies. The [redacted startup logs](ENABLER_LOGS.md) link back to each Enabler test, including the two discarded attempts.

**Final checks.** The installed game averaged 68.92 rendered FPS on its first launch and 68.89 on relaunch. The game loaded a copied save, ran the F6 test, opened a conversation and returned to first-person play after a reload. The [December 24 report](TRUNK26.md) includes the individual runs, limitations and first-person captures.

## December 24, 2026 UTC · DLSS Enabler 4.11.0.40 TRUNK

**Scope and recovery.** The new private ZIP contained an unsigned x86-64 DLL reporting 4.11.0.40 with the same 688 exports as .26. We took a fresh snapshot of the live and isolated directories, kept Steam on .26 and switched only the provider in the comparison profiles. A cloned Proton prefix and separate game copy kept the tests away from the live saves. The [tested hashes](THIRD_PARTY.md) let the setup helper verify either build.

**Fresh controls.** Three save resets preceded the eight primary launches. We sent 380 camera updates on absolute deadlines, moved response tests and menus after the pan, and checked two landmarks. The [chronology](docs/data/trunk40/routes.csv) gives the accepted launch order and the [attempt ledger](docs/data/trunk40/exclusions.csv) records 13 exclusions. Together they account for 50 processes, including the pilots and diagnostic runs. One early diagnostic had no image readback. We rebuilt that layer and reran the .26 control. All six published motion probes used the same readback build.

**Version comparison.** The .40 build increased stationary render rate by 0.82% and pan rate by 0.46%. Motion produced essentially the same primary framebuffer change rate. Peak adapter VRAM fell by 0.49 GiB at rest. A separate pair of controls per version with the host overlay and file logging off measured 6.628 to 6.109 GiB of resident game-client VRAM. We kept each class of measurement separate in the [paired analysis](docs/data/trunk40/comparison.csv).

**GPU checks.** The second interpolation pass began on a 40 × 23 dispatch on .40, versus 214 × 120 on .26. We verified the boundaries independently in the [cycle records](docs/data/trunk40/cycle.csv) before timing. Median time for both passes in the pan averaged 0.76636 ms on .26 and 0.69271 ms on .40 across two repeats. The numeric, text and module-directory latency requests all produced the same labeled work as the default, without a verified warp dispatch.

**Play test.** The .40 overlay-off sample rendered 69.59 FPS stationary and 67.77 during the camera pan. The same process reached Niles Abara, toggled neural rendering during dialogue, loaded the saved scene and returned to the menu. A fresh process reached 69.56 FPS at rest. The [complete .40 report](TRUNK40.md) links the captures and event streams. The [versioned log archive](ENABLER_LOGS.md) now contains 95 redacted startup files, including 28 from .40.

**Restoration.** The live game files, prefix, saves and restored test directories matched the pre-test snapshot. Steam advanced the last-played timestamp in its game manifest. We left that change intact. A separate disposable installation verified the .40 setup and rollback instructions. The launch profile used for everyday play remains on .26.

## December 25, 2026 UTC · Pacing with .40 and experimental .41

A new test separated the provider change from the VKD3D option. Three uninterrupted unflagged pairs and four more unflagged pairs from a balanced experiment measured a mean .41 difference of −0.044 rendered FPS in motion. A break and two focus losses disrupted the fourth direct pair. A control returned to the reference coordinates but failed all 20 camera probes. We retained those controls outside the main result and added in-flight patch reads for subsequent comparisons.

All eight within-build comparisons showed shorter p99 gaps with `skip_application_workarounds`. On .41 the primary framebuffer changed 142.55 times/s during the pan and 89.26 times/s in dialogue with skip. A follow-up restored `no_staggered_submit` and the bursts returned on both versions. The [queue traces](docs/data/pacing/queue-volume.csv) show roughly twice as many graphics submit calls with similar command-buffer totals when using skip.

All 71 launches have [redacted startup logs](ENABLER_LOGS.md). The [full study](PACING.md) separates 26 matched launches, the additional controls and independent GPU diagnostics. The live installation remained on .26. No global option was applied.
