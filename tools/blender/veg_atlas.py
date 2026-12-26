"""Shared layout of the veg_ foliage atlases (pure python, no bpy): used by tools/veg_textures.py (writes the PNGs) and by
tools/blender/veg_hedge.py + veg_ground.py (UVs).  Both atlases are 2048x2048, 4x4 cells of 512 px, cell 0 is the TOP-LEFT cell of the
image.  Every sprig / plant is drawn with its attachment point at the bottom centre of its cell and its axis pointing up (+v).

Unity material ids (= texture folder names under Assets/Art/Textures, all start with 'leaf_' so HogwartsMaterials.cs builds them as
double-sided alpha-cutout materials, BaseMap tiling 1, no tint):
  leaf_hedge2        sprig cards for the privet hedge (this atlas)
  leaf_hedge2_wall   opaque 2.3 m x 2.3 m photographic hedge surface (u,v 0..1 = 2.3 m), ground-level woody base painted at the bottom
  leaf_hedge2_wallb  second colourway of the same,   leaf_hedge2_wallc  third colourway
  leaf_ground2       ground cover atlas (this layout)
  leaf_veg_soil      damp leafy soil (UVs authored in metres / SOIL_TILE_M)
  leaf_veg_moss      moss carpet   (UVs authored in metres / MOSS_TILE_M)
"""

CELLS = 4
WALL_METRES = 2.3          # side length of the wall textures in metres
SOIL_TILE_M = 1.2
MOSS_TILE_M = 0.45

HEDGE_ATLAS = 'leaf_hedge2'
GROUND_ATLAS = 'leaf_ground2'
WALLS = ('leaf_hedge2_wall', 'leaf_hedge2_wallb', 'leaf_hedge2_wallc')

# hedge sprig atlas: kind -> cell indices
HEDGE_CELLS = {
    'green': (0, 1, 2, 3, 4, 5),
    'yellowish': (6, 7),
    'autumn': (8, 9),
    'dead': (10,),
    'newgrowth': (11,),
    'dark': (12, 13),
    'bare': (14,),
    'ivy': (15,),
}

# ground atlas: kind -> cell indices
GROUND_CELLS = {
    'nettle': (0,),
    'nettle_dry': (1,),
    'dandelion': (2, 3),
    'grass': (4, 5, 6),
    'grass_dry': (7,),
    'weed': (8, 9),
    'ivy': (10,),
    'moss': (11,),
    'litter': (12, 13, 14, 15),
}


def cell_uv(cell, inset=0.0004):
    """(u0, v0, u1, v1) of an atlas cell (cell 0 = top-left of the image, v up)."""
    c, r = cell % CELLS, cell // CELLS
    s = 1.0 / CELLS
    return (c * s + inset, 1.0 - (r + 1) * s + inset, (c + 1) * s - inset, 1.0 - r * s - inset)
