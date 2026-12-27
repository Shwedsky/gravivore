import re, yaml, numpy as np, scipy.ndimage as nd
from pathlib import Path

c = Path("Assets/_Game/Content")


def read(f):
    return yaml.safe_load(f.read_text().split("MonoBehaviour:")[1])


l = read(c / "BlueprintWorldR1/Chapter01WorldLayout.asset")
w = read(c / "Definitions/S08_Chapter01World.asset")


def point(a):
    return np.array([a["x"], a["z"]])


def rect(a):
    return point(a.get("_center", a.get("_position"))), point(a["_size"]) / 2


def distance(q, b):
    x, h = rect(b)
    return np.linalg.norm(np.maximum(abs(q - x) - h, 0), axis=-1)


x, z = np.ogrid[-26:26:0.1, -41:90:0.1]
grid = np.zeros((len(x), z.size), bool)
for s in l["_surfaces"]:
    (a, b), (i, j) = rect(s)
    grid |= (abs(x - a) <= i) & (abs(z - b) <= j)
pref = c / "Chapter01Architecture/EnergyChamber/Prefabs/EnergyChamber_Production.prefab"
scene = (c / "Scenes/Chapter01_ScrapExclusion.unity").read_text()
inst = next(e for e in scene.split("--- !u!") if "value: Energy Chamber / production" in e)
assert "m_TransformParent: {fileID: 0}" in inst and "m_LocalScale" not in inst
props = dict(re.findall(r"propertyPath: (.+)\n +value: (.+)", inst))
assert [float(props["m_LocalRotation." + k]) for k in "xyzw"] == [0, 0, 0, 1]
origin = np.array([float(props["m_LocalPosition." + k]) for k in "xz"])
docs = re.split(r"^--- !u!\d+ &(\d+).*$", pref.read_text(), flags=re.M)
objs = {int(k): yaml.safe_load(d) for k, d in zip(docs[1::2], docs[2::2])}
trans = {
    v["Transform"]["m_GameObject"]["fileID"]: v["Transform"]
    for v in objs.values()
    if "Transform" in v and "m_GameObject" in v["Transform"]
}
boxes = []
for v in objs.values():
    if "BoxCollider" not in v:
        continue
    b = v["BoxCollider"]
    oid = b["m_GameObject"]["fileID"]
    tr = trans[oid]
    o = objs[oid]["GameObject"]
    assert b["m_Enabled"] and not b["m_IsTrigger"] and o["m_IsActive"]
    assert tr["m_Father"]["fileID"] == 8341535747765967198 and set(tr["m_LocalScale"].values()) == {1}
    rot = tr["m_LocalRotation"]
    angle = 2 * np.arctan2(rot["y"], rot["w"])
    co, si = np.cos(angle), np.sin(angle)
    assert rot["x"] == rot["z"] == 0 and not any(b["m_Center"].values())
    boxes.append((o["m_Name"], origin + point(tr["m_LocalPosition"]), point(b["m_Size"]) / 2, co, si))
assert len(boxes) == 25


def boxdist(x, z, b):
    name, center, h, co, si = b
    dx = x - center[0]
    dz = z - center[1]
    return np.hypot(
        np.maximum(abs(dx * co - dz * si) - h[0], 0), np.maximum(abs(dx * si + dz * co) - h[1], 0)
    )


print("EC", origin, len(boxes))
ec = np.minimum.reduce([boxdist(x, z, b) for b in boxes])


def path(radius, gates):
    mask = grid & (ec > radius + 0.02)
    for g in [w["_eliteGate"], w["_bossGate"]]:
        mask &= ~((abs(z - g["_position"]["z"]) <= radius + 0.3) & (abs(x) >= 4 - radius))
    for ob in l["_blockers"] + gates:
        (a, b), (i, j) = rect(ob)
        mask &= (
            np.maximum(abs(x - a) - i, 0) ** 2 + np.maximum(abs(z - b) - j, 0) ** 2
            > (radius + 0.02) ** 2
        )
    labels, n = nd.label(mask)

    def key(p):
        return labels[tuple(np.rint((p + [26, 41]) * 10).astype(int))]

    start = key(point(w["_basinCenter"]))
    assert start
    return lambda q: key(q) == start


