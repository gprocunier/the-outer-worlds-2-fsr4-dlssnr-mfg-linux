"""Per-game, collision-checked installs and journaled rollback. No Steam VDF or registry writes."""

import ctypes as c
import hashlib
import json
import os
import re
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from profiles import game_options, merge_rollback, parse, patch, saved_reno_layer, sha

CONFLICTS = {
    "dinput8.dll",
    "version.dll",
    "winmm.dll",
    "dbghelp.dll",
    "wininet.dll",
    "dxgi.dll",
    "d3d12.dll",
    "d3d11.dll",
    "xinput1_3.dll",
    "winhttp.dll",
    "vulkan-1.dll",
    "optiscaler.dll",
    "optiscaler.ini",
    "optiscaler",
    "dlssnr-amd",
    "dlssnr-amd.ini",
    "dlss-enabler-headless.dll",
    "dlss-enabler.ini",
    "dlssg_to_fsr3_amd_is_better.dll",
    "nvngx.dll",
    "_nvngx.dll",
    "nvngx_dlssg.dll",
    "dxvk.conf",
}
LOGS = ("OptiScaler.log", "dlss-enabler.log", "dlssnr-amd.log", "OptiPatcher.log")
RUNTIME = {*LOGS, "dlssnr-amd/control.bin", "dlssnr-amd/CC_SMALL_FP8_OPTIMIZED/pipeline.cache"}
USER_INIS = {"OptiScaler.ini", "dlssnr-amd.ini", "dxvk.conf"}
TX = re.compile(r"^[0-9]{8}T[0-9]{12}Z$")


def fingerprint(files):
    return digest(json.dumps(files, sort_keys=True, separators=(",", ":")).encode())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write(path, data, mode=0o600, expected=None):
    """Atomic replacement with a same-directory scratch file, refusing link targets."""
    if path.is_symlink() or path.parent.resolve() != path.parent:
        raise RuntimeError(f"Unsafe path {path}")
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".tow2-")
    try:
        with os.fdopen(fd, "wb") as f:
            os.fchmod(f.fileno(), mode & 0o777)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if expected is not None and (path.is_symlink() or sha(path) != expected):
            raise RuntimeError(f"Concurrent change at {path}")
        os.replace(name, path)
        sync_dir(path.parent)
    finally:
        Path(name).unlink(missing_ok=True)


def publish(src, dest):
    """No-clobber rename on the target filesystem, including for directories."""
    rename = c.CDLL(None, use_errno=True).renameat2
    rename.argtypes = (c.c_int, c.c_char_p, c.c_int, c.c_char_p, c.c_uint)
    rename.restype = c.c_int
    if rename(-100, os.fsencode(src), -100, os.fsencode(dest), 1):
        raise OSError(c.get_errno(), os.strerror(c.get_errno()), str(dest))
    sync_dir(dest.parent)


def safe_name(name):
    path = Path(name)
    if not path.parts or path.is_absolute() or ".." in path.parts or str(path) != name or "\\" in name:
        raise RuntimeError(f"Invalid managed path {name}")
    if path.parts[0] not in {"OptiScaler", "dlssnr-amd", "dxgi.dll", "vulkan-1.dll", *USER_INIS}:
        raise RuntimeError(f"Invalid managed target {name}")
    if len(path.parts) > 1 and path.parts[0] not in ("OptiScaler", "dlssnr-amd"):
        raise RuntimeError(f"Invalid directory {name}")
    return path


def assert_plain(path):
    if path.resolve() != path or not path.is_file() or path.stat().st_nlink != 1:
        raise RuntimeError(f"Not an ordinary private file: {path}")


def validate_keys(data, settings):
    wanted = {(s, k): str(v) for s, keys in settings.items() for k, v in keys.items()}
    actual = {}
    for _, s, k, v in parse(data):
        if (s, k) in wanted:
            if (s, k) in actual:
                raise RuntimeError(f"Duplicate key [{s}] {k}")
            actual[s, k] = v
    return [
        f"[{s}] {k} = {actual.get((s, k), 'missing')} (expected {v})"
        for (s, k), v in wanted.items()
        if actual.get((s, k)) != v
    ]


