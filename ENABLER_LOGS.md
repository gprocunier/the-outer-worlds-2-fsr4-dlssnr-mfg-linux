# DLSS Enabler logs by version

These are redacted copies of `dlss-enabler.log` from **166 launches** of The Outer Worlds 2 on Steam build 27313734. For a quick comparison, open the representative run for each version. For an issue during a specific test, match the version, date and run alias in the [log index CSV](docs/data/enabler-logs/index.csv).

| Build | Representative run | Another launch | All logs in one text file |
| --- | --- | --- | --- |
| 4.11.0.41 experimental | [25 Dec · default](docs/data/enabler-logs/4.11.0.41/2026-12-25/ax-cross-41-base-14/dlss-enabler.log) | [25 Dec · skip](docs/data/enabler-logs/4.11.0.41/2026-12-25/ax-cross-41-skip-13/dlss-enabler.log) | [35 logs](docs/data/enabler-logs/4.11.0.41/all.txt) |
| 4.11.0.40 TRUNK | [24 Dec · overlay off](docs/data/enabler-logs/4.11.0.40/2026-12-24/t40-trunk/dlss-enabler.log) | [24 Dec](docs/data/enabler-logs/4.11.0.40/2026-12-24/t40-relaunch/dlss-enabler.log) | [64 logs](docs/data/enabler-logs/4.11.0.40/all.txt) |
| 4.11.0.26 TRUNK | [24 Dec](docs/data/enabler-logs/4.11.0.26/2026-12-24/trunk/dlss-enabler.log) | [24 Dec](docs/data/enabler-logs/4.11.0.26/2026-12-24/relaunch/dlss-enabler.log) | [32 logs](docs/data/enabler-logs/4.11.0.26/all.txt) |
| 4.11.0.25 TRUNK | [22 Dec](docs/data/enabler-logs/4.11.0.25/2026-12-22/trunk/dlss-enabler.log) | [22 Dec](docs/data/enabler-logs/4.11.0.25/2026-12-22/relaunch/dlss-enabler.log) | [21 logs](docs/data/enabler-logs/4.11.0.25/all.txt) |
| 4.9.0.15 | [19 Dec](docs/data/enabler-logs/4.9.0.15/2026-12-19/installed/dlss-enabler.log) | [19 Dec](docs/data/enabler-logs/4.9.0.15/2026-12-19/relaunch/dlss-enabler.log) | [14 logs](docs/data/enabler-logs/4.9.0.15/all.txt) |

The version line identifies the initialized build. The module line identifies the headless route. All 166 files end at `[MAIN] DLL Loaded`. They do **not** contain frame rates, neural evaluations, interpolation timings or a shutdown record. Use the [pacing study](PACING.md), [earlier runtime evidence](TRUNK40.md) and [timing data](DATA.md) for those questions.

## Reading the startup messages

- **Missing INI** appears in 154 logs, including the installed profiles. The host controlled the tested headless path. The message does not by itself mean generation failed.
- **Hybrid** labels 12 experimental launches with both the native DLSSG disable message and the hybrid MFG request. Those lines do not establish that latency warping ran. Compare the [latest tests](TRUNK40.md) with the [earlier experiments](TRUNK26.md).
- **Streamline Interposer already loaded** appears once per launch. The warning is intact. Establish the active provider count independently with the module trace and frame evidence.

The flags displayed beside each test come from that run’s preserved OptiScaler configuration. The host selected the defaults for `auto`. The explicit `0x10100000` setting requested antighosting and Ignore UI texture. These settings supply context for the logs. The [dispatch comparison](TRUNK40.md) tests whether the GPU work changed.

The first four studies contributed **95 logs** from 53 gameplay launches, 17 motion probes, 10 GPU timing probes, 3 camera pilots and 12 excluded attempts. Two of the excluded logs came from earlier studies. The [.40 study](docs/data/trunk40/exclusions.csv) excluded 13 attempts. Ten used Enabler and have startup logs here. The other three used the original settings or FSR4 alone. The score tables omit every rejected attempt.

The pacing study added **71 logs**. Of those, 26 launches supplied matched scores, 4 tested submission settings, 4 checked generated motion, 3 timed the GPU passes, 4 traced queues and 2 covered dialogue and reloading. The other 28 cover three pilots, three separate controls, 19 failed camera checks, two focus losses and one interrupted startup. Select `run` in the [ledger](docs/data/pacing/launches.csv) to distinguish the roles. That study used `0x10100000` throughout.

## Version 4.11.0.41

[Read the pacing study](PACING.md) · [View all .41 logs](docs/data/enabler-logs/4.11.0.41/all.txt) · [Launch order and actual VKD3D settings](docs/data/pacing/launches.csv)

The experimental .41 build was supplied for testing. We publish observations and redacted startup text only. The first accepted [default candidate](docs/data/enabler-logs/4.11.0.41/2026-12-25/ax-main-41-base-12-r1/dlss-enabler.log) and the [gameplay review](docs/data/enabler-logs/4.11.0.41/2026-12-25/ax-review-41-skip-final/dlss-enabler.log) show the same startup messages. Check the launch ledger for the active VKD3D options.

<!-- LOGS 4.11.0.41 -->

## Version 4.11.0.40

Of the 64 logs for .40, 28 come from the December 24 [memory comparison](TRUNK40.md) and 36 come from the December 25 [pacing study](PACING.md). Compare the first matching [default](docs/data/enabler-logs/4.11.0.40/2026-12-25/ax-cross-40-base-11/dlss-enabler.log) and [skip](docs/data/enabler-logs/4.11.0.40/2026-12-25/ax-cross-40-skip-12/dlss-enabler.log) trials.


