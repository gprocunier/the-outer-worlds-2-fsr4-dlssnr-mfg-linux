# Reproduce the tested profile

The reference installation was The Outer Worlds 2 with Side Effects Guaranteed, Steam AppID 1449110, build 27313734, on Fedora 45 KDE Wayland. It used the RX 9070 XT, Mesa RADV 26.3.2, GE-Proton11-17-x86_64 and Steam Linux Runtime 4. The [latest report](TRUNK26.md) covers the results and limitations. This experimental profile is pinned to those game files.

The example below stages the .40 candidate in a clean installation. Its gameplay measurements came from an isolated copy of the same Steam build. The existing .26 installation stayed in place. For an earlier provider, use its own matching archive and checksums. Never stack two providers.

## 1. Establish a baseline

Run the game once and exit normally. Use Steam's storage settings to locate the library that contains the game and its compatdata. Use your own path for `APPS`. The reference PC had its game on a separate drive. Run the commands in this guide from the project root as the Steam user, in the same Bash session.

```bash
set -euo pipefail
umask 077
APPS="$HOME/.local/share/Steam/steamapps"
GAME="$APPS/common/TheOuterWorlds2"
WIN="$GAME/Arkansas/Binaries/Win64"
PREFIX="$APPS/compatdata/1449110"
scripts/tow2 doctor --steamapps "$APPS"
```

Doctor checks the manifest, the shipping executable's SHA-256, the expansion pak's presence and an RX 9070 XT with RADV 26.2 or newer. It needs `vulkaninfo`. Confirm the selected compatibility tool in Steam. The reference launch option was already `PROTON_FSR4_UPGRADE=4.1.1 %command%`. GE-Proton selected the native DXGI proxy in the two installed tests without an added override. No global changes are needed.

## 2. Back up before modifying

Close the game and wait for Steam Cloud to finish. Make a private copy on a filesystem with adequate space and support for symbolic links. This example creates a new directory every time, copies the whole prefix including saves and verifies the copied regular files. Keep separate backups of any save locations outside the prefix.

```bash
mkdir -p "$HOME/Games"
WORK=$(mktemp -d "$HOME/Games/tow2-private-XXXXXXXX")
mkdir "$WORK/backup" "$WORK/kit" "$WORK/package" "$WORK/kit/staged-nr"
cp -a --reflink=auto "$WIN" "$PREFIX" "$APPS/appmanifest_1449110.acf" "$WORK/backup/"
cp -a --reflink=auto "$GAME/Engine/Plugins/Runtime/Nvidia" "$WORK/backup/"
(
    cd "$WORK/backup"
    find Win64 1449110 Nvidia appmanifest_1449110.acf -type f -print0 |
        sort -z | xargs -0 sha256sum > files.sha256
    sha256sum -c --quiet files.sha256
)
diff -qr --no-dereference "$WIN" "$WORK/backup/Win64"
diff -qr --no-dereference "$PREFIX" "$WORK/backup/1449110"
printf 'Keep this private directory %s\n' "$WORK"
```

The helper also journals the exact game settings before and after deployment. Leave the full backup intact. Replacing a prefix after playing can undo progress, so prefer the targeted rollback below.

## 3. Prepare a private kit

Use the [component references and hashes](THIRD_PARTY.md). The procedure requires Bash, GNU coreutils, tar, unzip and Python 3.11+. Obtain the Linux Vulkan hotfix package, OptiPatcher ASI and the pinned Enabler ZIP from sources you trust. Supply your own valid `nvngx_dlssnr.dll` 310.9.16 or its ZIP. Keep all four outside the repository. Adjust the four input paths as required. The tested 4.11.0.40 TRUNK archive was supplied privately. The DLL was unsigned. Inspect its origin before use. This repository does not host it.

The helper also accepts 4.11.0.26 TRUNK, 4.11.0.25 TRUNK and 4.9.0.15 stable. For an earlier version, change the archive path and both [Enabler hashes](THIRD_PARTY.md) below to the corresponding pair. All four versions reserve F5 for quicksave and use F7 for the NR screenshot pair. The stable version keeps the original Enabler dispatch defaults.

