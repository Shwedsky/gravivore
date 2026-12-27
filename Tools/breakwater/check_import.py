"""Check actual Blender reimports against prefab bindings after a clean reset per model."""

import bpy, json, re
from pathlib import Path

root = Path("Assets/_Game/Content")
slots = json.loads(Path("Tools/breakwater/slots.json").read_text())
guid = lambda f: re.search("guid: (.+)", Path(str(f) + ".meta").read_text())[1]
mats = {guid(p.with_suffix("")): p.with_suffix("").stem for p in root.glob("*/Materials/*.mat.meta")}
for n, ids in slots.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    file = next(root.glob("*/Models/" + n + ".fbx"))
    prefab = (file.parent.parent / "Prefabs" / (n + ".prefab")).read_text()
    assert prefab.count("m_Mesh:") == prefab.count("guid: " + guid(file) + ", type: 3}")
    a = {
        doc.splitlines()[0]: re.search("  m_Name: (.*)", doc)[1]
        for doc in prefab.split("--- !u!1 &")[1:]
    }
    bind = {}
    for r in prefab.split("MeshRenderer:\n")[1:]:
        nm = a[re.search("m_GameObject: {fileID: (.+?)}", r)[1]]
        bind[nm] = [
            mats[g]
            for g in re.findall(
                "guid: (\\w+)", r.split("  m_Materials:")[1].split("  m_StaticBatchInfo:")[0]
            )
        ]
    assert len(bind) == len(ids)
    used = set().union(*bind.values())
    if n in ("CapacitorField", "CuttingFloor"):
        required = {"CF_Graphite", "CF_Steel", "CF_Hot", "CF_Cold"}
        required.update({"CF_Deck", "CF_Shell", "R1_Trim1"} if n == "CapacitorField"
                        else {"CS_HeatSteel", "CS_PressPaint", "CS_FabricationDeck"})
        assert required <= used, (n, required - used)
    bpy.ops.import_scene.fbx(filepath=str(file.resolve()), use_anim=False)
    for name, data in ids:
        o = bpy.data.objects[name]
        assert max(o.dimensions) <= 80 and max(map(abs, o.scale)) <= 10, (name, o.dimensions)
        if "_floor_" in name:
            assert o.dimensions.z < (1.5 if name.startswith(("CH_", "CS_")) else 1.1), name
        assert o.data.name == data, (name, data, o.data.name)
        assert len(o.data.uv_layers) > 0
        keys = [m.name.split(".")[0] for m in o.data.materials]
        assert keys == bind[name], (n, name, keys, bind[name])
        assert all(len(f.vertices) == 3 for f in o.data.polygons)
    print("verified", n, len(ids), flush=True)
