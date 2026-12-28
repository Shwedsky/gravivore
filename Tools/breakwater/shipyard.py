"""Static shipyard mesh authoring in metres using Blender 4.3. Run from repository root."""

import bpy, bmesh, math, random, json, re
from collections import defaultdict
from pathlib import Path
from math import sin, cos, pi, tau
from mathutils import Vector

tool = Path("Tools/breakwater")
root = Path("Assets/_Game/Content")
layout = json.loads((tool.parent / "blueprint-world-r1/layout.json").read_text())
slots = json.loads((tool / "slots.json").read_text())
centres = {s["model"]: (s["center"]["x"], s["center"]["z"]) for s in layout["sectors"]}
network = "ChapterServiceNetwork"
transfer = "IndustrialTransfer"
centres.update({network: (0, 0), transfer: (0, 0)})
rng = random.Random(143)
parts = defaultdict(list)
ink = "BW_Ink"
slate = "CF_Graphite"
steel = "CF_Steel"
ivory = "BW_Ivory"
brass = "BW_Saffron"
red = "BW_Clay"
aqua = "BW_Glacier"
ice = "CF_Cold"
fire = "CF_Hot"
rock = "BW_Basalt"
sea = "BW_Brine"
silver = "BW_Silver"


def mesh(mat, v, f):
    parts[sector].append((mat, v, f))


def loft(x, y, profiles, mat, angle=0):
    v = []
    f = []
    c = cos(angle)
    s = sin(angle)
    for z, ring in profiles:
        n = len(ring)
        v.extend((x + a * c - b * s, y + a * s + b * c, z) for a, b in ring)
        k = len(v) - n
        if k:
            for i in range(n):
                j = (i + 1) % n
                f.append((k - n + i, k - n + j, k + j, k + i))
    f.extend([tuple(reversed(range(n))), tuple(range(k, k + n))])
    mesh(mat, v, f)


def rect(w, d, c):
    a = w / 2
    b = d / 2
    c = min(a * 0.8, b * 0.8, c)
    return (
        [
            (-a + c, -b),
            (a - c, -b),
            (a, -b + c),
            (a, b - c),
            (a - c, b),
            (-a + c, b),
            (-a, b - c),
            (-a, -b + c),
        ]
        if c
        else [(-a, -b), (a, -b), (a, b), (-a, b)]
    )


def box(x, y, z, w, d, h, mat, c=0.09, rot=0):
    r = rect(w, d, c)
    lip = min(0.055, h * 0.22, w * 0.08, d * 0.08) if c and h > 0.2 else 0
    prof = [(z, r), (z + h - lip, r)]
    if lip:
        prof.append((z + h, rect(w - lip * 2, d - lip * 2, c)))
    loft(x, y, prof, mat, rot)


def disc(x, y, z, r, h, mat, n=16, ratio=1):
    def ring(a):
        return [(a * cos(i * tau / n), a * sin(i * tau / n)) for i in range(n)]

    loft(x, y, [(z, ring(r)), (z + h, ring(r * ratio))], mat)


def arc(x, y, z, r, w, h, a, length, mat, n=18):
    v = []
    f = []
    for i in range(n + 1):
        t = a + i * length / n
        k = len(v)
        for R, Z in ((r - w, z), (r, z), (r, z + h), (r - w, z + h)):
            v.append((x + R * cos(t), y + R * sin(t), Z))
        if k:
            for j in range(4):
                l = (j + 1) % 4
                f.append((k - 4 + j, k + j, k + l, k - 4 + l))
    f.extend([(0, 1, 2, 3), (k + 3, k + 2, k + 1, k)])
    mesh(mat, v, f)


