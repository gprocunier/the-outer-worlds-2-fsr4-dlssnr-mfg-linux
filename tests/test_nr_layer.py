"""NR Control can save the active RenoDX layer when the menu closes."""

import hashlib
import unittest

from profiles import saved_reno_layer

PRESET = (
    b"[RenoDX]\nEnabled = 1\nNeuralUplift = 1\nNRHookPoint = 1\n"
    b"NRPasses = 1\nNRFrameReuse = 0\nNRScreenshotKey = F7\n"
    b"[NRControl]\nLayers = 0\n"
)
RECORDED = (
    PRESET + b"\n[Layer1]\nEnabled = 1\nProcessing = RenoDX\nPlacement = before\n"
    b"NRPasses = 1\nNRFrameReuse = 0\n"
).replace(b"\n", b"\r\n")
FINGERPRINT = hashlib.sha256(PRESET).hexdigest()


class SavedLayerTests(unittest.TestCase):
    def test_hotfix_copy_preserves_placement_and_settings(self):
        self.assertTrue(saved_reno_layer(RECORDED, FINGERPRINT))
        self.assertFalse(saved_reno_layer(PRESET, FINGERPRINT))

    def test_reject_overrides_of_pinned_profile(self):
        for edited in [
            RECORDED.replace(b"before", b"after"),
            RECORDED.replace(b"Processing = RenoDX", b"Processing = wilsjo2"),
            RECORDED.replace(b"F7", b"F5"),
            RECORDED.replace(b"[Layer1]", b"[Layer2]"),
            RECORDED.replace(b"Layers = 0", b"Layers = 1"),
            RECORDED + b"[Layer2]\r\nEnabled = 1\r\n",
            RECORDED + b"NRPasses = 1\r\n",
            RECORDED + b"Model = UNKNOWN\r\n",
            RECORDED + b"NRPasses = 2\r\n",
            RECORDED.rsplit(b"NRFrameReuse", 1)[0] + b"NRFrameReuse = 1\r\n",
            RECORDED.rsplit(b"NRPasses", 1)[0],
        ]:
            with self.subTest(edited=edited):
                self.assertFalse(saved_reno_layer(edited, FINGERPRINT))
