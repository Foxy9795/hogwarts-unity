# Hogwarts (Unity) - project notes for Claude

Read `docs/HANDOFF.md` and `docs/STATUS.md` first. This file is the short version.

## What this is
A GTA-meets-Harry-Potter open-world game, Unity 6000.6.4f1 (URP 17.6, Input System). Vertical slice = Book 1 Privet Drive, player is Harry.
Personal, non-commercial fan project (Warner Bros IP; several assets are CC BY / BY-NC-SA). Weak AMD Vega iGPU laptop: graphics first, FPS later.

## Gate rule
An independent critic (fresh subagent, neutral rubric, screenshots only) must score the Privet Drive slice >= 8/10 before any other location
(Diagon Alley etc.). Never claim >= 8 without a critic result; always report the true score.
Scores so far: 3.6 -> 3.9 -> 4.9 -> 5.3 -> 6.0 (sonnet, r11c) -> 4.6 (r12) -> 4.6 (r15, same strict critic after autumn/lighting/cat/hair fixes). GATE NOT MET.
r36 critic 4.3 (after leaf fringe fix, windows interior, hedge foot shadows, SSAO softened to 0.5, hedge back faces). Plateau 4.3-4.7 over 8 rounds; remaining asks need hero assets (Harry, tabby cat at sign, period cars, real hedge model) plus: sodium-orange lamps at dusk, window depth, brick scale, near-identical houses, one-sky decision.
r16-r31 (Opus critic, fresh each round): 4.4, 4.7 (r18), 4.4, 4.3, 4.5 (r25), 4.4 (r30), 4.7 (r31). GATE NOT MET; score plateaus ~4.4-4.7 despite many real fixes. Critic's own estimate: ~6.3-6.8 if all 15 asks done, 8 needs hero assets.
Done since r15: user's generated cat (Incoming/cat_raw -> tools/blender/import_cat.py, material cat_gen), unified sun/sky/grade (TimeOfDay.cs, PostFx.cs), SSAO, cool directional shadows, weathering decals (sign_decal_* textures, S.decal_v/decal_h in bl_common.py; moss/damp/grime/lichen/blob/track/stain), toadstools + bracket fungus, road wear, TV aerials, curled fingers (harry_anim.curl_hands), darker glass/nets, lamp glow.
Still open (critic r31): hedges still read as box+decal (needs real leaf-cluster model), Harry head/hair/skin (needs scan-grade child model), cat is calico fold-ear not tabby (regenerate with M mark + spectacle rings, place at sign), window depth/reflections, period cars (Sierra/Escort/Cavalier), lamp columns, sign wording, brick scale mismatch wall vs house, tree pits as discs, sticker-like moss.
r16 baseline (Opus critic) 4.4 -> r18 4.7 after: finer darker hedges, zebra/zigzag/beacons removed, fewer leaves, brown tabby texture, SSAO feature (EnsureSsao.cs), stronger sun shadows, black hair + round black glasses, Silvia coupe removed. Critic: with all 15 fixes ~6.5-7; 8 needs hero assets (child Harry, cat, 90s cars). Top remaining asks: real cat model + Privet Drive sign beside it, hedge/car clipping, child Harry head/hands/idle pose, window depth, lawn, period lamps/bin, remove centre line.
r15 critic sub-scores: Harry 3.5, No.4 5.5, street 5, vegetation 4 (hedges worst), cars 4.5, lighting 5.5, cat 2.5. Top asks: hedge rebuild, scan-grade child head/hair, real tabby cat (M mark, spectacle rings, near the sign), fingered hands + better walk, lawn density, facade depth, house variety.
Honest ceiling with generated assets is about 6.5-7; the user must supply better models (child Harry, period 1990s cars) to go higher.

## Workflow
- Art is script-driven: Blender 4.2.9 portable at `tools/blender_dl/` (git-ignored) -> `tools/blender/*.py` generate FBX (street `privet.py`, houses `bl_houses.py`,
  hedges/trees `bl_nature.py`, cat `make_cat.py`, Harry `harry_rpm.py` + `harry_anim.py`, cars `import_car.py`). Textures: `tools/make_procedural.py`, `fetch_*.py`.
