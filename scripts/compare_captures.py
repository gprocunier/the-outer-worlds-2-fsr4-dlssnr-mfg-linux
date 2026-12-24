#!/usr/bin/env python3
"""Check lossless captures and reproduce fixed-region RGB differences using ImageMagick 7."""

import argparse
import csv
import hashlib
import re
import subprocess
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
SIZE = (2560, 1440)
REGIONS = {
    "Barrel bases": (302, 610, 1162, 835),
    "Tank": (1510, 446, 1772, 670),
    "Deck vents": (751, 1007, 1800, 1150),
}
SCENES = ("repeat", "shadows", "native", "after")


def decode(record):
    """Verify both the WebP file and RGB bytes before comparing them."""
    name = record["capture"]
    if not re.fullmatch("[a-z0-9-]+", name):
        raise ValueError("Invalid capture name")
    file = DOCS / "images" / (name + ".webp")
    if file.is_symlink() or hashlib.sha256(file.read_bytes()).hexdigest() != record["webp_sha256"]:
        raise ValueError(f"WebP mismatch for {name}")
    pixels = subprocess.check_output(["magick", file, "-alpha", "off", "-depth", "8", "rgb:-"])
    if len(pixels) != SIZE[0] * SIZE[1] * 3 or hashlib.sha256(pixels).hexdigest() != record["rgb8_sha256"]:
        raise ValueError(f"Decoded RGB mismatch for {name}")
    return pixels


def difference(a, b, rect, size=SIZE):
    """Mean absolute difference per channel, with right and bottom edges excluded."""
    x, y, right, bottom = rect
    width, height = size
    if not (0 <= x < right <= width and 0 <= y < bottom <= height):
        raise ValueError("Invalid comparison region")
    if len(a) != len(b) or len(a) != 3 * width * height:
        raise ValueError("Incorrect RGB byte count")
    n = 3 * (right - x)
    total = 0
    for line in range(y, bottom):
        offset = 3 * (line * width + x)
        total += sum(abs(i - j) for i, j in zip(a[offset : offset + n], b[offset : offset + n]))
    return total / (n * (bottom - y))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Also verify every archived capture")
    parser.add_argument("--build", choices=("26", "40"), default="40", help="TRUNK comparison to reproduce")
    args = parser.parse_args()
    with (DOCS / "data/captures.csv").open(newline="") as f:
        records = {row["capture"]: row for row in csv.DictReader(f)}
    seen = set()

    def load(tag):
        key = f"rev{args.build}-" + tag
        seen.add(key)
        return decode(records[key])

    a = load("before")
    print("Mean absolute RGB difference on a 0–255 scale")
    print(f"Against .{args.build} Quality   " + "".join(f"{name:>16}" for name in REGIONS))
    for tag in ("control", *SCENES) if args.build == "40" else SCENES:
        b = load(tag)
        print(f"{tag:22}" + "".join(f"{difference(a, b, box):16.3f}" for box in REGIONS.values()))
    print(f"F6 off vs restored, tank {difference(load('off'), load('on'), REGIONS['Tank']):.3f}")
    if args.build == "40":
        tank = REGIONS["Tank"]
        print(f"F6 initial vs off, tank {difference(load('initial'), load('off'), tank):.3f}")
        print(f"F6 initial vs restored, tank {difference(load('initial'), load('on'), tank):.3f}")
    if args.all:
        for name in sorted(records.keys() - seen):
            decode(records[name])
            seen.add(name)
    print(f"Verified WebP and RGB hashes for {len(seen)} captures")


if __name__ == "__main__":
    main()
