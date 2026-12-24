"""Known inputs for this Steam build. Patches only live keys in the named section."""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"
GE = "/Script/Arkansas.IndianaGameUserSettings"
ENABLERS = {
    "7ca4c024566f292243ba0006da63176cd88063ef6ef887e7ee92ef6d8815a0e2": "4.11.0.40",
    "100bc6f0310567e2e6b79361cc4f748686a4a6d23d85a2be926a9f30caa69f77": "4.11.0.26",
    "1ba81a0922e11629217ce04caaca62d9148e84a8615d2d861dfb95c3fa623dfe": "4.11.0.25",
    "f131734e9bf1fd191a9f60fad54231cd88e45ada3c957bd02c8763f8e9ad4440": "4.9.0.15",
}
PAYLOADS = {
    "4.11.0.40": "704d54690da13f231dde08db7e58321129844650bd23a38bade53177176de9c8",
    "4.11.0.26": "d86bd1728d00229d4eb7638682091330624627bf6a2a848bc547625354959c63",
    "4.11.0.25": "94fb06b4f1439f772fb412c93d9bb3519dd0aa2180b246270d850880a9654f56",
    "4.9.0.15": "052b187b8d7f406c68056388fb0203d0580165b3bc98705b21c42df8ec800bde",
}
# The original public build used the packaged F5 capture key. Keep its journal reversible.
ORIGINAL = "9f698e1316f86874e664a2475f3fd6cb86ac05e9464a6b357ebfa6cf2e8af1f9"
PROVIDER = "OptiScaler/dlss-enabler-headless.dll"
PATCHER_HASH = "c8fc02b5d0a43cb1c7701d207127b8d303d802b8a3e0c0b4e8e12158233dbd90"
MODEL_HASH = "af5190597f1b5765d19b5d5881e23d3727ba0e0e2a0217d84778d90b932ac4f4"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def parse(data):
    section = ""
    for index, line in enumerate(data.decode("utf-8-sig").splitlines()):
        if m := re.match(r"^\s*\[([^\]]+)\]", line):
            section = m[1].strip()
            yield index, section, None, None
        elif m := re.match(r"^\s*([.A-Za-z_0-9]+)\s*=\s*(.*)$", line):
            yield index, section, m[1], m[2].strip()


def saved_reno_layer(data, expected):
    """Recognize the single-layer copy written by the Vulkan NR Control hotfix.

    The base INI must still match the journal after CRLF normalization. Accept only a
    complete mirror of the per-layer keys, with the original RenoDX placement.
    """
    base, marker, section = data.replace(b"\r\n", b"\n").partition(b"\n[Layer1]\n")
    if not marker or hashlib.sha256(base).hexdigest() != expected:
        return False
    global_only = {
        "NROutputRect",
        "NeuralUplift",
        "NRHookPoint",
        "NRScreenshotFormat",
        "NRScreenshotMaxMB",
        "NRScreenshotLayout",
        "NRScreenshotKey",
        "NRToggleKey",
        "NRScreenshotSource",
        "NRScreenshotJpegQuality",
    }
    wanted = {}
    hook = None
    for _, group, key, value in parse(base):
        if key is None and re.fullmatch(r"Layer\s*\d+", group, re.IGNORECASE):
            return False
        if group == "RenoDX" and key:
            if key == "NRHookPoint":
                hook = value
            if key not in global_only:
                wanted[key] = value
    if hook not in ("0", "1") or wanted.get("Enabled") != "1":
        return False
    wanted.update(Processing="RenoDX", Placement="before" if hook == "1" else "after")
    found = {}
    for line in section.splitlines():
        match = re.fullmatch(rb"([A-Za-z0-9_]+) = ([ -~]*)", line)
        if match is None:
            return False
        key, value = (part.decode("ascii") for part in match.groups())
        if key in found:
            return False
        found[key] = value
    return found == wanted


def patch(data, settings, *, nr=False):
    lines = data.splitlines(keepends=True)
    needed = {(s, k): str(v) for s, values in settings.items() for k, v in values.items()}
    seen = set()
    for i, s, k, value in parse(data):
        if nr and re.fullmatch(r"Layer\s*\d+", s, re.IGNORECASE):
            raise ValueError(f"Layer override [{s}] would supersede RenoDX")
        if (s, k) not in needed:
            continue
        if (s, k) in seen:
            raise ValueError(f"Duplicate [{s}] {k}")
        seen.add((s, k))
        ending = lines[i][len(lines[i].rstrip(b"\r\n")) :]
        lines[i] = (
            re.sub(
                rb"^(\s*[^=]+?\s*=\s*).*?$",
                lambda m, val=needed[s, k]: m[1] + val.encode(),
                lines[i].rstrip(b"\r\n"),
            )
            + ending
        )
    missing = set(needed) - seen
    # This key is parsed by nr_pe_config.cpp:652 but absent from the packaged template.
    if nr and missing == {("RenoDX", "NRFrameReuse")}:
        (pos,) = (i for i, s, k, v in parse(data) if (s, k) == ("RenoDX", "NRPasses"))
        sep = b"\r\n" if b"\r\n" in data else b"\n"
        lines.insert(pos + 1, b"NRFrameReuse = 0" + sep)
    elif missing:
        raise ValueError(f"Missing settings {sorted(missing)}")
    new = b"".join(lines)
    actual = {(s, k): v for _, s, k, v in parse(new)}
    if any(actual.get(key) != val for key, val in needed.items()):
        raise ValueError("Settings failed to round-trip")
    return new