def beam(a, b, r, mat, n=8):
    u = Vector(a)
    v = Vector(b)
    D = (v - u).normalized()
    A = D.orthogonal().normalized() * r
    B = D.cross(A)
    verts = [tuple(p + A * cos(t * tau / n) + B * sin(t * tau / n)) for p in [u, v] for t in range(n)]
    mesh(
        mat,
        verts,
        [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        + [tuple(reversed(range(n))), tuple(range(n, n * 2))],
    )


def region(x, y):
    if y < -20:
        return "RepairHub"
    if y < -2:
        return "RelayYard"
    if y < 44:
        if abs(x) < 5:
            return network
        if y < 21:
            return "CapacitorField" if x < 0 else "CuttingFloor"
        return "ShieldDump" if x < 0 else "HaulerGraveyard"
    return "MagnetarComplex" if y < 64 else "CustodianCore"


# The visible deck is the union of integer cells used by the walking surface.
cells = set()
for s in layout["surfaces"]:
    x, y = [int(s["center"][k] - s["size"][k] / 2) for k in "xz"]
    cells.update((i, j) for i in range(x, x + s["size"]["x"]) for j in range(y, y + s["size"]["z"]))
todo = set(cells)
for j in range(-39, 90):
    for i in range(-26, 26):
        if (i, j) not in todo:
            continue
        w = 1
        d = 1
        while w < 4 and (i + w, j) in todo:
            w += 1
        while d < 3 and all((i + k, j + d) in todo for k in range(w)):
            d += 1
        for k in range(w):
            for l in range(d):
                todo.remove((i + k, j + l))
        x = i + w / 2
        y = j + d / 2
        sector = region(x, y)
        bridge = (14 < y < 27 and abs(x) > 6 and abs(x) < 20) or sector == network or -24 < y < -18
        mat = steel if bridge else silver
        if abs(x) > 19 or y > 82:
            mat = ink
        if sector == "CuttingFloor" and (x > 18 or y > 13):
            mat = red
        if sector == "CapacitorField" and (x < -18 or y > 13):
            mat = aqua
        if sector == "CapacitorField" and x < -10 and y < 7:
            mat = "CF_Deck"
        if sector == "ShieldDump" and y > 35:
            mat = slate
        if sector == "RelayYard" and abs(x) > 4:
            mat = ink
        if sector == "CuttingFloor" and x > 18:
            mat = "CS_FabricationDeck"
        if sector == "CustodianCore" and abs(x) > 10:
            mat = steel
        box(x, y, -0.58, w, d, 0.51, ink, 0)
        box(x, y, -0.079, w - 0.042, d - 0.042, 0.079, mat, 0.16)
        if bridge:
            for a in [-0.3, 0, 0.3]:
                box(x, y + d * a, 0.002, w * 0.91, 0.082, 0.012, slate, 0)
        elif w > 2 and d > 1:
            for a in [-1, 1]:
                box(x + a * (w / 2 - 0.24), y - d / 2 + 0.22, 0.001, 0.19, 0.07, 0.012, ink, 0)
assert not todo
deck_count = {k: len(v) for k, v in parts.items()}
# Sector-specific service markings and inlaid rail tracks.
for sector, (x, y) in centres.items():
    if sector in [network, transfer]:
        continue
    if sector == "RepairHub":
        for j in range(8):
            a = tau * j / 8
            arc(x, y, 0.017, 3.54, 0.28, 0.022, a + 0.03, pi / 4 - 0.06, steel, 6)
            arc(x, y, 0.021, 3.23, 0.075, 0.025, a + 0.1, 0.49, ice, 6)
            for i in range(3):
                t = a + 0.1 + i * 0.07
                box(x + 3.75 * cos(t), y + 3.75 * sin(t), 0.017, 0.32, 0.053, 0.024, ivory, 0, t)
        for side in [-1, 1]:
            for j in range(12):
                box(
                    side * 4.28,
                    y - 4.5 + j * 0.75,
                    0.018,
                    1.11,
                    0.33,
                    0.026,
                    brass if j % 2 == 0 else ink,
                    0,
                    side * 0.28,
                )
            for j in range(3):
                u = side * (4.9 + j * 0.21)
                beam((u, y - 5, 0.03), (u, y + 4, 0.03), 0.079, steel, 6)
    elif sector == "RelayYard":
        for side in [-1, 1]:
            for j in range(9):
                box(side * 3.39, y - 4 + j * 1.14, 0.021, 0.31, 0.85, 0.018, ivory, 0)
                box(side * 3.75, y - 4 + j * 1.14, 0.024, 0.27, 0.85, 0.021, brass, 0)
            for j in [-1, 1]:
                box(side * 2.5, y + j * 3, 0.023, 1.28, 0.16, 0.016, brass, 0)
                box(side * 3.07, y + j * 2.54, 0.023, 0.16, 1, 0.016, brass, 0)
    elif sector == "CapacitorField":
        for side in [-1, 1]:
            for j in range(3):
                arc(
                    x,
                    y,
                    0.018,
                    3.52 + j * 0.22,
                    0.09,
                    0.018,
                    0.22 + (side + 1) * pi / 2,
                    2.64,
                    ice if j == 1 else ink,
                    18,
                )
                box(x + side * (3.42 + j * 0.22), y, 0.019, 0.09, 1.68, 0.021, ice if j == 1 else ink, 0)
        for i in range(7):
            box(x - 3 + i, y - 4.6, 0.018, 0.86, 0.21, 0.024, aqua, 0)
    elif sector == "CuttingFloor":
        for side in [-1, 1]:
            u = x + side * 3.84
            box(u, y, 0.014, 0.98, 9, 0.021, ink, 0)
            for j in range(3):
                box(u + 0.25 * (j - 1), y, 0.038, 0.114, 8.88, 0.01, fire, 0)
            for j in range(24):
                box(u, y - 4.32 + j * 0.375, 0.051, 0.93, 0.205, 0.024, steel, 0)
            for j in range(12):
                box(u + side * 0.72, y - 4.19 + j * 0.75, 0.02, 0.39, 0.33, 0.023, brass, 0, 0.57)
    elif sector == "ShieldDump":
        for j in [-1, 1]:
            box(x, y + j * 3.18, 0.016, 9, 0.85, 0.018, ink, 0)
            for i in range(18):
                box(x - 4.26 + i * 0.5, y + j * 3.18, 0.037, 0.39, 0.61, 0.02, steel, 0)
            box(x, y + j * 3.74, 0.02, 9, 0.14, 0.017, aqua, 0)
    elif sector == "HaulerGraveyard":
        for side in [-1, 1]:
            for j in range(2):
                u = x + side * (3.09 + j * 0.53)
                box(u, y - 0.6, 0.016, 0.35, 10, 0.021, ink, 0)
                box(u, y - 0.6, 0.038, 0.12, 10, 0.019, steel, 0)
            for j in range(8):
                box(x + side * 2.56, y - 4.7 + j * 1.08, 0.018, 0.55, 0.23, 0.02, brass, 0, 0.56 * side)
    elif sector == "MagnetarComplex":
        for side in [-1, 1]:
            for j in range(5):
                arc(
                    x,
                    y,
                    0.014,
                    3.6 + j * 0.25,
                    0.13,
                    0.018,
                    side * pi / 2 - 0.83,
                    1.66,
                    fire if j == 2 else ink,
                    15,
                )
    else:
        for i in range(12):
            t = tau * i / 12
            arc(x, y, 0.014, 6.11, 2.2, 0.015, t + 0.012, 0.501, slate, 8)
            arc(x, y, 0.03, 5.86, 1.7, 0.014, t + 0.033, 0.455, red if i % 3 == 0 else steel, 8)
            arc(x, y, 0.049, 5.71, 0.09, 0.013, t + 0.066, 0.39, fire, 8)
            arc(x, y, 0.052, 3.75, 0.12, 0.012, t, 0.5, ink, 8)
            for j in range(3):
                a = t + 0.13 + j * 0.07
                box(x + 4.46 * cos(a), y + 4.46 * sin(a), 0.049, 0.38, 0.098, 0.017, brass, 0, a)
for x, y in [(0, -20), (0, 1), (0, 21), (0, 41), (0, 62), (-12, 21), (15, 21)]:
    sector = region(x, y)
    for sign in [-1, 1]:
        box(x + sign * 2.3, y, 0.024, 0.25, 5, 0.025, brass, 0)
        for n in range(3):
            box(x + sign * 0.51, y + n * 0.7, 0.024, 1.13, 0.15, 0.03, ivory, 0, -sign * 0.48)
# The sea and basalt stacks sit below the walkable deck.
sector = network
for j in range(-66, 115, 15):
    for i in range(-54, 54, 18):
        box(i + 9, j + 7.5, -5.4, 18, 15, 0.24, sea, 0)
        for k in range(8):
            box(
                i + rng.random() * 18,
                j + rng.random() * 15,
                -5.15,
                rng.uniform(0.4, 2.6),
                0.055,
                0.015,
                aqua,
                0,
                0.18,
            )
for j in range(-50, 100, 3):
    for i in range(-36, 37, 3):
        if (i, j) in cells or rng.random() < 0.21:
            continue
        sector = region(i, j)
        near = any((i + a, j + b) in cells for a in range(-3, 4) for b in range(-3, 4))
        r = rng.uniform(0.9, 2.6)
        z = rng.uniform(-3.2, -0.5) if near else rng.uniform(-2, 4.3)
        skew = rng.uniform(-0.55, 0.55)
        poly = [
            (
                cos(t * tau / 7) * r * rng.uniform(0.78, 1.2),
                sin(t * tau / 7) * r * rng.uniform(0.72, 1.05),
            )
            for t in range(7)
        ]
        loft(
            i,
            j,
            [
                (-5.8, poly),
                (z - 0.44, [(a * 0.77 + skew, b * 0.73) for a, b in poly]),
                (z, [(a * 0.52 + skew, b * 0.57) for a, b in poly]),
            ],
            rock,
        )
        if not near and rng.random() < 0.35:
            for k in range(3):
                disc(i + k * 0.52, j - 0.5, -3, 0.36, z + 4 + rng.random(), steel, 6, 0.13)
for b in layout["blockers"]:
    name = b["id"]
    x, y = [b["center"][k] for k in "xz"]
    w, d, h = [b["size"][k] for k in "xzy"]
    sector = region(x, y)
    if not name.startswith("platform-edge"):
        continue
    box(x, y, -0.94, w, d, 1.14, slate, 0)
    if max(w, d) >= 4:
        for k in [-1.27, -1.74]:
            beam(
                (x - w * 0.47, y - d * 0.47, k),
                (x + w * 0.47, y + d * 0.47, k),
                0.19,
                red if k < -1.5 else steel,
            )
    box(x, y, 0.2, w, d, 0.05, brass, 0)
    n = max(1, math.ceil(max(w, d) / 3.8))
    for j in range(n):
        t = (j + 0.5) / n - 0.5
        u = x + (w * t if w > d else 0)
        v = y + (d * t if d > w else 0)
        box(u, v, -4.9, 0.55, 0.55, 5.55, ink)
        box(u, v, 0.54, 0.57, 0.57, 0.16, ice if y < 45 else fire)
        box(u, v, 0.7, 0.59, 0.59, 0.1, steel)


def stack(x, y, r, h, paint, light):
    for z, R, H, M, taper in [
        (0, 1, 0.14, ink, 0.92),
        (0.14, 0.92, 0.12, steel, 1),
        (0.26, 0.86, 0.5, paint, 0.73),
        (0.76, 0.67, 0.09, ink, 1),
        (0.85, 0.7, 0.065, light, 1),
        (0.915, 0.8, 0.08, steel, 0.86),
        (0.995, 0.6, 0.015, slate, 1),
    ]:
        disc(x, y, z * h, r * R, h * H, M, 12, taper)
    for j in range(6):
        a = tau * j / 6
        beam(
            (x + 0.91 * r * cos(a), y + 0.91 * r * sin(a), 0.24 * h),
            (x + 0.68 * r * cos(a), y + 0.68 * r * sin(a), 0.81 * h),
            r * 0.072,
            steel,
            6,
        )
    disc(x, y, 1.01 * h, r * 0.35, 0.025, light)


def generator(x, y, r, h, paint, light):
    disc(x, y, 0.02, r, 0.3, ink, 24, 0.94)
    disc(x, y, 0.28, r * 0.88, h * 0.67, paint, 24, 0.76)
    for j in range(12):
        a = tau * j / 12
        arc(x, y, 0.38, r * 0.94, 0.16 * r, 0.47 * h, a, 0.41, paint if j % 3 else steel, 3)
        arc(x, y, 0.32, r * 0.73, 0.14 * r, 0.43 * h, a + 0.41, 0.114, light, 2)
    for z, R, H, M in [
        (0.56, 0.84, 0.07, ink),
        (0.63, 0.75, 0.035, light),
        (0.665, 0.78, 0.085, steel),
        (0.75, 0.61, 0.04, slate),
        (0.79, 0.45, 0.15, light),
        (0.94, 0.51, 0.06, ink),
    ]:
        disc(x, y, z * h, r * R, H * h, M, 24)
    for k in range(3):
        arc(x, y, h, r * (0.42 - 0.1 * k), r * 0.045, 0.06, k, 0.9 * tau, light, 24)
    for j in range(4):
        a = j * pi / 2
        u = x + 0.69 * r * cos(a)
        v = y + 0.69 * r * sin(a)
        box(u, v, h * 0.59, r * 0.24, r * 0.33, h * 0.35, paint, 0.14, a)
        box(u, v, h * 0.94, r * 0.19, r * 0.24, 0.06, brass, 0.03, a)


def gantry(x, y, w, d, h, color):
    for s in [-1, 1]:
        v = y + s * d * 0.32
        for q in [-1, 1]:
            beam((x + q * w * 0.39, v, 0.28), (x + q * 0.23, v, h * 0.8), 0.24, color)
        box(x, v, 0.15, w * 0.92, 1, 0.45, slate)
        box(x, v, h * 0.72, 1.2, 1.28, 0.72, steel)
    box(x, y, h * 0.83, 0.9, d, 0.33, color)
    for q in [-1, 1]:
        box(x + q * 0.33, y, h * 0.83, 0.076, d, 0.39, ivory)
    for i in range(10):
        u = y + d * (-0.45 + i * 0.1)
        beam((x, u - d * 0.05, h * 0.85), (x, u + d * 0.05, h * 0.85 + 0.7), 0.09, color, 5)
    box(x, y, h * 0.85 + 0.66, 0.32, d, 0.22, color)
    box(x, y - 1, h * 0.64, 1.42, 1.6, h * 0.21, color)
    box(x, y - 1.82, h * 0.71, 1.12, 0.074, 0.27, ice, 0)
    for q in [-1, 1]:
        beam((x + q * 0.42, y - 1, 1.51), (x + q * 0.42, y - 1, h * 0.65), 0.043, steel)
    box(x, y - 1, 0.61, 1.63, 2, 0.95, red)


def vane(x, y, z, r, light):
    beam((x, y + 0.5, z), (x, y, z), r, ink, 24)
    beam((x, y, z), (x, y - 0.1, z), r * 0.88, light, 24)
    for k in range(12):
        t = tau * k / 12
        beam(
            (x + 0.25 * r * cos(t), y - 0.2, z + 0.25 * r * sin(t)),
            (x + 0.82 * r * cos(t + 0.41), y - 0.21, z + 0.82 * r * sin(t + 0.41)),
            0.127 * r,
            steel,
            6,
        )
    beam((x, y, z), (x, y - 0.35, z), 0.27 * r, brass, 12)


for b in layout["blockers"]:
    name = b["id"]
    if name.startswith("platform-edge"):
        continue
    x, y = [b["center"][k] for k in "xz"]
    w, d, h = [b["size"][k] for k in "xzy"]
    sector = region(x, y)
    if name.startswith("transfer"):
        sector = transfer
    if name.startswith("gate") or name.startswith("spine"):
        sector = network
    light = (
        ice
        if sector in ["RepairHub", "CapacitorField", "ShieldDump", transfer] or name.startswith("spine")
        else fire
    )
    paint = {
        "RepairHub": aqua,
        "RelayYard": brass,
        "CapacitorField": aqua,
        "ShieldDump": ivory,
        "CuttingFloor": "CS_PressPaint",
        "HaulerGraveyard": red,
        "CustodianCore": slate,
    }.get(sector, red)
    box(x, y, 0.01, w, d, 0.34, ink, 0.24)
    box(x, y, 0.35, w * 0.97, d * 0.97, 0.12, steel, 0.16)
    if "reactor-footprint" in name:
        generator(x, y, min(w, d) * 0.49, h, paint, light)
        if "custodian" in name:
            for i in range(9):
                t = pi * i / 8
                u = x + 4.7 * cos(t)
                v = y + 2.9 * sin(t)
                beam((u, v, 0.2), (u + cos(t) * 0.8, v + sin(t) * 0.42, 5 + 3 * sin(t)), 0.39, ink)
                disc(u + cos(t) * 0.8, v + sin(t) * 0.42, 5 + 3 * sin(t), 0.32, 0.51, fire, 8)
    elif name.startswith("hub"):
        for sign in [-1, 1]:
            v = y + sign * d * 0.31
            stack(x, v, 1.47, h * 0.78, ivory, light)
            side = 1 if x < 0 else -1
            a = (x, v, h * 0.7)
            b1 = (x - side * 0.67, v, h + 0.6)
            e = (x + side * 1.53, v, h + 0.2)
            beam(a, b1, 0.42, aqua)
            beam(b1, e, 0.3, ivory)
            for q in [b1, e]:
                beam((q[0], q[1] - 0.44, q[2]), (q[0], q[1] + 0.44, q[2]), 0.38, ink, 12)
            disc(e[0], e[1], h - 0.88, 0.23, 0.94, steel)
            disc(e[0], e[1], h - 1.02, 0.24, 0.16, ice)
        box(x, y, 0.44, 2.8, 3.2, 1.3, aqua, 0.22)
        for k in range(5):
            box(x, y - 1.16 + k * 0.58, 1.74, 2, 0.18, 0.12, ivory)
    elif name.startswith("relay-") and d > 5:
        generator(x, y - 1.1, w * 0.42, 2, brass, fire)
        stack(x, y + 1.9, 1.26, h, red, fire)
        for s in [-1, 1]:
            beam((x + 0.55 * s, y + 1.9, h), (x + 0.55 * s, y + 1.9, h + 1.4), 0.064, steel)
        vane(x, y + 1.27, h + 0.83, 1.21, fire)
    elif "shield-rear" in name:
        for q in [-1, 1]:
            box(x + q * 3, y, 0.4, 1.8, 3.8, h - 0.4, ink, 0.35)
            disc(x + q * 3, y, h, 0.67, 0.5, aqua)
            for i in range(4):
                box(x + q * 3, y - 1.9, 1 + i * 0.86, 1.45, 0.29, 0.32, brass, 0.05)
        box(x, y, h - 0.76, 8, 3, 0.83, ivory, 0.2)
        for q in [-1, 1]:
            disc(x + q, y, 2, 0.62, 3, steel)
            disc(x + q, y, 2, 0.76, 0.55, ice)
        box(x, y, 1.48, 4.25, 3, 0.6, red)
        box(x, y, 0.4, 4.25, 3, 0.35, steel)
    elif "rear-distributor" in name:
        box(x, y, 0.41, w * 0.93, d * 0.93, h * 0.81, "CF_Shell", 0.4)
        for q in [-1, 1]:
            vane(x + q * w * 0.23, y - d * 0.47, h * 0.48, w * 0.204, light)
        for i in range(6):
            box(x - w * 0.36 + i * w * 0.144, y, h * 0.81 + 0.43, 0.34, d * 0.78, 0.31, fire if i in (0, 5) else steel)
    elif "loading-gantry" in name:
        gantry(x, y, w, d, h, brass)
    elif "ruptured-hull" in name or "cargo" in name or "reject-bin" in name:
        for k in range(2):
            box(
                x,
                y,
                0.43 + k * h * 0.35,
                w * 0.88,
                d * 0.8,
                h * 0.34,
                red if k else brass,
                0.16,
                0.08 * (-1) ** k,
            )
            for q in [-1, 1]:
                box(x + q * w * 0.27, y, 0.43 + k * h * 0.35, w * 0.08, d * 0.91, h * 0.35, ink)
    elif name.startswith("shield-west"):
        for k in range(5):
            v = y - 4.5 + k * 2.24
            box(x, v, 0.46, 3.6, 1.64, 1.5, ink)
            for a in [-0.41, 0, 0.41]:
                box(x, v + a, 1.9, 3.15, 0.29, h * 0.52, ivory, 0.08)
            box(x, v, 2, 1, 1.4, 2.18, aqua)
    elif max(w, d) > 5 and min(w, d) > 2:
        N = max(2, int(max(w, d) / 3.3))
        gap = max(w, d) / N
        for k in range(N):
            a = (k - (N - 1) / 2) * gap
            u = x + (a if w > d else 0)
            v = y + (a if w < d else 0)
            stack(u, v, min(w, d, gap) * 0.45, h * (1 - 0.28 * (k % 2)), paint, light)
            if sector == "CuttingFloor":
                disc(u, v, h * (1 - 0.28 * (k % 2)), 0.54, 0.41, "CS_HeatSteel")
                disc(u, v, h * (1 - 0.28 * (k % 2)) + 0.39, 0.45, 0.08, fire)
        for q in [-1, 1]:
            a = min(w, d) * 0.39 * q
            beam(
                (x + (-w * 0.46 if w > d else a), y + (-d * 0.46 if d > w else a), 0.72),
                (x + (w * 0.46 if w > d else a), y + (d * 0.46 if d > w else a), 0.72),
                0.18,
                steel,
            )
    else:
        radius = min(w, d)
        box(x, y, 0.42, w * 0.8, d * 0.86, h * 0.55, paint, radius * 0.18)
        box(x, y, h * 0.53, w * 0.85, d * 0.87, h * 0.22, ink, radius * 0.18)
        box(x, y, h * 0.75, w * 0.81, d * 0.81, 0.14, light, 0.14)
        box(x, y, h * 0.75 + 0.14, w * 0.86, d * 0.85, h * 0.14, steel, 0.14)
        for q in [-1, 1]:
            box(x + q * w * 0.33, y, 0.46, w * 0.14, d * 0.93, h * 0.65, slate)
        if h > 3:
            disc(x, y, h * 0.86, radius * 0.32, 0.53, brass, 8)
            disc(x, y, h * 0.86 + 0.5, radius * 0.24, 0.18, light, 8)
sector = transfer
for sign in [-1, 1]:
    for k in range(19):
        box(-9 + k, 10 + sign * 1.64, 0.028, 0.65, 0.14, 0.014, brass, 0, sign * 0.5)
sector = "CapacitorField"
for i in range(6):
    box(-19 + i * 1.33, 12.93, 0.032, 1.14, 0.37, 0.014, "R1_Trim1", 0)


def guid(f):
    return re.search(r"^guid: (\w+)", Path(str(f) + ".meta").read_text(), re.M)[1]


mats = {
    p.stem: guid(p)
    for meta in root.glob("*/Materials/*.mat.meta")
    for p in [meta.with_suffix("")]
    if p.name.startswith(("BW_", "CF_", "CS_", "R1_"))
}


def bounded(items):
    # Split only oversized material batches, preserving each part and all UVs.
    for axis in (1, 0):
        limits = [(min(p[axis] for p in v), max(p[axis] for p in v)) for _, v, _ in items]
        lo, hi = min(a for a, b in limits), max(b for a, b in limits)
        if hi - lo > 78:
            left, right = [], []
            for part, (a, b) in zip(items, limits):
                (left if a + b < lo + hi else right).append(part)
            assert left and right, (name, lo, hi)
            return bounded(left) + bounded(right)
    return [items]


def batches(items, count):
    assert 0 < count <= len(items), (name, count, len(items))
    groups = defaultdict(list)
    for item in items:
        groups[item[0]].append(item)
    work = [batch for group in groups.values() for batch in bounded(group)]
    while len(work) > count:
        work.sort(key=len)
        for i, small in enumerate(work):
            match = next((other for other in work[i+1:] if len(bounded(small + other)) == 1), None)
            if match:
                match.extend(work.pop(i))
                break
        else:
            raise ValueError((name, len(work), count))
    while len(work) < count:
        items = max(work, key=lambda g: sum(len(v) for m, v, f in g) if len(g) > 1 else 0)
        work.remove(items)
        axis = max(
            range(2), key=lambda i: max(v[0][i] for m, v, f in items) - min(v[0][i] for m, v, f in items)
        )
        items.sort(key=lambda item: item[1][0][axis])
        half = len(items) // 2
        work.extend([items[:half], items[half:]])
    return work


stats = {}
for name, ids in slots.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dest = next(root.glob("*/Models/" + name + ".fbx"))
    prefab = dest.parent.parent / "Prefabs" / (name + ".prefab")
    s = prefab.read_text()
    bind = {}
    ox, oy = centres[name]
    # Only load-bearing slabs and flush deck details may use floor renderer IDs.
    floors = sum("_floor_" in obj for obj, _ in ids)
    cut = deck_count[name] if floors else 0
    decks = iter(batches(parts[name][:cut], floors)) if floors else iter(())
    plant = iter(batches(parts[name][cut:], len(ids) - floors))
    bins = [next(decks if "_floor_" in obj else plant) for obj, _ in ids]
    totals = [0, 0, 0]
    order = {}
    for i, (objname, meshname) in enumerate(ids):
        values = []
        faces = []
        index = []
        materials = []
        for mat, _, _ in bins[i]:
            order.setdefault(mat, len(order))
        for mat, v, f in sorted(bins[i], key=lambda part: order[part[0]]):
            if mat not in materials:
                materials.append(mat)
            base = len(values)
            values.extend([(x - ox, y - oy, z) for x, y, z in v])
            faces.extend([tuple(base + j for j in face) for face in f])
            index.extend([materials.index(mat)] * len(f))
        assert len(values) > 0
        me = bpy.data.meshes.new(meshname)
        me.from_pydata(values, [], faces)
        me.update()
        ob = bpy.data.objects.new(objname, me)
        bpy.context.scene.collection.objects.link(ob)
        assert ob.name == objname and me.name == meshname
        for mat in materials:
            me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
        uv = me.uv_layers.new(name="UVMap")
        for poly, mi in zip(me.polygons, index):
            poly.material_index = mi
            a, b = sorted(range(3), key=lambda k: abs(poly.normal[k]))[:2]
            scale = 0.15 if materials[mi] in [sea, rock] else 0.28
            for k in poly.loop_indices:
                co = me.vertices[me.loops[k].vertex_index].co
                uv.data[k].uv = (co[a] * scale, co[b] * scale)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.update()
        bind[objname] = materials
        totals[0] += len(values)
        totals[1] += sum(len(f) - 2 for f in faces)
        totals[2] += len(materials)
    assert len(bind) == s.count("m_Mesh:")
    objects = {}
    for doc in s.split("--- !u!1 &")[1:]:
        objects[doc.splitlines()[0]] = re.search("  m_Name: (.+)", doc)[1]

    def assign(m):
        keys = bind[objects[m[2]]]
        return m[1] + "".join("  - {fileID: 2100000, guid: " + mats[k] + ", type: 2}\n" for k in keys)

    s, n = re.subn(
        r"(MeshRenderer:\n(?:(?!\n---)[\s\S])*?m_GameObject: \{fileID: (\d+)\}[\s\S]*?  m_Materials:\n)(?:  - \{fileID: [^\n]+\n)+",
        assign,
        s,
    )
    assert n == len(ids), (name, n, len(ids))
    prefab.write_text(s)
    bpy.ops.export_scene.fbx(
        filepath=str(dest.resolve()),
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Z",
        axis_up="Y",
        bake_anim=False,
        add_leaf_bones=False,
        path_mode="STRIP",
        mesh_smooth_type="FACE",
        use_tspace=True,
    )
    stats[name] = totals
    print("BUILT", name, totals, flush=True)
print("TOTAL vertices triangles material slots", list(map(sum, zip(*stats.values()))))
