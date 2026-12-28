"""Generate the enamel and bind the three unmodified Poly Haven CC0 maps."""

import re, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

root = Path("Assets/_Game/Content")
base = root / "CapacitorFieldProof"
out = root / "Chapter01CompleteConcept"


def meta(source, dest):
    g = hashlib.sha256(("GRAVIVORE/Breakwater/" + dest.name).encode()).hexdigest()[:32]
    text = Path(str(source) + ".meta").read_text()
    Path(str(dest) + ".meta").write_text(
        re.sub("guid: [0-9a-f]{32}", "guid: " + g, text, count=1).replace(" \n", "\n")
    )
    return g


def guid(f):
    return re.search(r"guid: (\w+)", Path(str(f) + ".meta").read_text())[1]


maps = {}
for suffix in ["BaseColor", "Normal", "Occlusion"]:
    dest = out / "Textures" / ("Rift_" + suffix + ".jpg")
    assert dest.is_file()
    stub = base / "Textures" / ("CF_Deck_" + suffix + ".png")
    maps[guid(stub)] = meta(stub, dest)
rng = np.random.default_rng(7301)


def noise(r):
    t = gaussian_filter(rng.normal(size=(512, 512)), r, mode="wrap")
    return t / t.std()


wash = noise(21) * 4 + noise(4) * 2.3 + noise((0.6, 9)) * 2 + noise(0.18) * 2.8
wear = np.minimum(noise((0.4, 14)) + 2.25, 0) * 19
substrate = out / "Textures" / "BreakwaterEnamel.png"
Image.fromarray(np.clip(169 + wash + wear, 90, 205).astype("uint8")).convert("RGB").save(substrate)
src = base / "Textures" / "CF_Ceramic_BaseColor.png"
enamel = meta(src, substrate)
for name, col, shine in [
    ("Basalt", (0.52, 0.68, 0.81), 0.06),
    ("Brine", (0.055, 0.38, 0.46), 0.88),
    ("Silver", (0.32, 0.45, 0.54), 0.41),
    ("Glacier", (0.14, 0.64, 0.7), 0.4),
    ("Saffron", (0.95, 0.39, 0.06), 0.35),
    ("Clay", (0.77, 0.26, 0.13), 0.34),
    ("Ink", (0.1, 0.16, 0.23), 0.26),
    ("Ivory", (0.98, 0.91, 0.72), 0.33),
]:
    terrain = name in ["Basalt", "Brine"]
    source = base / "Materials" / ("CF_Deck.mat" if terrain else "CF_Ceramic.mat")
    f = out / "Materials" / ("BW_" + name + ".mat")
    s = source.read_text().replace(source.stem, f.stem).replace("  - _METALLICSPECGLOSSMAP\n", "")
    if terrain:
        for a, b in maps.items():
            s = s.replace(a, b)
        s = s.replace("_BumpScale: 0.45", "_BumpScale: " + ("0.18" if name == "Brine" else "0.88"))
    else:
        s = s.replace(guid(src), enamel).replace("_Metallic: 0\n", "_Metallic: 0.26\n")
    s = re.sub("(_BaseColor|_Color): {.*}", lambda m: m[1] + ": {r: %s, g: %s, b: %s, a: 1}" % col, s)
    s = re.sub("_Smoothness: .*", "_Smoothness: " + str(shine), s)
    f.write_text(s.replace(" \n", "\n"))
    meta(source, f)
for kind in ["Hot", "Cold"]:
    f = base / "Materials" / ("CF_" + kind + ".mat")
    s = f.read_text()
    if "  - _EMISSION\n" not in s:
        f.write_text(
            s.replace("  m_ValidKeywords:\n", "  m_ValidKeywords:\n  - _EMISSION\n").replace(
                "m_LightmapFlags: 4", "m_LightmapFlags: 2"
            )
        )
