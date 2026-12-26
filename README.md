# Hogwarts (Unity)

A personal, non-commercial open-world 3D fan project built in **Unity 6000.6.4f1** (URP 17.6, Input System) exploring a Book 1 **Privet Drive** vertical slice.

## Architecture & Workflow

- **Procedural & Script-Driven Art (`tools/blender/`):** Street geometry (`privet.py`), houses (`bl_houses.py`), vegetation (`bl_nature.py`, `veg_hedge.py`), props (`bl_extras.py`, `prop_convert.py`), character/animation (`harry_rpm.py`, `harry_anim.py`), and vehicles (`import_car.py`) are authored and baked via Blender Python scripts.
- **Data-Driven World (`Assets/StreamingAssets/world/`):** Places, lights, props, camera shots, and tour definitions are configured via JSON.
- **Editor Tooling (`Assets/Editor/HogwartsMaterials.cs`):** Automated material setup and model reimport (`Hogwarts > Reimport All Models`, `Hogwarts > Rebuild Art`).
- **Headless Visual Verification (`tools/shots.ps1`):** Renders camera shots from `StreamingAssets/world/shots.json` into `docs/shots/` for iterative visual review.

## Notes

- Large generated/downloaded raw binary assets (such as portable Blender builds, raw `Incoming/` downloads, and oversized `.fbx`/texture packs) are excluded from git history; regenerate them locally using the scripts in `tools/`.
- See `CLAUDE.md` and `docs/` for detailed engineering notes, asset pipeline gotchas, and visual review history.