[Browse .40 files](https://github.com/gprocunier/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/tree/main/docs/data/enabler-logs/4.11.0.40) · [Read the .40 study](TRUNK40.md) · [Measurements](docs/data/trunk40/matrix.csv) · [All .40 logs](docs/data/enabler-logs/4.11.0.40/all.txt)

For a direct comparison, open [the first .26 control](docs/data/enabler-logs/4.11.0.26/2026-12-24/t40-control/dlss-enabler.log) and [the first .40 candidate](docs/data/enabler-logs/4.11.0.40/2026-12-24/t40-full/dlss-enabler.log). Both used the same instrumented host and explicit flags. The [overlay-off .40 launch](docs/data/enabler-logs/4.11.0.40/2026-12-24/t40-trunk/dlss-enabler.log) included dialogue and save loading. The [latency request](docs/data/enabler-logs/4.11.0.40/2026-12-24/t40-latency/dlss-enabler.log) used the default flags. All .40 launches ran in an isolated game copy.

Two studies used .26 on 24 December. The `t40-` prefix identifies the .26 controls and .40 tests in the later comparison. The index keeps the exact dataset and key for each launch. Entries can have identical redacted bytes if their build and startup messages match.

<!-- LOGS 4.11.0.40 -->

## Version 4.11.0.26

[Browse all .26 files](https://github.com/gprocunier/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/tree/main/docs/data/enabler-logs/4.11.0.26) · [December 24 results](TRUNK26.md) · [Measurements](docs/data/trunk26/matrix.csv)

In the earlier .25 vs .26 comparison the two matched .26 candidate runs are [full](docs/data/enabler-logs/4.11.0.26/2026-12-24/full/dlss-enabler.log) and [repeat](docs/data/enabler-logs/4.11.0.26/2026-12-24/repeat/dlss-enabler.log). The installed run and relaunch were measured separately.

<!-- LOGS 4.11.0.26 -->

## Version 4.11.0.25

[Browse all .25 files](https://github.com/gprocunier/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/tree/main/docs/data/enabler-logs/4.11.0.25) · [December 22 results](ENABLER.md) · [Measurements](docs/data/enabler/matrix.csv)

For the same-day .26 comparison use the December 24 [control](docs/data/enabler-logs/4.11.0.25/2026-12-24/control/dlss-enabler.log) and [controlrepeat](docs/data/enabler-logs/4.11.0.25/2026-12-24/controlrepeat/dlss-enabler.log). The December 22 series used .25 as the candidate against 4.9.

<!-- LOGS 4.11.0.25 -->

## Version 4.9.0.15

[Browse all 4.9 files](https://github.com/gprocunier/the-outer-worlds-2-fsr4-dlssnr-mfg-linux/tree/main/docs/data/enabler-logs/4.9.0.15) · [December 19 results](REPORT.md) · [Measurements](docs/data/matrix.csv)

The original installation used 4.9. The [legacy](docs/data/enabler-logs/4.9.0.15/2026-12-22/legacy/dlss-enabler.log) and [legacyrepeat](docs/data/enabler-logs/4.9.0.15/2026-12-22/legacyrepeat/dlss-enabler.log) logs belong to the later comparison on December 22.

<!-- LOGS 4.9.0.15 -->

## Provenance and privacy

We checked every exported transcript against its source, version and run assignment. The 155 logs from December 22 through 25 have provider digests matching the [published fingerprints](THIRD_PARTY.md). The 11 December 19 records predate per-launch provider checksums and leave that field empty. A startup log can exist without a scored sample. The interrupted December 25 launch had a startup transcript and a staged payload digest but no process sample.

Every original message, severity and warning is represented in order. In each file all messages shared one timestamp at one-second precision and one thread. `[+0s]` is relative to that first line. `T1` and `P1` are local aliases, and `<game>` and `<system>` replace directory roots. Text uses LF line endings. No raw logs, command lines containing arguments, machine paths or account identifiers are distributed. The 166 launches reduce to **eight distinct public transcripts** after these substitutions. Matching public hashes are expected. The version bundles add a path header before each copy.

The [index](docs/data/enabler-logs/index.csv) gives a path relative to its own folder, a SHA-256 of the redacted bytes and a dataset relative to `docs/data/`. For the December 25 study, join `key` to `run` in `pacing/launches.csv`. Only rows with corresponding entries in `pacing/samples.csv` have measured windows. In the December 24 .40 study, pilots use `routes.csv` and rejected attempts use `exclusions.csv`. For gameplay, join `key` to `run` in the named matrix and its neighboring `segments.csv`. For probe and dispatch JSON use the top-level key. For optical flow use the key under `versions`. For the original motion probe the key names a field in the single recorded object. The two earliest exclusions have no dataset. The later exclusions link to the attempt record and contribute no scores.

## Verify or adapt the export

Run `python3 scripts/enabler_logs.py` from a checkout with Python 3.11+ to validate the messages, version paths, joins, counts, public hashes and combined files. See [the verifier](scripts/enabler_logs.py). Like the [measurement replay](scripts/replay.py), this can verify the public material without access to private originals.

The optional `--redact PRIVATE_FILE --version BUILD` mode reads **one** private file and writes a reviewed-format transcript to standard output. Use it only on the exact startup format and game build covered here. Direct output to a new private staging file, inspect the result and compare it with the original before any publication. It refuses unexpected messages, paths, additional threads, multiple timestamp values and unknown builds. For another game, follow the [benchmark prompt](BENCHMARK.md) and review its schema separately. Never strip unrecognized errors merely to make this check pass.
