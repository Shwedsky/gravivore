"""Build the foundry plate union and its continuous outer guard in Unity metres."""

import itertools, json, yaml
from collections import defaultdict
from pathlib import Path

p = Path("Assets/_Game/Content/BlueprintWorldR1/Chapter01WorldLayout.asset")
raw = p.read_text()
old = yaml.safe_load(raw.split("MonoBehaviour:")[1])


def vec(x, y, z):
    return dict(x=x, y=y, z=z)


def volume(name, x, z, w, d, h, base=0):
    return dict(_id=name, _center=vec(x, round(base + h / 2, 4), z), _size=vec(w, h, d))


pads = [
    ("drydock", -10, -39, 10, -24),
    ("launch-neck", -5, -26, 5, -16),
    ("beacon-apron", -11, -18, 8, -5),
    ("east-berth", 4, -14, 12, -3),
    ("beacon-north", -7, -7, 7, -2),
    ("central-viaduct", -4, -5, 4, 46),
    ("west-turbines", -24, 1, -7, 19),
    ("west-jetty", -26, 5, -20, 13),
    ("kilns", 6, 2, 25, 19),
    ("kiln-intake", 11, -1, 21, 6),
    ("transfer", -13, 6, 14, 14),
    ("west-sluice", -16, 14, -11, 30),
    ("east-sluice", 13, 14, 18, 29),
    ("west-press", -25, 24, -5, 42),
    ("west-feeder", -20, 24, -10, 30),
    ("east-salvage", 6, 23, 25, 39),
    ("east-crane", 11, 34, 24, 42),
    ("north-catwalk", -12, 29, 14, 35),
    ("induction-yard", -21, 45, 21, 63),
    ("reactor-wharf", -25, 48, -18, 61),
    ("power-wharf", 19, 46, 25, 60),
    ("lock", -4, 61, 4, 69),
    ("citadel", -21, 66, 21, 87),
    ("core", -9, 82, 9, 89),
    ("port-towers", -25, 70, -17, 86),
    ("starboard-towers", 17, 70, 25, 86),
]
surfaces = []
cells = set()
for name, x, z, X, Z in pads:
    surfaces.append(volume(name, (x + X) / 2, (z + Z) / 2, X - x, Z - z, 0.4, -0.4))
    cells.update(itertools.product(range(x, X), range(z, Z)))
edges = defaultdict(list)
for x, z in sorted(cells):
    for n in [-1, 1]:
        if (x + n, z) not in cells:
            edges["x", x + (n == 1), n].append(z)
        if (x, z + n) not in cells:
            edges["z", z + (n == 1), n].append(x)
adjust = {
    "hub-west-maintenance-wall": (-7, -31, 4, 12, 3.8),
    "hub-east-maintenance-wall": (7.6, -29.5, 3.6, 10, 4.1),
    "relay-west-deployment-line": (-7.7, -12, 4, 9, 4.2),
    "relay-east-command-bay": (8, -9, 4.6, 7, 4.6),
    "capacitor-rear-distributor": (-19.6, 16.8, 7.2, 3.6, 5),
    "capacitor-west-banks": (-22, 7.5, 3.4, 10, 4.5),
    "cutting-rear-furnace-line": (9.3, 16.6, 6, 4, 5.4),
    "cutting-east-press-housing": (22, 9, 4.4, 12, 5.1),
    "shield-west-armor-cells": (-22, 32, 4, 12, 4),
    "shield-rear-shield-press": (-16, 39.5, 8.4, 4.4, 5.5),
    "hauler-west-ruptured-hull": (8.4, 36.8, 4, 4.4, 3.4),
    "hauler-east-loading-gantry": (22, 32, 4, 12, 5),
    "magnetar-west-outer-support": (-22.5, 54, 3.4, 10, 5),
    "magnetar-east-outer-support": (22.5, 53, 3.4, 11, 5),
    "magnetar-reactor-footprint": (-6.1, 59.5, 7.8, 6.8, 6),
    "custodian-reactor-footprint": (0, 85, 11, 7, 7.4),
    "shield-east-sorting-service": (-9, 41, 2.2, 1.6, 3.8),
    "custodian-wing-service/-1/84": (-22, 84, 3, 2, 5),
    "custodian-wing-service/1/84": (22, 84, 3, 2, 5),
}
block = []
for o in old["_blockers"]:
    k = o["_id"]
    if k.startswith("platform-edge"):
        continue
    block.append(volume(k, *adjust[k]) if k in adjust else o)
for (axis, k, n), values in sorted(edges.items()):
    for _, g in itertools.groupby(enumerate(sorted(values)), lambda v: v[1] - v[0]):
        seq = [x[1] for x in g]
        i, j = seq[0], seq[-1] + 1
        a = k - n * 0.12
        b = (i + j) / 2
        d = j - i + 0.04
        block.append(
            volume(
                f"platform-edge/{axis}/{k}/{i}/{j}",
                *((a, b, 0.24, d) if axis == "x" else (b, a, d, 0.24)),
                2.4,
            )
        )


def rows(data):
    return "".join(
        "  - _id: "
        + v["_id"]
        + "\n"
        + "".join(
            "    " + k + ": {" + ", ".join(f"{a}: {b}" for a, b in v[k].items()) + "}\n"
            for k in ["_center", "_size"]
        )
        for v in data
    )


route = [
    vec(x, 0, z)
    for x, z in [
        (0, -30),
        (0, -10),
        (0, 10),
        (-15, 10),
        (-13.5, 10),
        (-13.5, 32),
        (-15, 32),
        (0, 32),
        (0, 10),
        (15, 10),
        (15, 32),
        (0, 32),
    ]
]
route += old["_route"][old["_route"].index(vec(-7.5, 0, 32)) :]
route_text = "".join("  - {x: %s, y: 0, z: %s}\n" % (v["x"], v["z"]) for v in route)
p.write_text(
    raw.split("  _surfaces:")[0]
    + "  _surfaces:\n"
    + rows(surfaces)
    + "  _blockers:\n"
    + rows(block)
    + "  _route:\n"
    + route_text
    + "  _strongSpotPositions:"
    + raw.split("  _strongSpotPositions:")[1]
)
f = Path("Tools/blueprint-world-r1/layout.json")
d = json.loads(f.read_text())
d["route"] = route
for name, rows in [("surfaces", surfaces), ("blockers", block)]:
    d[name] = [{k[1:]: v for k, v in r.items()} for r in rows]
f.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
print(len(cells), "m2", len(block), "blockers")
