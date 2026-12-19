"""Only synthetic fixtures and temporary directories are used in these tests."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch as mock_patch

import transaction
from profiles import GE, changed_settings, game_options, patch
from transaction import Deployment


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.win = self.root / "Game" / "Win64"
        self.win.mkdir(parents=True)
        self.settings = self.root / "GameUserSettings.ini"
        self.original = (
            "[ScalabilityGroups]\r\n"
            + "".join(f"{k}=3\r\n" for k in game_options("full")["ScalabilityGroups"])
            + "["
            + GE
            + "]\r\n"
            + "\r\n".join(k + "=original" for k in game_options("full")[GE])
            + "\r\nPlayerVolume=42\r\n+CustomBinding=F6\r\n[Foreign]\r\nUpscalingMethod=Other\r\n"
        ).encode()
        self.settings.write_bytes(self.original)
        self.sentinel = self.win / "Game.exe"
        self.sentinel.write_bytes(b"untouched")
        self.managed = {
            "dxgi.dll": b"host",
            "OptiScaler/plugins/OptiPatcher.asi": b"patch",
            "OptiScaler.ini": b"config",
            "dlssnr-amd.ini": b"[RenoDX]\nEnabled=1\n",
            "dlssnr-amd/CC_SMALL_FP8_OPTIMIZED.bin": b"fixture",
        }
        self.deployment = Deployment(self.win, self.settings, self.root / "history", lambda: None)

    def test_install_and_rollback_preserve_exact_original_bytes(self):
        self.deployment.install("full", self.managed)
        self.assertEqual(self.deployment.verify(), [])
        self.assertIn(b"[Foreign]\r\nUpscalingMethod=Other", self.settings.read_bytes())
        self.assertIn(b"DLSSFrameGenerationMode=On3X\r\n", self.settings.read_bytes())
        self.deployment.rollback()
        self.assertEqual(self.original, self.settings.read_bytes())
        self.assertEqual([self.sentinel], list(self.win.iterdir()))
        self.assertEqual(self.sentinel.read_bytes(), b"untouched")
        self.assertIsNone(self.deployment.rollback())

    def test_rollback_preserves_new_mod_user_options_and_changed_keys(self):
        self.deployment.install("full", self.managed)
        other = self.win / "OptiScaler/plugins/new.asi"
        other.write_bytes(b"extra")
        self.settings.write_bytes(
            self.settings.read_bytes()
            .replace(b"Volume=42", b"Volume=99")
            .replace(b"MotionBlurScale=0.000000", b"MotionBlurScale=0.1")
        )
        self.assertTrue(self.deployment.verify())
        self.deployment.rollback()
        self.assertEqual(other.read_bytes(), b"extra")
        self.assertEqual(
            self.settings.read_bytes(),
            self.original.replace(b"Volume=42", b"Volume=99").replace(
                b"MotionBlurScale=original", b"MotionBlurScale=0.1"
            ),
        )

    def test_preview_skips_unmodified_repeated_benchmark_keys(self):
        before = f"[{GE}]\nLastGPUBenchmarkSteps=1\nLastGPUBenchmarkSteps=2\nMotionBlurScale=0.2\n".encode()
        after = before.replace(b"0.2", b"0.0")
        self.assertEqual(list(changed_settings(before, after)), [(GE, "MotionBlurScale", "0.0")])

    def test_wrong_payload_hash_rejected_before_install(self):
        with self.assertRaises(RuntimeError):
            self.deployment.install("full", self.managed, expected="0" * 64)
        self.assertIsNone(self.deployment.active())
        self.assertEqual(list(self.win.iterdir()), [self.sentinel])

    def test_collision_aborts_before_any_change(self):
        f = self.win / "DXGI.dll"
        f.write_bytes(b"prior mod")
        with self.assertRaises(RuntimeError):
            self.deployment.install("full", self.managed)
        self.assertIsNone(self.deployment.active())
        self.assertEqual(f.read_bytes(), b"prior mod")
        self.assertEqual(self.settings.read_bytes(), self.original)

    def test_modified_binary_blocks_rollback_before_deleting_other_files(self):
        self.deployment.install("full", self.managed)
        plugin = self.win / "OptiScaler/plugins/OptiPatcher.asi"
        plugin.write_bytes(b"something newer")
        with self.assertRaises(RuntimeError):
            self.deployment.rollback()
        self.assertEqual((self.win / "dxgi.dll").read_bytes(), b"host")
        self.assertEqual(plugin.read_bytes(), b"something newer")
        self.assertIsNotNone(self.deployment.active())

    def test_interrupted_install_reverts_only_published_files(self):
        publish = transaction.publish

        def fault(src, dst):
            if dst.name == "dxgi.dll":
                raise RuntimeError("test-only interrupted copy")
            publish(src, dst)

        with mock_patch.object(transaction, "publish", fault), self.assertRaises(RuntimeError):
            self.deployment.install("full", self.managed)
        self.assertIsNone(self.deployment.active())
        self.assertEqual(self.settings.read_bytes(), self.original)
        self.assertEqual(list(self.win.iterdir()), [self.sentinel])

    def test_modified_menu_ini_is_backed_up_before_removal(self):
        work = self.deployment.install("full", self.managed)
        file = self.win / "dlssnr-amd.ini"
        edited = b"[Layer1]\nPlace=after\n"
        file.write_bytes(edited)
        self.assertTrue(any("layer override" in s for s in self.deployment.verify()))
        self.deployment.rollback()
        self.assertEqual((work / "retired/dlssnr-amd.ini").read_bytes(), edited)

    def test_rollback_rejects_symlink_substitution(self):
        self.deployment.install("full", self.managed)
        host = self.win / "dxgi.dll"
        host.unlink()
        host.symlink_to(self.sentinel)
        with self.assertRaises(RuntimeError):
            self.deployment.rollback()
        self.assertEqual(self.sentinel.read_bytes(), b"untouched")

    def test_invalid_payload_paths_are_refused(self):
        with self.assertRaises(RuntimeError):
            self.deployment.install("full", dict(self.managed, **{"OptiScaler/../../outside.dll": b"test"}))
        self.assertFalse((self.root / "Game/outside.dll").exists())

    def test_concurrent_writer_cannot_be_overwritten(self):
        publish = transaction.publish

        def conflict(src, dst):
            if dst.name == "dxgi.dll":
                dst.write_bytes(b"concurrent mod")
            publish(src, dst)

        with mock_patch.object(transaction, "publish", conflict), self.assertRaises(OSError):
            self.deployment.install("full", self.managed)
        self.assertEqual((self.win / "dxgi.dll").read_bytes(), b"concurrent mod")
        self.assertEqual(self.settings.read_bytes(), self.original)

    def test_patch_rejects_duplicate_keys_and_layer_overrides(self):
        with self.assertRaises(ValueError):
            patch(b"[RenoDX]\nNRPasses=1\nNRPasses=2\n", {"RenoDX": {"NRPasses": 1}}, nr=True)
        with self.assertRaises(ValueError):
            patch(b"[RenoDX]\nNRPasses=1\n[layer12]\n", {"RenoDX": {"NRPasses": 1}}, nr=True)

    def test_frame_reuse_is_explicit_even_when_missing_from_template(self):
        raw = b"[RenoDX]\r\nNRPasses=3\r\n[Other]\r\nNote=x\r\n"
        result = patch(raw, {"RenoDX": {"NRPasses": 1, "NRFrameReuse": 0}}, nr=True)
        self.assertEqual(result, b"[RenoDX]\r\nNRPasses=1\r\nNRFrameReuse = 0\r\n[Other]\r\nNote=x\r\n")
