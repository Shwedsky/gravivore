# Chapter 01 · Breakwater

Tidal foundry on basalt wharves. Enter via Bootstrap, leave the service cradle and choose the turbine or kiln crossing to reach the press and salvage port. Both loops feed the locked induction yard and containment ring. Encounter identities, save schema, upgrade costs and actor models are inherited from chapter01-mvp.

The three unmodified 1K JPG maps from [Rocky Terrain 02](https://polyhaven.com/a/rocky_terrain_02) use the [Poly Haven CC0 license](https://polyhaven.com/license). File checksums match [the asset manifest](https://api.polyhaven.com/files/rocky_terrain_02). Rift_BaseColor, Rift_Normal and Rift_Occlusion correspond to Diffuse, nor_gl and AO. Other surfaces use existing project assets and new procedural enamel. The location uses original Blender geometry. [Butcher Hero gameplay](https://www.youtube.com/watch?v=K7oy59_1OXg) informed visual separation and peripheral landmarks only.

Run Python scripts from the repository root with NumPy, SciPy, Pillow and PyYAML. layout.py generates connected walking surfaces and kerbs. surfaces.py binds PBR maps. slots.json preserves the existing object and mesh names in the production prefabs. verify.py checks gate topology and spawn and route clearances independently of Unity.

## Rebuild and verify

Run from the project root with Blender 4.3. The production models and material assignments are already included, so a normal Unity build does not need Python or Blender.

```sh
python Tools/breakwater/layout.py
python Tools/breakwater/surfaces.py
blender -b -t 6 --python-exit-code 1 -P Tools/breakwater/shipyard.py
blender -b -t 6 --python-exit-code 1 -P Tools/breakwater/check_import.py
python Tools/breakwater/verify.py
```

Run EditMode and PlayMode with Android as the build target. Verify all ten prefab mesh imports, movement through the two tidal channels, containment at edges, animated wall clearance, strong packs and end-of-chapter recovery. The Microsoft Basic Render Driver gets 480 seconds for the full 8-zone profile, with 45 warmup and 240 measured samples per zone. Other renderers retain a 180 second elapsed deadline.

Extract fresh Editor camera frames with `python Tools/extract_playmode_frames.py playmode.xml NEW_DIRECTORY`. The old build 2 XML requires the separate --build2 flag. These review positions use controlled movement and unlocks. Confirm frame pacing, controls, progression and persistence independently on Android before release.