class Deployment:
    def __init__(self, win, settings, history, idle):
        self.win = win
        self.settings = settings
        self.history = history
        self.idle = idle
        self.cursor = history / "active"
        if win.resolve() != win or not win.is_dir() or history.resolve() != history:
            raise RuntimeError("Unexpected directory or symlink")
        assert_plain(settings)

    def active(self):
        if not self.cursor.exists():
            return None
        assert_plain(self.cursor)
        name = self.cursor.read_text().strip()
        if not TX.fullmatch(name):
            raise RuntimeError("Invalid active transaction")
        work = self.history / name
        assert_plain(work / "manifest.json")
        doc = json.loads((work / "manifest.json").read_text())
        if (
            doc["id"] != name
            or doc["target"] != str(self.win)
            or doc["settings"] != str(self.settings)
            or doc["schema"] != 1
        ):
            raise RuntimeError("Journal belongs to another installation")
        roots = {safe_name(p).parts[0] for p in doc["files"]}
        if not set(doc["published"]) <= roots or ("pending" in doc and doc["pending"] not in roots):
            raise RuntimeError("Invalid deployment ownership metadata")
        if doc["profile"] != "full" or doc["keys"] != game_options("full"):
            raise RuntimeError("Inconsistent deployment settings")
        if doc["metadata"].get("payload") and fingerprint(doc["files"]) != doc["metadata"]["payload"]:
            raise RuntimeError("Changed deployment manifest")
        return work, doc

    def _save(self, work, doc):
        write(work / "manifest.json", (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode())

    def plan(self, stage, inputs, expected=None):
        self.idle()
        if self.active():
            raise RuntimeError("Deployment already present. Verify it or rollback before switching.")
        if not inputs or "dxgi.dll" not in inputs:
            raise RuntimeError("No host in payload")
        if len({s.casefold() for s in inputs}) != len(inputs):
            raise RuntimeError("Case-insensitive filename collision in package")
        roots = {safe_name(s).parts[0] for s in inputs}
        deny = CONFLICTS | {s.casefold() for s in roots | set(LOGS)}
        conflicts = [p.name for p in self.win.iterdir() if p.name.casefold() in deny]
        if conflicts:
            raise RuntimeError("Preserving existing modifications: " + ", ".join(sorted(conflicts)))
        target_settings = game_options(stage)
        before = self.settings.read_bytes()
        after = patch(before, target_settings)
        files = {s: (digest(item) if isinstance(item, bytes) else sha(item)) for s, item in inputs.items()}
        if expected and fingerprint(files) != expected:
            raise RuntimeError("Combined file hashes differ from the tested profile")
        return roots, target_settings, before, after, files

    def install(self, stage, inputs, metadata=None, *, expected=None):
        roots, target_settings, before, after, files = self.plan(stage, inputs, expected)
        self.history.mkdir(mode=0o700, parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        work = self.history / stamp
        work.mkdir(mode=0o700)
        write(work / "original.ini", before)
        write(work / "installed.ini", after)
        doc = {
            "schema": 1,
            "id": stamp,
            "target": str(self.win),
            "settings": str(self.settings),
            "profile": stage,
            "before": digest(before),
            "after": digest(after),
            "mode": self.settings.stat().st_mode & 0o777,
            "keys": target_settings,
            "files": files,
            "phase": "staging",
            "published": [],
            "metadata": metadata or {},
        }
        self._save(work, doc)
        scratch = self.win.parent / (".tow2-stage-" + stamp)
        scratch.mkdir(mode=0o700)
        try:
            for name, source in inputs.items():
                target = scratch / name
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                if isinstance(source, bytes):
                    target.write_bytes(source)
                else:
                    shutil.copyfile(source, target)
                target.chmod(0o600)
                if sha(target) != files[name]:
                    raise RuntimeError(f"Staging verification failed: {name}")
            self.idle()
            if sha(self.settings) != doc["before"]:
                raise RuntimeError("Graphics settings changed during staging")
            doc["phase"] = "installing"
            self._save(work, doc)
            write(self.cursor, (stamp + "\n").encode())
            # Make the host visible last so no process can see a half-installed host.
            for name in sorted(roots, key=lambda n: (n == "dxgi.dll", n)):
                doc["pending"] = name
                self._save(work, doc)
                publish(scratch / name, self.win / name)
                doc["published"].append(name)
                doc.pop("pending")
                self._save(work, doc)
            if before != after:
                write(self.settings, after, doc["mode"], doc["before"])
            doc["phase"] = "active"
            self._save(work, doc)
            errors = self.verify()
            if errors:
                raise RuntimeError("Installation verification failed: " + ", ".join(errors[:5]))
        except BaseException:
            if self.cursor.is_file() and self.cursor.read_text().strip() == stamp:
                self.rollback()
            raise
        finally:
            if scratch.is_dir() and not scratch.is_symlink():
                shutil.rmtree(scratch)
        return work

    def verify(self):
        if not (active := self.active()):
            return ["No active deployment"]
        work, doc = active
        problems = []
        if doc["phase"] != "active":
            problems.append(f"Transaction in phase {doc['phase']}")
        for name, expected in doc["files"].items():
            dest = self.win / name
            if not dest.is_file() or dest.resolve() != dest or dest.stat().st_nlink != 1:
                problems.append(f"Missing or changed {name}")
                continue
            if name == "dlssnr-amd.ini":
                contents = dest.read_bytes()
                if saved_reno_layer(contents, expected):
                    continue
                for _, section, key, _ in parse(contents):
                    if key is None and re.fullmatch(r"Layer\s*\d+", section, re.IGNORECASE):
                        problems.append(f"Unexpected layer override [{section}]")
                actual = digest(contents)
            else:
                actual = sha(dest)
            if actual != expected:
                problems.append(f"Missing or changed {name}")
        for ini, key in (("original.ini", "before"), ("installed.ini", "after")):
            if sha(work / ini) != doc[key]:
                problems.append(f"Backup integrity error {ini}")
        problems.extend(validate_keys(self.settings.read_bytes(), doc["keys"]))
        for path in (self.win / "OptiScaler/plugins").glob("*"):
            if (
                path.suffix.lower() in (".asi", ".dll")
                and str(path.relative_to(self.win)) not in doc["files"]
            ):
                problems.append(f"Unmanaged plugin {path.name}")
        for path in self.win.iterdir():
            if path.name.casefold() in CONFLICTS and path.name not in doc["published"]:
                problems.append(f"Unexpected mod or proxy {path.name}")
        return problems

    def rollback(self):
        self.idle()
        if not (active := self.active()):
            return None
        work, doc = active
        published = set(doc["published"])
        # A power interruption can occur between the no-replace rename and journal update.
        scratch = self.win.parent / (".tow2-stage-" + doc["id"])
        pending = doc.get("pending")
        if pending and not (scratch / pending).exists() and (self.win / pending).exists():
            published.add(pending)
        before = (work / "original.ini").read_bytes()
        installed = (work / "installed.ini").read_bytes()
        if digest(before) != doc["before"] or digest(installed) != doc["after"]:
            raise RuntimeError("Damaged settings backup. No changes made.")
        current = self.settings.read_bytes()
        restore = merge_rollback(current, before, installed, doc["keys"])
        removals = []
        archive = work / "retired"
        # Only files recorded as ours, plus specific generated log/cache names that were
        # absent before a *completed* install. Leave all other files and directories.
        extra = RUNTIME if doc["phase"] in ("active", "retiring") else set()
        for name in set(doc["files"]) | extra:
            rel = Path(name)
            if name not in extra and rel.parts[0] not in published:
                continue
            dest = self.win / rel
            if dest.is_symlink() or dest.resolve() != dest:
                raise RuntimeError(f"Refusing linked file or directory: {name}")
            if not dest.exists():
                continue
            assert_plain(dest)
            expected = doc["files"].get(name)
            actual = sha(dest)
            if expected and actual != expected and name not in USER_INIS:
                raise RuntimeError(f"Changed file preserved: {dest}. Reconcile it before rollback.")
            if name in USER_INIS or name in extra:
                saved = archive / rel
                saved.parent.mkdir(parents=True, exist_ok=True)
                write(saved, dest.read_bytes())
                if sha(saved) != actual:
                    raise RuntimeError(f"Could not safely archive {name}")
            removals.append((dest, actual))
        self.idle()
        if current != restore:
            write(work / "before-rollback.ini", current)
        if doc["phase"] in ("active", "retiring"):
            doc["phase"] = "retiring"
        else:
            doc["phase"] = "reverting-partial"
        self._save(work, doc)
        # Deactivate the host before removing supporting files. The operation can
        # be rerun after an interruption. Never recursively delete anything here.
        parents = set()
        for dest, expected in sorted(removals, key=lambda pair: pair[0].name != "dxgi.dll"):
            if dest.resolve() != dest or sha(dest) != expected:
                raise RuntimeError(f"Concurrent change at {dest}. Restart rollback.")
            dest.unlink()
            parents.update(p for p in dest.parents if p != self.win and p.is_relative_to(self.win))
        for parent in sorted(parents, key=lambda p: len(p.parts), reverse=True):
            if parent.is_dir() and not any(parent.iterdir()):
                parent.rmdir()
        if current != restore:
            write(self.settings, restore, doc["mode"], digest(current))
        if self.settings.read_bytes() != restore:
            raise RuntimeError("Settings rollback verification failed")
        sync_dir(self.win)
        doc["phase"] = "reverted"
        doc["restored"] = digest(restore)
        self._save(work, doc)
        self.cursor.unlink()
        sync_dir(self.history)
        return work