route = np.array(list(map(point, l["_route"])))
for gates in [[w["_eliteGate"], w["_bossGate"]], [w["_bossGate"]], []]:
    test = path(1.2, gates)
    assert sum(map(test, route)) == [36, 24, 16][len(gates)]
    assert test(np.array([0, 54])) == (len(gates) < 2) and test(np.array([0, 76])) == (not gates)
    print(
        len(gates),
        "locked, reachable route points",
        sum(map(test, route)),
        len(route),
        "elite",
        test(np.array([0, 54])),
        "boss",
        test(np.array([0, 76])),
    )
by_id = {s["_id"]: s for s in (read(f) for f in (c / "Definitions").glob("S04_SpawnSpot*.asset"))}
spots = [
    by_id[k]
    for k in ["relay-yard", "cutting-floor", "shield-dump", "capacitor-field", "hauler-graveyard"]
]
for i, r in enumerate([1.06, 1.46, 1.27, 0.85, 1.3, 0.85, 0.85, 1.3, 1.3]):
    s = spots[i if i < 5 else 3 if i < 7 else 4]
    q = point(s["_worldOrigin"] if i < 5 else l["_strongSpotPositions"][i - 5])
    mob = path(r, [])
    pts = [q + point(k) for k in s["_anchorOffsets"]]
    if i < 5:
        print(
            i,
            s["_id"],
            q,
            "clear",
            sum(map(mob, pts)),
            len(pts),
            "nearest",
            min((round(distance(p, o), 2), o["_id"]) for p in pts for o in l["_blockers"]),
        )
    if i >= 5:
        form = ["strong-elite-a", "strong-elite-b", "strong-boss-a", "strong-boss-b"][i - 5]
        import json

        assert (
            json.load(open("Tools/blueprint-world-r1/layout.json"))["strongFormations"]
            == l["_strongFormations"]
        )
        offsets = next(
            (v["offsets"] for v in l["_strongFormations"] if v["id"] == form), s["_anchorOffsets"]
        )
        pts = [q + point(k) for k in offsets]
        print(
            "resolved",
            form,
            "clear",
            sum(map(mob, pts)),
            len(pts),
            "min wall",
            min(round(float(distance(p, o)), 2) for p in pts for o in l["_blockers"]),
        )
        assert all(
            max(abs(p - rect(o)[0]) - rect(o)[1]) >= r + 0.02 for p in pts for o in l["_blockers"]
        )
        assert all(np.linalg.norm(p - v) > 2 * r for k, p in enumerate(pts) for v in pts[:k])
    assert len(pts) == 4 and all(map(mob, pts))
    for q in pts:
        if not mob(q):
            print("BLOCKED", q, min((round(float(boxdist(*q, b)), 3), b[0]) for b in boxes))
seg = np.concatenate(
    [np.linspace(a, b, int(np.linalg.norm(b - a) * 50) + 2) for a, b in zip(route, route[1:])]
)
print(
    "sample count",
    len(seg),
    "EC route minimum",
    min((round(float(boxdist(seg[:, 0], seg[:, 1], b).min()), 3), b[0]) for b in boxes),
    "layout minimum",
    min((round(float(distance(seg, b).min()), 3), b["_id"]) for b in l["_blockers"]),
)
print("east anchor clearance", min((round(float(boxdist(15.5, 53, b)), 3), b[0]) for b in boxes))
assert min(boxdist(seg[:, 0], seg[:, 1], b).min() for b in boxes) > 1.22
assert min(distance(seg, b).min() for b in l["_blockers"]) > 1.22
data = json.load(open("Tools/blueprint-world-r1/layout.json"))
assert data["route"] == l["_route"]
for k in ["surfaces", "blockers"]:
    assert data[k] == [{a[1:]: v for a, v in row.items()} for row in l["_" + k]]
for lane in [-13.5, 15]:
    sample = np.array([[lane, z] for z in np.arange(10, 32.01, 0.025)])
    assert min(distance(sample, b).min() for b in l["_blockers"]) > 1.22
print("Two tidal crossings and layout parity OK")
