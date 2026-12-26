# Hogwarts open-world game — full handoff (written 2026-10-07, before the chat was cleared)

Read this first in any new session. It records everything that happened, what exists, what was deleted, and what to do next.
Personal, non-commercial fan project (Harry Potter / Warner Bros / J.K. Rowling IP). Never publish or sell it.

## 1. What the user wants
A faithful GTA-meets-Harry-Potter open-world game. The player is Harry; Book 1 (Philosopher's Stone) first, in story order from Privet Drive.
Target look: hyper-realistic, a faithful Hogwarts. Hardware: a weak AMD Vega iGPU laptop (Windows 11, 157 GB free on C:), so performance matters.

### User mandate (v3, "last pass for Book 1, target 9.5/10 from a very strong critic") — still the quality bar
- Nothing may look like geometric primitives: curved walls and ceilings, bevels on everything, quoin/brick coursing that matches.
- A real Great Hall; object-to-ground contact (AO, skirts, dirt); realistic grass; natural lighting and shadows; nothing pure white (weathering tints).
- Diagon Alley bright, with no gap between the Leaky Cauldron and the shops.
- ALL Book 1 places present: Privet Drive No. 4 + cupboard under the stairs, zoo (snake), Hut-on-the-Rock, Leaky Cauldron + brick wall, Diagon Alley
  (Ollivanders, Flourish & Blotts, Madam Malkin's, Eeylops, Apothecary, Quality Quidditch Supplies, Menagerie), Gringotts + vault carts, King's Cross +
  Platform 9 3/4 + Hogwarts Express, Hogsmeade station, the boats + Black Lake, Hogwarts exterior (towers, Great Hall, clock tower, covered bridge,
  viaduct, Astronomy tower, Owlery), Entrance Hall, Great Hall, Grand Staircase, Gryffindor tower/common room/dorm, Potions/dungeons, Library, Trophy Room,
  Hospital Wing, Headmaster's office, third-floor corridor + trapdoor, Mirror of Erised room, Hagrid's hut, Whomping Willow, Quidditch pitch, greenhouses,
  Forbidden Forest, plus the trapdoor challenges: Fluffy + harp, Devil's Snare, flying keys, wizard's chess, troll, potion riddle, Quirrell chamber.
- Every place has moving NPCs with decent animation; portraits move; windows are varied and show the real outside world; beds with folded blankets and
  pillows; torches and lamps must emit light at the flame; the Mirror of Erised shows Harry's parents moving; no falling through floors.
- Quality control: run an independent critic each round (brief below), do not claim >= 9.5 without it, and be honest about the real score.
- The user may be asleep or away. Ask only if truly blocked. Web use is allowed.

## 2. History in one page
1. **Three.js prototype** (`Claude/hogwarts-game`, Vite + Node proxy to Gemini): the first playable. User rejected its look as "old Minecraft" (crude procedural geometry,
   flat/bright lighting, collision bugs). It still exists and is NOT deleted. Its `src/world/castle.js` holds the castle modelling code (arches, window panels, rooms).
2. **Unreal Engine 5.5.4 rebuild** (`Claude/hogwarts-ue`): a C++ module (HogwartsUE) + Python editor scripts (headless commandlet) + Blender 4.2.9 portable
   modelling (bmesh generators per location, glTF export, Interchange import). It reached: a castle exterior and lake, Diagon Alley, King's Cross + Hogwarts Express,
   Hogsmeade, Privet Drive, zoo, Hut-on-the-Rock, Great Hall, ~15 castle rooms, Fluffy/harp/chess/etc., ~273 NPCs (mannequin + modelled heads/hats/robe pieces),
   a tour-mode screenshot harness and critic loop (rounds r06-r09, 61 shots each).
   My honest self-estimate at the end: **about 5-6 / 10**. The independent critic never returned a score (two runs died on API rate limits).
3. **On 2026-10-05 the user asked to "delete everything" and confirmed the WHOLE `hogwarts-ue` folder (~6.6 GB). It was deleted. There was no git repo and no backup.**
   Gone for good: all Blender generators, UE C++/Python, tour scripts, screenshots, imported content. Only knowledge (this document) and `hogwarts-game` remain.
4. 2026-10-07: the user asked whether Unity would be better/easier. Answer below; user said yes to going ahead.

## 3. Lessons learned (apply them to the new build)
- The engine was never the main problem. The art was: procedural geometry, flat-shaded procedural people, thin textures. A 9.5/10 look needs real character models,
  real animation and real hand-made / licensed assets in any engine.
- Weak iGPU: Unreal's Lumen / shadows were too heavy and Nanite unusable. Unity URP with baked lighting is the sensible target.
- Procedural generation worked for architecture (shells, arches, vaults, shopfronts) but failed for organic things (people, fur, grass, mountains).
- Pipeline pain to avoid: ~13 min exports + ~1 h re-imports per change; Interchange creating convex hulls on decorative meshes (caused falls); half-float UV limits;
  huge mesh counts from per-cell splits; hand-edited coordinate conversions (three (x,y,z) -> UE (x,z,y)*100, yaw fix) causing mirrored worlds.
- Specific bugs found late (so check for the equivalent): material keys missing from the materials JSON silently fall back to default white (mirror glass, harp);
  props modelled "toward +y" ended up inside their own backing block (Ollivanders' wands invisible); beds oriented with head to the door; translucent lit glass looks
  white in strong light; first-person tour shots were too dark/tight for a critic.
- Tour/critic method that worked: a scripted camera tour (fixed coordinates, hour of day) saving PNGs per location, then an independent agent scoring them with the brief.
- Never run two engine processes at once; run long jobs in the background; log errors; test fall-through with a floor-scan on every spawn.

## 4. Unity vs Unreal — the answer given to the user
Unity is easier to program (C#), iterates faster, and URP runs much better on the Vega iGPU. It will NOT make art quality better by itself; Unreal still wins at the top end
on strong GPUs. Recommendation (accepted by the user): rebuild as a **vertical slice first** (Privet Drive -> Diagon Alley), use **licensed or free humanoid character assets**
instead of generating people, and keep the Book 1 layout **data-driven** so places are added one at a time. ("The 3 of them" = these three points.)

## 5. Plan for the Unity project (`Claude/hogwarts-unity`)
1. Install check: Unity Hub / Editor are NOT installed (checked Program Files and AppData on 2026-10-07). Needs Unity Hub + a Unity 6 (6000.x) LTS editor with
   Windows Build Support, using the free Personal license (the user signs in themselves; never enter their credentials). Ask the user before downloading/installing.
   There is a `unity` plugin with skills (new-unity-project, unity-cli, migrate-birp-to-urp, urp-postprocessing, physics-3d-collision, initialize-ai-navigation...).
2. Create a URP project, C#, Input System, first-person Harry controller (capsule collider, CharacterController, step-up), sensible FOV, baked lighting + light probes,
   a Highland-grey time-of-day (no pure white, filmic tonemapping, soft bloom).
3. **Data-driven world**: JSON/ScriptableObject describing each place (id, origin, prefab, spawn, NPC list, lights, time of day). A loader builds scenes or additive-loads them.
   Keep the old coordinate convention out of it: use Unity's (x east, y up, z north) only.
4. **Characters**: use licensed/free humanoid assets (check licences, personal non-commercial use): e.g. Unity Asset Store free packs, Quaternius/Kenney CC0 humanoids,
   Mixamo animations (needs the user's Adobe login: ask the user to download and place the FBX files, never log in for them). Share one Humanoid avatar so animations retarget.
5. Environment: model architecture in Blender (reuse the ideas of the old generators: bevelled boxes, arches, vaults, lathe columns) or use CC0 kits; PBR textures from
   Poly Haven (CC0). Start with Privet Drive (Number 4, hedges, street, cupboard under the stairs) then Diagon Alley (lane, Leaky Cauldron, Ollivanders, Gringotts hall).
6. Quality loop: scripted camera tour (a MonoBehaviour that visits named coordinates and saves PNGs to docs/critic/rNN) + an independent critic agent using the brief in section 7.
7. Tests: a floor-scan that raycasts every spawn point and fails on no ground; a capsule sweep through each place; log errors from the Editor/Player log every round.

## 6. Open issues and unfinished ideas (from the Unreal build; reuse as a to-do list)
NPC robes/faces were low quality; grass spiky; Quidditch stands odd; harbour boats/pier lighting (Harry silhouette); window glass flat; steam static; Gringotts/Leaky/Ollivanders
interiors thin; Flourish & Blotts, Malkin's, Eeylops, Apothecary, Quidditch shop, Menagerie, vault carts, hut-on-rock interior, trophy room paintings still thin; Mirror of Erised needs
moving parents; greenhouse gardeners animate; portraits move; exterior stone showed repeated pale squares; mountains looked jagged (a smoothed ring was tried); lighting/shadow tuning;
a packaged build for faster first launch.

## 7. Critic brief (give verbatim to a fresh independent agent each round; images in docs/critic/rNN)
You are an independent, demanding reviewer: a senior environment artist / art director at a AAA studio and a lifelong fan who knows the Philosopher's Stone book and film sets.
You did not build this game and have no interest in flattering it. Review PNG screenshots (1920x1080, one per location) by opening each with Read. Judge only what is visible.
Scale: 10 = indistinguishable from the film sets / top AAA; 8 = polished AAA shot with minor flaws; 6 = competent indie / good asset-pack scene; 4 = obvious prototype; 2 = programmer art; 0 = broken.
Score each screenshot 0-10, then categories (A photorealism of materials and lighting, B accuracy to Hogwarts/film/book, C architectural and environmental detail and variety,
D composition/atmosphere/polish, E completeness vs the Book 1 location list), then ONE overall score (one decimal). Mark each Book 1 location Present-and-convincing / Present-but-weak / Missing.
Give the 15 most valuable concrete fixes in order of score impact, and one sentence on the score if all 15 were done well.

## 8. Standing rules for the assistant
- Do not claim the game is "finished" or >= 9.5 without an independent critic result. Report the true score.
- Confirm before destructive or outward-facing actions (deleting folders, installing big software, downloading files, entering any account or credentials). The earlier
  "delete everything" was ambiguous and I asked first; the user then chose the whole Unreal project.
- Create backups / use git from day one in the new project (`git init` in `hogwarts-unity`; keep large binaries out with .gitignore / Git LFS if needed) so nothing is lost again.
- Long jobs: run in the background with long timeouts; never two engine processes at once.
- Use `they/them` for people whose pronouns are unknown.