- Materials are built by `Assets/Editor/HogwartsMaterials.cs` (Hogwarts > Rebuild Art, Hogwarts > Reimport All Models). Plain colours, tints and character parts live there.
- Verify visually: `powershell -File tools/shots.ps1 -Round rNN` renders `StreamingAssets/world/shots.json` headlessly from a mirror project
  (the user's open editor locks the real project) into `docs/shots/rNN/`. Look at the images yourself before asking the user to test.
- World is data driven: `StreamingAssets/world/*.json` (places, lights, props, shots, tour).
- Gotchas: Unity rotates Blender FBX 180 deg (street mesh pre-rotated in `bl_common`); heredocs with triple quotes break the shell tool;
  `RebuildAll` must reimport Places, Characters, Cars, Npcs and Props; never commit raw downloads (`Incoming/*_raw`).

## Current state (2026-10-11)
- Harry: Ready Player Me style rigged avatar (Mixamo skeleton) from the user's download, clips authored in Blender, scar/tape/glasses added. Hair material tint matters (texture is already dark brown).
- Cat: metaball tabby, 40 cm, on the corner wall at (-12.35, 1.03, 73.5), fur texture `cat_fur`.
- Street: November look (yellowed leaves, fallen-leaf scatter, soft sun shadows, brighter ambient), Number 4 detailed, Mercedes 190E at the drive.
- Not done: period cars (Sierra/Escort/Cavalier), photoreal child Harry, denser hedges, roof/window depth, Gemini-API NPCs, Mixamo clips.
- User's own editor: let it recompile, run Hogwarts > Reimport All Models then Hogwarts > Rebuild Art, then Play. Movement/jump feel is unverified headlessly.

## Rules from the user
- Ask before downloads/installs; the user does their own logins and downloads.
- Use they/them for people whose pronouns are unknown.
- Dumbledore model was removed from the scene at the user's request.

## Hyper-real pass state (2026-10-11 evening, usage limit hit mid-pass)
- r39 critic 3.8 (all new cars upside down, since fixed). r40 render (upright cars, brighter exposure) was still running: look at docs/shots/r40 first.
- Added: wx_* PBR textures (108 sets, real tile sizes from tools/wx_tile_measure.py -> Assets/Art/tile_metres.txt), new hedge generator tools/blender/veg_hedge.py, 9 period cars car_*.fbx (converted with --roty 180; Peugeot/Chevette/Land Rover/Range Rover dropped as broken), sky_overcast_soil_2k + qwantani dusk HDRIs, age warp in bl_common.py, bl_extras.py (bins, bikes, fences, paving, pots), cat re-baked as tabby (tools/blender/cat_bake_tabby.py + import_cat.py).
- Critic r39 to-do, not yet done: hedges (remove stick stems, smaller darker leaves, darker hedge_core instead of lime flat panels), delete ball shrubs, revert garden-wall body to bricks085, remove road wheel-track/stain decals and black lumps, soften damp/grime/lichen decals (rectangular), roof moss should use sign_decal_patch not wall moss, lawn too dark/noisy (brighten tint, drop daisies), darken kerb, lamp glow too white (lower emission ~4.5), Harry skin tint to ~(0.86,0.72,0.64) and hair volume, window black voids on lit windows by day, lower sun intensity/shadow strength (pick overcast), UK two-post street sign with cat beside it, cat ears upright + brighter fur.
- Unused downloads waiting in Incoming/: user_dl (Honeydukes shop, PS2/GameCube Harry/Filch low-poly), cars_web, cat_web, harry_web, wx, veg, sky_web (gitignore big folders).

## Update 2026-10-12 (hyper-real pass, continued)
- Car flip root cause: import_car.py kept a rotated parent node, so Blender and Unity disagreed. Fixed by baking transforms into meshes (now default, --keeproot to disable) and using --flip, NOT --roty. Cars now upright in Unity (r42/r43).
- r42 critic 4.3. Fixed after: patch decals removed, cars lowered + blob shadows, lit windows no longer black by day, sodium lamps, bricks085 tile 0.5, shadow strength 0.82, sun 1.9 (r43 rendered, not re-scored).
- Added: 12 scanned Poly Haven props (Props/wx_*.fbx: pot_clay, plant4, wateringcan, bucket, crate, handtruck, compost, planterbox, broom, football, gnome, trashcan) scattered by privet.py drop_prop(); tools/blender/prop_convert.py converts any glTF prop.
- Still wrong (critic r42): some street cars read black (check SetupImportedMaterials uses FBX diffuse colour only), no visible sun shadows in Unity render despite settings, hedges still box-like, Harry head/hair/hands, 1-pole street sign, house brick vs wall brick scale, unused cars list (Peugeot/Chevette/Land Rover broken models deleted).
