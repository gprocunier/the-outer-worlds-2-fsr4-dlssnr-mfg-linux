"""Synthetic RGB fixtures for the optional screenshot comparison command."""

import unittest

from compare_captures import difference


class PixelTests(unittest.TestCase):
    def test_only_selected_rgb_channels_contribute(self):
        first = bytes((40, 30, 20)) * 4
        second = bytes((100, 1, 0, 5, 6, 7, 100, 100, 100, 43, 26, 25))
        self.assertEqual(difference(first, second, (1, 1, 2, 2), (2, 2)), 4.0)
        self.assertEqual(difference(first, first, (0, 0, 2, 2), (2, 2)), 0)

    def test_invalid_sizes_and_empty_crops_are_rejected(self):
        for rect in [(1, 1, 1, 2), (-1, 0, 1, 1), (0, 0, 3, 2), (0, 1, 2, 3)]:
            with self.subTest(rect=rect), self.assertRaises(ValueError):
                difference(bytes(12), bytes(12), rect, (2, 2))
        with self.assertRaises(ValueError):
            difference(bytes(12), bytes(9), (0, 0, 1, 1), (2, 2))
