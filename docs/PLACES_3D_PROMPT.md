# Prompt pack: Harry Potter Book 1 places for a 3D-generation AI

Personal, non-commercial fan project. Do not publish or sell. Paste SECTION A once as the master/system prompt, then paste ONE place
block from SECTION C per generation. Generate each place as its own model so it can be placed in Unity by coordinates.

---------------------------------------------------------------------------------------------------

## SECTION A. MASTER PROMPT (paste first, keep for every place)

You are generating game-ready 3D environment assets for a realistic open-world game set in the world of Harry Potter and the Philosopher's
Stone (book 1, 1991 to 1992, plus the look of the first film). The style target is photoreal and period-accurate: it should be hard to
tell from the film sets. Never cartoon, never low-poly toy look, never stylised.

OUTPUT FORMAT (every asset)
- One mesh per place, exported as GLB or FBX, units in metres, 1 unit = 1 m, Y up, forward = +Z, origin at ground level at the centre of the entrance.
- Real-world scale: doors 2.0 m, ceilings 2.4 to 3 m in houses, stair risers 17 cm, human eye height 1.45 m (Harry is 11).
- PBR materials: base colour, normal, roughness, ambient occlusion (and metallic where needed). Textures 2K, tileable where possible.
- Separate named objects: Walls, Floor, Roof, Windows, Doors, Props, Lights, Collision. Collision meshes simple and watertight.
- Walkable: floors continuous with no gaps, no holes, no floating geometry. Door frames at least 1.0 m wide so a 0.5 m capsule can pass.
- Target 150k to 400k triangles per exterior, 100k to 250k per interior. Clean topology, no z-fighting, no overlapping duplicate faces.
- Real thickness on walls (25 to 45 cm), real depth on windows (reveals 12 to 20 cm), real roof overhangs, gutters, chimneys.

QUALITY RULES
- Nothing may look like a plain geometric primitive: bevel every edge, break up straight lines, add wear, stains, moss, chips, sagging.
- Nothing pure white or pure black. Weather and tint every surface. Stone is grey-brown, plaster is cream, wood is dark and aged.
- Contact grounding: dirt, grass and moss where objects meet the ground, ambient-occlusion shadow in all corners.
- Light sources (torches, lamps, candles, windows) must exist as real objects, with an emissive material AND a named light at the flame.
- Windows show a believable outside or interior, never flat blank panels. Add glass with a slight reflection and grime.
- Keep it British: UK plugs, brick bond, slate and clay tile, red post boxes, imperial-era signage for the early 1990s.

ART DIRECTION
- Hogwarts and the wizarding world follow the film production design: aged sandstone and grey stone, dark oak, wrought iron, warm candle and
  torch light inside, cold blue-grey Highland light outside, mist, wet stone.
