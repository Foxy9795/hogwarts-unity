# Status (updated 2026-10-07)

Read HANDOFF.md first for mandate, lessons and the critic brief.

## What exists (compiled and floor-scan PASS on Unity 6000.6.4f1, URP template; not yet played)
- `Assets/Scripts/Core`: `WorldData` (JSON model, Unity axes only), `WorldLoader` (builds places from `StreamingAssets/world/places.json`: optional Resources prefab, greybox ground/blocks, NPCs), `GameBootstrap` (sun + world + Harry; `-hogwartsPlace/-hogwartsSpawn/-hogwartsHour`), `TimeOfDay` (grey Highland light).
- `Assets/Scripts/Player/HarryController.cs`: first-person CharacterController, 1.45 m, Input System package.
- `Assets/Scripts/Tools`: `FloorScan` (raycast every spawn + grid, reports holes), `TourCamera` (screenshots from `world/tour.json` to `docs/critic/<round>/`; `-hogwartsTour rNN -hogwartsQuit`).
- `Assets/Editor/HogwartsMenu.cs`: menu `Hogwarts/Create Bootstrap Scene` and `Floor Scan`; batch methods `CreateBootstrapScene`, `FloorScanBatch`.
- `Assets/StreamingAssets/world`: `places.json` (Privet Drive + Diagon Alley greybox), `tour.json` (4 shots).
- `Packages/manifest.json`: from the Unity URP template (URP 17.6, Input System 1.19) plus the screencapture and imageconversion modules.

## Blocked on
Nothing. Unity installed; project imported 2026-10-07.

## Next steps
1. Open the project in Unity Hub, open Assets/Scenes/Bootstrap.unity, press Play, walk the greybox (not yet done).
2. Floor scan already passes. Run a first tour round into `docs/critic/r01`.
5. Then real content: Number 4 + cupboard (Blender), humanoid NPC assets, PBR textures (Poly Haven), baked lighting.


## 2026-10-07 night: self-verification loop
- `powershell -File tools/shots.ps1 -Round hN` renders headless screenshots (StreamingAssets/world/shots.json) from a MIRROR of the project (works while the editor is open) into docs/shots/hN. Look at them before asking the user to test.
- FBX orientation gotcha: Unity's importer turns Blender models 180 degrees about the vertical axis; bl_common.build_objects pre-rotates the mesh so Unity coordinates equal the authored (x east, y up, z north) ones. Lights, props and spawns are authored unrotated.
- Real branded cars: download a model (Sketchfab etc., check licence), run `blender -b -P tools/blender/import_car.py -- model.glb --name ford_escort`, then re-run privet.py; driveway cars then use Assets/Resources/Cars/*.fbx.
- Textures: Poly Haven (tools/fetch_polyhaven.py) + ambientCG (tools/fetch_ambientcg.py, CC0, has real green grass).
