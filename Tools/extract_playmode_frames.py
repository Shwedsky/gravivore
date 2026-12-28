"""python Tools/extract_playmode_frames.py playmode.xml NEW_DIRECTORY
Only fresh Unity Editor PlayMode test output. Never label these as device captures.
"""

import base64
import hashlib
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

BUILD2 = {
    "01_repair-hub_entry",
    "Scout_near_wall",
    "06_hauler-graveyard_centre",
    "chamber-route",
    "strong-elite-east",
    "07_elite-arena_centre",
    "08_boss-arena_centre",
}


BREAKWATER = {
    "01_repair-hub_entry",
    "Scout_near_wall",
    "west-sluice",
    "kiln-approach",
    "07_elite-arena_entry",
    "chamber-route",
    "08_boss-arena_entry",
}


def extract(source, destination, expected):
    frames = {}
    for case in ElementTree.parse(source).iter("test-case"):
        output = case.findtext("output", "")
        for name, digest, data in re.findall(
            r"GRAVIVORE_PLAYMODE_PNG ([\w-]+) ([0-9a-f]{64}) ([A-Za-z0-9+/=]+)", output
        ):
            if name not in expected or name in frames or len(data) > 2133336:
                raise ValueError("Unexpected or duplicate frame " + name)
            png = base64.b64decode(data, validate=True)
            if (
                hashlib.sha256(png).hexdigest() != digest
                or not png.startswith(
                    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x02\x1c\x00\x00\x03\xc0"
                )
                or not png.endswith(b"IEND\xaeB`\x82")
            ):
                raise ValueError("Invalid frame " + name)
            frames[name] = png
            print(name, digest, case.get("name"), case.get("result"))
    if frames:
        destination.mkdir(exist_ok=False)
        for name, data in frames.items():
            (destination / (name + ".png")).write_bytes(data)
    if expected - frames.keys():
        raise SystemExit("Missing PlayMode frames " + ", ".join(sorted(expected - frames.keys())))


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]), BUILD2 if "--build2" in sys.argv else BREAKWATER)