- The Muggle world (Privet Drive, King's Cross, the zoo) is 1990s Surrey and London: tidy, a little grey, ordinary.
- Everything has a history: use asymmetry, repairs, uneven stone, different window sizes, carved details, patina.

DO NOT include any characters, creatures, text overlays, logos or watermarks unless the place block asks for them.
If a requested element is unclear, choose the most film-accurate interpretation.

---------------------------------------------------------------------------------------------------

## SECTION B. SHARED SET DRESSING LIBRARY (generate once, reuse everywhere)

Generate these as small separate props so every place can reuse them:
1. Torches and wall sconces (iron brackets, flame emissive, light), chandeliers (iron rings, hundreds of candles), floating-candle model (one candle, no wire).
2. Wooden doors (oak planked, iron strap hinges, ring handle, arched and square versions), portcullis, trapdoor with ring.
3. Stone arches, columns (round, clustered, twisted), vaulted rib ceiling segments, gargoyles, statues of armoured knights, suits of armour.
4. Furniture: long refectory tables and benches, four-poster beds with red or green hangings, armchairs, desks, school desks, bookcases, ladders.
5. Books (stacks, shelves with leather spines in many sizes), scrolls, quills, ink pots, cauldrons (pewter, copper, brass), glass bottles and potion jars.
6. Portrait frames (ornate gilt, several sizes, blank canvas slot for animated content), mirrors, tapestries and banners (Gryffindor, Slytherin, Hufflepuff, Ravenclaw).
7. Brooms (a school broom and a racing broom), owls' perches, cages, trunks, wands in boxes.
8. 1990s Muggle props: red post boxes, telephone boxes, street lamps, parked 1980s British cars (Ford Sierra, Escort, Vauxhall Cavalier, Austin Metro), dustbins, hedges, garden gnomes.

---------------------------------------------------------------------------------------------------

## SECTION C. PLACE BLOCKS (one generation each, in story order)

Each block gives: what it is, footprint and scale, key features, materials, lighting, and gameplay needs. Copy a block after Section A.

### C01. 4 Privet Drive (house, front garden, back garden, interior)
Detached 1960s two-storey brick house in Little Whinging, Surrey. About 8 m wide, 10 m deep, hipped slate roof with two chimneys, integral
garage with a white up-and-over door, small front porch with a blue front door, number 4 in brass, a bay window on the ground floor.
Tidy lawn and low privet hedge, brick gatepost, concrete drive, immaculate flower borders, a galvanised dustbin by the garage.
Interior (walkable): hall with a staircase, the CUPBOARD UNDER THE STAIRS (about 1.6 m x 1 m, sloped ceiling, a bare bulb, a small mattress,
cobwebs, a tiny door with slats), living room with a gas fire, kitchen, Dudley's second bedroom, Harry's second bedroom, bathroom.
Materials: mid-brown brick in stretcher bond, white UPVC windows, slate roof, magnolia walls, patterned carpet, net curtains.
Lighting: soft overcast daylight outside, warm tungsten bulbs inside. Gameplay: all doors passable, stairs walkable, the cupboard enterable.

### C02. Privet Drive street (about 250 m long)
A quiet suburban cul-de-sac style street: identical detached houses with small differences in porch, door colour and car, kerbs, pavements,
verge trees (silver birch and lime), sodium-style street lamps, a road sign reading "Privet Drive", a wall at the corner where a tabby cat sits.
Autumn mood: yellowed leaves on pavements. No road markings except a few at junctions. Parked period cars only.

### C03. The zoo, reptile house
1990s London zoo reptile house interior: a long room, dim lighting, glass-fronted vivariums along both walls (about 1.5 m high),
a large python enclosure with glass that can be seen shattering later, damp floor, warm orange light, tropical plants, information plaques.
Plus a short exterior concourse with a cafe and railings. Lighting: low warm light with blue vivarium glows.

### C04. The hut on the rock
A tiny sea-swept stone cottage on a rock in grey rough sea, a single room with a broken-down door, a fireplace, a sofa, an old sleeping bag,
storm-damaged window, a rowing boat tied below. Rock about 20 m across, waves breaking, cold storm light, one lit lamp inside.

### C05. The Leaky Cauldron
Dark Victorian pub in London between a bookshop and a record store. Narrow brick front with a worn painted sign of a cauldron.
Interior (walkable): low beamed ceiling, uneven wooden floor, bar counter with tankards, round tables, a stone fireplace, stairs to rooms,
a back door to a small walled courtyard with a plain brick wall (the entrance to Diagon Alley, bricks arranged in a pattern that can be animated open).
Materials: dark oak, nicotine-stained plaster, copper pots, mismatched chairs. Lighting: warm, dim, candles and a log fire.

### C06. Diagon Alley (the whole street, about 120 m)
A curving, steep cobbled shopping street with leaning, tall, crooked timber and plaster buildings that overhang the street,
no straight lines, chimneys at angles, hanging signs, striped awnings, crates and barrels outside shops, bright daylight through a gap in the buildings.
It must connect directly to the Leaky Cauldron courtyard with no gap. Shops (each also a separate interior, see C07 to C13):
Ollivanders, Flourish and Blotts, Madam Malkin's, Eeylops Owl Emporium, the Apothecary, Quality Quidditch Supplies, Magical Menagerie, Gringotts at the top.
Materials: warm plaster, dark half-timbering, worn cobbles, patched slate and tile roofs. Lighting: bright, slightly golden, with lamp posts.

### C07. Ollivanders
Very narrow, very tall shop. Floor to ceiling shelves packed with thin long wand boxes (thousands, dusty, each slightly different),
a sliding ladder, a single counter, a gold leaf shop sign, dust motes. The interior is lit by one hanging lamp and the window. Shop floor 4 m x 6 m, ceiling 5 m.

### C08. Flourish and Blotts
A bookshop with floor-to-ceiling bookcases on several levels with a mezzanine and a spiral staircase, ladders, stacked books, a cage of
biting books, a display table, warm yellow lamps. Floor 8 m x 10 m, two storeys.

### C09. Madam Malkin's Robes for All Occasions
Fitting shop: a round fitting platform with a mirror, a counter, shelves of folded black robes, measuring tapes, pins, stools, a changing curtain, lilac walls.

### C10. Eeylops Owl Emporium
A dim shop full of perches and cages, straw and feathers on the floor, a wooden counter, sacks of owl feed, high windows. Dozens of empty perch positions for owls.

### C11. The Apothecary
Dark, narrow shop with jars on every shelf (beetle eyes, dried herbs, powders), hanging bundles of herbs, scales, brass cauldrons, a counter, a pungent green-yellow light.

### C12. Quality Quidditch Supplies
Bright shop with broomsticks on racks (a Nimbus 2000 display in the window), Quidditch robes, balls (Quaffle, Bludger, Snitch cases), posters, wooden counter.

### C13. Magical Menagerie
A cluttered pet shop with stacked cages, a window showing toads and cats, straw, a counter, a wooden staircase.

### C14. Gringotts Bank (exterior, great hall, tunnels)
White marble building leaning over the street, 3 storeys, bronze doors, a uniformed doorman position. Great hall (walkable): an enormous
marble hall about 40 m x 20 m, ceiling 12 m with huge brass chandeliers, long counter along both walls with high stools, goblin desks, marble
floor in a pattern, columns. Underground: a stone mine-cart tunnel with rails running to vaults, a vault door (round, iron, many locks), a cart.
Lighting: bright chandelier light in the hall, torch light underground.

### C15. King's Cross Station, Platform 9 3/4 and the Hogwarts Express
Victorian London terminal: a huge arched iron and glass roof, platforms with numbers, brick pillars with platforms 9 and 10 divided by a brick wall,
a barrier through which the secret platform is reached, a sign reading 9 3/4, and the scarlet steam locomotive with maroon carriages and a steaming chimney.
Locomotive about 25 m, carriages with compartments (walkable, red upholstered benches, luggage racks, window blinds). Lighting: grey daylight through glass, warm carriage lamps.

### C16. Hogsmeade station
A small, snowy wooden Victorian station on a mountain platform, a lamp post, a bench, a sign reading Hogsmeade, a path leading to carriages. Evening light, lanterns.

### C17. The boat landing and Black Lake
A jetty at the foot of a cliff, small wooden boats (4 seats, a lantern), a huge lake with mist, the castle silhouette on a cliff above, a tunnel through rock that opens onto a dock under the castle.

### C18. Hogwarts castle exterior and grounds
Huge Gothic sandstone castle on a cliff above a lake, many towers of different heights with conical slate roofs, a Great Hall block with tall
windows, a clock tower with a working clock face, a covered wooden bridge, a stone viaduct, the Astronomy Tower, the Owlery, the main gatehouse and
courtyard, walls and battlements, hundreds of windows in different sizes and shapes, chimneys, buttresses and gargoyles.
It must read as the film castle: layered and asymmetric. Also the Whomping Willow, Hagrid's hut with a small pumpkin patch, the greenhouses, the Quidditch pitch
(oval pitch, three golden hoops at each end, stands), the Forbidden Forest edge with dense ancient trees. Lighting: mist, grey blue, low sun.

### C19. Entrance Hall and Grand Staircase
Huge stone hall about 25 m x 15 m, high vaulted ceiling, enormous double oak doors, torch-lit walls, four giant hourglasses for house points,
a vast marble staircase ascending several floors with banisters, tall arches, moving stairs (separate flight pieces that can rotate), and paintings in gilt frames on every wall.

### C20. The Great Hall
A hall about 45 m x 15 m, ceiling about 20 m with exposed dark roof beams and a place for an enchanted night sky, four long house tables with benches and a raised staff table with a golden lectern,
high pointed windows on both sides, thousands of floating candles (as many instances of a single candle prop), a massive fireplace, house banners, a stone floor, a large oak door.
Lighting: warm candlelight and a deep star-lit ceiling.

### C21. Gryffindor Tower, the Fat Lady portrait, common room and dormitories
A round tower with a spiral stair, the Fat Lady portrait on a stone wall and a hole behind it, a circular common room (about 10 m diameter): big stone fireplace, red armchairs and sofas, tables, tall arched windows, noticeboard, bookshelves, banners.
Boys' dormitory: round room with five four-poster beds with red hangings, trunks at the foot of each bed, small windows. Lighting: warm firelight.

### C22. Potions classroom and dungeons
Cold stone dungeon classroom about 12 m x 8 m, low arched ceiling, stone benches with cauldrons, shelves of jars with preserved things, a large blackboard, a teacher's desk, torches giving green-yellow light.
Plus a dungeon corridor network with stone doors and a Slytherin common room (long, low, greenish, windows looking under the lake).

### C23. Library and the Restricted Section
A tall, long library with endless bookshelves rising over 6 m on multiple floors, balconies and spiral stairs, reading tables with green lamps, a rope barrier and a gated Restricted Section with chained books. Dusty, dim, warm.

### C24. Hospital Wing
A long white-grey ward with rows of iron beds with folded blankets and pillows, a desk, medicine cabinets, tall windows, moonlight and bluish night light.

### C25. Trophy Room and corridors
A glass-fronted display room with shelves, a pedestal and a gilt-framed award cabinets, plus several stone corridors with arched windows, suits of armour, and portraits.

### C26. Headmaster's office and gargoyle staircase
A stone gargoyle that rotates to reveal a spiral staircase to a circular, book-lined office with a huge desk, a perch for a phoenix, many whirring silver instruments, portraits of past headmasters, a sorting hat shelf, and a high arched window.

### C27. The third-floor corridor and trapdoor chamber (Fluffy)
Forbidden corridor behind a locked door; a round stone room with a wooden trapdoor in the floor (iron ring), a harp, and a tall ceiling. Below: a deep chamber.

### C28. The Philosopher's Stone challenge chambers (in order)
(a) Devil's Snare room: a damp stone pit with thick vines. (b) Flying keys room: a high chamber with a locked door, a broom rack and a wide circular space. (c) Wizard's chess: a very large black and white chessboard room with giant stone chess pieces (all 32), 16 m x 16 m. (d) The troll's room: a dim bathroom-like room with broken stalls. (e) The potion riddle room: a stone vault with a table of seven bottles and a fire door. (f) The Mirror of Erised room: a small chamber with a gilded mirror taller than a man, ornate inscription frame, a single lamp.

### C29. Hagrid's hut
A round, low, thatched stone hut with a chimney, a pumpkin patch, a front door too small, a kennel; interior one big round room with an enormous bed, a big fireplace, a table and chairs, hanging pots and sausages, a kettle.

### C30. Forbidden Forest
Dense, dark, ancient forest with huge old trees, ground mist, roots, rocks, a path, dim blue moonlight, a clearing.

---------------------------------------------------------------------------------------------------

## SECTION D. HOW TO USE THESE WITH A 3D GENERATOR (tips)

- Generate Section B props first, then places. If the tool supports "image to 3D", feed it a film still or concept sketch of the place plus the block.
- Ask for 3 variants per place and pick the best; reject anything with melted geometry, fused interiors, or text artifacts.
- If the generator cannot do interiors well, split each block into Exterior, Interior shell, and Props, and ask for them separately.
- Always request: "separate named objects, simple collision mesh, no characters, neutral background, 2K PBR textures".
- Send finished files to the project folder `Incoming/` and tell Claude the place id (C01 to C30). It will import, scale, place by coordinate,
  add lights and colliders, run the floor scan, and render critic shots.