def read_options(name):
    settings = {}
    for _, group, key, value in parse((CONFIG / (name + ".ini")).read_bytes()):
        if key is None:
            if group in settings:
                raise ValueError(f"Duplicate group {group}")
            settings[group] = {}
            continue
        if key in settings[group]:
            raise ValueError(f"Duplicate key {key}")
        settings[group][key] = value
    return settings


def game_options(stage):
    if stage != "full":
        raise ValueError("Only the verified full profile is supported")
    return read_options("game")


def changed_settings(before, after):
    """Keep repeated, unrelated UE array entries out of the change preview."""
    keys = game_options("full")
    original = {(s, k): v for _, s, k, v in parse(before) if k in keys.get(s, {})}
    for _, section, key, value in parse(after):
        if key in keys.get(section, {}) and original.get((section, key)) != value:
            yield section, key, value


def opti_options(version):
    if version not in PAYLOADS:
        raise ValueError("Unsupported Enabler version")
    settings = read_options("optiscaler")
    if version == "4.9.0.15":
        del settings["NvngxFG"]
    return settings


def payload(kit):
    """Build the tested Win64 layout in memory from private, operator-supplied inputs."""
    stage = kit / "staged-nr"
    required = (
        stage / "dxgi.dll",
        stage / "vulkan-1.dll",
        stage / "OptiScaler.ini",
        stage / "dlssnr-amd.ini",
        kit / "OptiPatcher.asi",
        kit / "version.dll",
    )
    for path in required:
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Missing or linked input {path}")
    version = ENABLERS.get(sha(kit / "version.dll"))
    if version is None or sha(kit / "OptiPatcher.asi") != PATCHER_HASH:
        raise ValueError("Unexpected Enabler or OptiPatcher release")
    paths = {}
    for folder in ("OptiScaler", "dlssnr-amd"):
        base = stage / folder
        if base.resolve() != base or not base.is_dir():
            raise ValueError(f"Missing or linked directory {base}")
        for f in sorted(base.rglob("*")):
            if f.is_symlink() or not (f.is_file() or f.is_dir()):
                raise ValueError(f"Unsupported staged path {f}")
            if f.is_dir() or f.name in ("dlssg_to_fsr3_amd_is_better.dll", "Streamlined_fetcher_windows.bat"):
                continue
            paths[str(f.relative_to(stage))] = f
    if sha(stage / "dlssnr-amd/CC_SMALL_FP8_OPTIMIZED.bin") != MODEL_HASH:
        raise ValueError("Unexpected NR model")
    paths["dxgi.dll"] = stage / "dxgi.dll"
    paths["vulkan-1.dll"] = stage / "vulkan-1.dll"
    paths["OptiScaler/plugins/OptiPatcher.asi"] = kit / "OptiPatcher.asi"
    paths[PROVIDER] = kit / "version.dll"
    paths["OptiScaler.ini"] = patch((stage / "OptiScaler.ini").read_bytes(), opti_options(version))
    config = patch((stage / "dlssnr-amd.ini").read_bytes(), read_options("dlssnr-amd"), nr=True)
    paths["dlssnr-amd.ini"] = config
    paths["dlssnr-amd/dlssnr-amd.default.ini"] = config
    return paths


def merge_rollback(current, original, installed, settings):
    """Revert only the graphics values we changed and that the player hasn't since edited."""
    if current == installed:
        return original

    def read(data):
        out = {}
        for _, s, k, v in parse(data):
            if k not in settings.get(s, {}):
                continue
            if (s, k) in out:
                raise ValueError(f"Duplicate [{s}] {k} during restore")
            out[s, k] = v
        return out

    before, after, now = map(read, (original, installed, current))
    restore = {}
    for (s, k), v in before.items():
        if after[s, k] != v and now.get((s, k)) == after[s, k]:
            restore.setdefault(s, {})[k] = v
    return patch(current, restore)
