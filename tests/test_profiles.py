"""Verify version-dependent Enabler and NR options without any proprietary input."""

import unittest

from profiles import ENABLERS, ORIGINAL, PAYLOADS, opti_options, read_options


class ProfileTests(unittest.TestCase):
    def test_trunk_profiles_enable_ghostbuster(self):
        for version in ("4.11.0.25", "4.11.0.26", "4.11.0.40"):
            self.assertEqual(
                opti_options(version)["NvngxFG"], {"DispatchFlags": "0x10100000", "ShowDebug": "false"}
            )
        self.assertNotIn("NvngxFG", opti_options("4.9.0.15"))
        with self.assertRaises(ValueError):
            opti_options("unidentified")

    def test_all_providers_use_one_static_frame_generator(self):
        self.assertEqual(set(ENABLERS.values()), set(PAYLOADS))
        self.assertEqual(len({ORIGINAL, *PAYLOADS.values()}), 5)
        for version in PAYLOADS:
            config = opti_options(version)
            self.assertEqual(
                config["FrameGen"],
                {"Enabled": "true", "FGInput": "nvngxfg", "FGOutput": "auto", "FGNvngxReplacement": "Arturs"},
            )
            self.assertEqual(
                config["DLSSG"], {"OverrideInterpolationCount": "2", "OverrideForceDMFG": "false"}
            )
            self.assertEqual(config["Upscalers"]["Dx12Upscaler"], "ffx")

    def test_quicksave_is_free_and_ab_is_distinct_from_capture(self):
        config = read_options("dlssnr-amd")
        self.assertEqual(config["NRControl"]["MenuKey"], "End")
        self.assertEqual(config["RenoDX"]["NRToggleKey"], "F6")
        self.assertEqual(config["RenoDX"]["NRScreenshotKey"], "F7")
        self.assertNotIn("F5", config["RenoDX"].values())