```bash
NR="$HOME/Downloads/DLSSNR-AMD-Vulkan-Linux-0.1.1-alpha-hotfix-x86_64.tar.gz"
PATCH="$HOME/Downloads/OptiPatcher.asi"
FG="$HOME/Downloads/DLSS Enabler 4.11.0.40 TRUNK.zip"
MODEL="$HOME/Downloads/nvngx_dlssnr.dll"

check_tow2_digest() {
    printf '%s  %s\n' "$1" "$2" | sha256sum --check -
}
check_tow2_digest d68af89d679b77299e7554256717c7a66b256a7e439983c9b2631f5022764b13 "$NR"
check_tow2_digest c8fc02b5d0a43cb1c7701d207127b8d303d802b8a3e0c0b4e8e12158233dbd90 "$PATCH"
check_tow2_digest e7f623ddeb964321b16ab1480fbca07093f5246b438d2fdcfa468a040676094b "$FG"
tar -xzf "$NR" -C "$WORK/package"
cp "$PATCH" "$WORK/kit/OptiPatcher.asi"
unzip -p "$FG" version.dll > "$WORK/kit/version.dll"
check_tow2_digest 7ca4c024566f292243ba0006da63176cd88063ef6ef887e7ee92ef6d8815a0e2 "$WORK/kit/version.dll"
(
    cd "$WORK/package"
    TMPDIR="$WORK" bash install.sh "$WORK/kit/staged-nr" optiscaler \
        --model CC_SMALL_FP8_OPTIMIZED --renodx --no-lumenite --dll "$MODEL"
)
check_tow2_digest af5190597f1b5765d19b5d5881e23d3727ba0e0e2a0217d84778d90b932ac4f4 \
    "$WORK/kit/staged-nr/dlssnr-amd/CC_SMALL_FP8_OPTIMIZED.bin"
```

The upstream extractor verifies the DLL and the model entries before producing the optimized weights. Point the installer at the empty staging directory. The helper places version.dll only at `OptiScaler/dlss-enabler-headless.dll` in the game. A root-level version.dll or a second Enabler installation would change the loader chain.

## 4. Preview, apply and verify

```bash
scripts/tow2 status --steamapps "$APPS"
scripts/tow2 install --steamapps "$APPS" --kit "$WORK/kit"
```

For an existing deployment, `install` verifies the active version. To change versions with this helper, first verify that both kits are available and that the original deployment belongs to this helper. Use the rollback instructions below, then preview the new installation. An older journal that predates the F7 remap remains verifiable and reversible. Other deployment tools keep their own journals.

The preview checks the combined hashes of all 1,135 managed files after applying [OptiScaler settings](config/optiscaler.ini) and [NR settings](config/dlssnr-amd.ini). It checks collisions and shows the changes to [game settings](config/game.ini). The reference system changed seven values. Other baselines can differ. These are partial INI sections and must be merged into matching templates. Do not overwrite a full settings file with a snippet.

If the preview matches your intended setup and the backup is verified, apply it with the game closed.

```bash
scripts/tow2 install --steamapps "$APPS" --kit "$WORK/kit" --apply
scripts/tow2 verify --steamapps "$APPS"
```

Keep the journal path printed by the helper. It lives under `$XDG_STATE_HOME/tow2-graphics`, defaulting to `~/.local/state/tow2-graphics`, keyed by the resolved library path. Steam configuration, Streamline libraries and saves stay outside the helper's write set. Existing unowned proxies cause an early stop. The host is activated last.

## 5. Validate in gameplay

1. Launch through Steam. Check 2560 × 1440, Very High, hardware RT on, ray-traced shadows off, motion blur 0%, DLSS Quality and DLSS-G 3×. The DLSS selections supply the inputs for the modded path. Keep the game's separate FSR frame interpolation disabled.
2. Load a save. Use Insert for [OptiScaler](docs/images/rev40-host.webp). Check FSR 4.1.2, FP8 active, preset 1, 1705 × 960 to 2560 × 1440, Enabler on and 3×. For TRUNK, check DE 4.11.0.40, GB 3.7 and raw flags `10100000` in hexadecimal. Antighosting is enabled. The debug overlays and Overdrive warp are off. Use End for [NR Control](docs/images/control.webp). Confirm the optimized FP8 network, Quality, RenoDX and placement before the upscaler.
3. Inspect Status and Diagnostics over time. Check one pass, actual input size and an increasing count of completed evaluations. Compare the same view with F6 off and on. F5 remains quicksave. F7 captures an NR off/on pair and may temporarily change placement. The original December 19 recording used F5 for that pair. Check Status again after taking paired screenshots.
4. Exercise the camera, HUD, dialogue, save reload, menu return, clean exit and relaunch. Use a separate prefix and a copied save for controlled tests. The [data guide](DATA.md) explains the counters and the [adaptation guide](ADAPTATION.md) covers controls. Verifying the files cannot confirm live performance.
5. If a check fails, consult [troubleshooting](TROUBLESHOOTING.md). Limit each failed stage to two evidence-based changes. Restore that stage if both fail.

## 6. Roll back

Close the game, allow synchronization to finish and run

```bash
scripts/tow2 rollback --steamapps "$APPS"
scripts/tow2 rollback --steamapps "$APPS" --apply
scripts/tow2 status --steamapps "$APPS"
```

The preview names the transaction. Applying rollback validates ownership and backup hashes, deactivates the proxy, removes recorded files and restores graphics values still at the installed settings. It archives modified managed INIs and known generated logs or caches. Later user changes and unrecognized files remain. A changed binary or linked target blocks removal for review. Reconcile that file against your backup before retrying.

The private original deployment and the public CLI have separate journals. The original operator should keep using the tool that installed the live copy. The public CLI was rehearsed separately against a disposable copy.
