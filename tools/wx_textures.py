"""wx_ texture ingest: download CC0 PBR sets (ambientCG, Poly Haven) and write them as project texture folders
Assets/Art/Textures/wx_<name>/wx_<name>_diff.png (+ _nor.png OpenGL normal, + _mask.png  R=metallic G=AO B=0 A=smoothness).
Every download goes into its own new directory Incoming/wx/dl/<src>/<id>/ ; archives are only read with zipfile (image members
only, no extraction of .blend/.usdc/.tres) and the script is run with python -I.
    python -I tools/wx_textures.py list
    python -I tools/wx_textures.py build [name ...]       (no names = everything missing)
Metrics (seam error, mean colour, estimated real-world tile size) are written to Incoming/wx/textures_report.json.
Licence: ambientCG and Poly Haven are CC0."""
import io, json, os, sys, urllib.request, zipfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
TEX = os.path.join(ROOT, 'Assets', 'Art', 'Textures')
DL = os.path.join(ROOT, 'Incoming', 'wx', 'dl')
REPORT = os.path.join(ROOT, 'Incoming', 'wx', 'textures_report.json')
UA = {'User-Agent': 'hogwarts-fan-project-fetch'}

# name, source, id, resolution, kind, tile metres (None = estimate from course period), course/gauge (m) used for the estimate, note
# kind: base = main surface material, var = variant of a base, overlay = detail/grunge layer, decal = alpha decal
B = 0.075      # UK brick course (65 mm brick + 10 mm mortar)
SPEC = [
    # ---- bricks (2K)
    ('brick_londonstock',        'acg', 'Bricks105', '2K', 'base', None, B, 'London stock yellow/buff, running bond'),
    ('brick_londonstock_grimy',  'acg', 'Bricks053', '2K', 'base', None, B, 'yellow stock with soot grime in the mortar'),
    ('brick_red_facing',         'acg', 'Bricks101', '2K', 'base', None, B, 'warm red facing brick, odd dark burnt bricks'),
    ('brick_red_orange',         'ph',  'red_brick', '2K', 'base', None, B, 'smooth warm orange-red 70s/80s estate brick'),
    ('brick_victorian_multi',    'acg', 'Bricks026', '2K', 'base', None, B, 'multi-tone red/purple Victorian brick'),
    ('brick_brown_engineering',  'acg', 'Bricks057', '2K', 'base', None, B, 'brown engineering brick, pale mortar'),
    ('brick_dark_purple',        'acg', 'Bricks054', '2K', 'base', None, B, 'dark purple-brown engineering brick'),
    ('brick_dark_red_grime',     'acg', 'Bricks023', '2K', 'base', None, B, 'dark red with grimy white mortar'),
    ('brick_brown_modern',       'acg', 'Bricks073A', '2K', 'base', None, B, 'dull brown-red 1970s brick'),
    ('brick_mixed_pink',         'acg', 'Bricks030', '2K', 'base', None, B, 'pale pink/orange mixed brick'),
    ('brick_black_mossy',        'acg', 'Bricks073C', '2K', 'base', None, B, 'almost black brick, damp'),
    ('brick_red_damp_mossy',     'acg', 'Bricks079', '2K', 'base', None, B, 'orange-red brick, mossy dirty joints'),
    ('brick_pink_weathered',     'acg', 'Bricks077', '2K', 'base', None, B, 'sun-bleached pinkish red, weathered'),
    ('brick_reclaimed_mixed',    'acg', 'Bricks042', '2K', 'base', None, B, 'reclaimed multi colour brick'),
    ('brick_cream_buff',         'acg', 'Bricks093', '2K', 'base', None, B, 'cream/buff brick'),
    ('brick_mottled_red',        'ph',  'brick_wall_005', '2K', 'base', None, B, 'mottled red/blue-black brick'),
    ('brick_dark_red_small',     'acg', 'Bricks003', '1K', 'base', None, B, 'dark red grimy small bricks'),
    ('brick_painted_white',      'acg', 'Bricks060', '1K', 'base', None, B, 'white painted brick'),
    # ---- render / walls (2K)
    ('pebbledash_grey',          'acg', 'Gravel004', '2K', 'base', None, None, 'mixed grey/white pebbles in cement: pebbledash'),
    ('pebbledash_pale',          'ph',  'pebble_cemented_floor', '2K', 'base', None, None, 'pale pebbledash'),
    ('roughcast_white',          'ph',  'white_stucco_02', '2K', 'base', None, None, 'white roughcast render'),
    ('roughcast_beige',          'acg', 'Concrete037', '2K', 'base', None, None, 'beige roughcast aggregate render'),
    ('render_cream_smooth',      'acg', 'Plaster002', '2K', 'base', None, None, 'cream smooth sand/cement render'),
    ('render_white_cracked',     'acg', 'PaintedPlaster017', '2K', 'base', None, None, 'white painted render with hairline cracks'),
    ('render_stained',           'acg', 'Plaster007', '2K', 'base', None, None, 'white render with damp and algae stains'),
    ('render_grey_stained',      'ph',  'grey_plaster_02', '2K', 'base', None, None, 'grey stained render'),
    ('render_mossy_damp',        'ph',  'worn_mossy_plasterwall', '2K', 'base', None, None, 'old render with moss and streaks'),
    ('render_beige',             'ph',  'beige_wall_001', '2K', 'base', None, None, 'plain beige render'),
    ('render_patched',           'acg', 'PaintedPlaster015', '2K', 'base', None, None, 'white render, paint flaking, patches'),
    ('stone_cladding_beige',     'acg', 'Bricks084', '2K', 'base', None, None, 'artificial stone cladding, sandy'),
    ('stone_cladding_olive',     'acg', 'Bricks100', '2K', 'base', None, None, 'stone cladding, weathered olive/buff'),
    # ---- roofs (2K)
    ('roof_conc_grey',           'acg', 'RoofingTiles015A', '2K', 'base', None, 0.343, 'grey concrete interlocking tile, clean'),
    ('roof_conc_grey_dirty',     'acg', 'RoofingTiles015B', '2K', 'var', None, 0.343, 'grey tile, dirty'),
    ('roof_conc_grey_moss',      'acg', 'RoofingTiles015C', '2K', 'var', None, 0.343, 'grey tile with moss and lichen'),
    ('roof_dark_moss',           'acg', 'RoofingTiles013C', '2K', 'var', None, 0.343, 'dark charcoal tile with lichen'),
    ('roof_clay_plain',          'acg', 'RoofingTiles011A', '2K', 'base', None, 0.343, 'terracotta tile, clean'),
    ('roof_clay_lichen',         'acg', 'RoofingTiles011C', '2K', 'var', None, 0.343, 'terracotta tile, lichen, chipped'),
    ('roof_interlock_brown',     'acg', 'RoofingTiles007', '2K', 'base', None, 0.343, 'brown-red interlocking tile, dirty'),
    ('roof_interlock_moss',      'acg', 'RoofingTiles008', '2K', 'var', None, 0.343, 'brown-red interlocking tile, moss streaks'),
    ('roof_interlock_grey',      'acg', 'RoofingTiles009', '2K', 'base', None, 0.343, 'dark grey interlocking tile with green algae'),
    ('roof_slate',               'acg', 'RoofingTiles003', '2K', 'base', None, 0.22, 'grey slate, weathered'),
    # ---- tarmac / road (2K)
    ('tarmac_fine',              'acg', 'Asphalt023S', '2K', 'base', 1.25, None, 'fine-grain grey tarmac, worn chippings'),
    ('tarmac_dark',              'acg', 'Asphalt025A', '2K', 'base', 2.0, None, 'dark matte tarmac'),
    ('tarmac_cracked_fine',      'acg', 'Asphalt026A', '2K', 'var', 2.0, None, 'tarmac with fine crazing'),
    ('tarmac_cracked_heavy',     'acg', 'Asphalt022', '2K', 'var', 1.85, None, 'alligator cracked old tarmac'),
    ('tarmac_cracked_b',         'acg', 'Asphalt027C', '2K', 'var', 2.0, None, 'cracked tarmac, darker'),
    ('tarmac_patch',             'acg', 'Asphalt019', '2K', 'var', 1.85, None, 'tarmac with a peeled/patched area'),
    ('tarmac_tarchip',           'ph',  'tarred_gravel', '2K', 'base', 2.0, None, 'tar and chip surface dressing'),
    ('road_plain_a',             'acg', 'Road013A', '2K', 'base', 7.5, None, 'large-scale road surface, soft blotches (7.5 m)'),
    ('road_plain_b',             'acg', 'Road015A', '2K', 'base', 7.5, None, 'large-scale road surface, soft blotches (7.5 m)'),
    ('road_trench_patches',      'acg', 'Road010C', '2K', 'var', 7.5, None, 'road with utility trench reinstatements and cracks'),
    ('road_patched_cracked',     'acg', 'Road012B', '2K', 'var', 7.5, None, 'road with cracks and worn patches'),
    ('road_leaf_litter',         'ph',  'flower_scattered_asphalt', '2K', 'var', 2.0, None, 'dark tarmac with scattered leaves'),
    # ---- paving (2K)
    ('slab_grey_dirty',          'acg', 'PavingStones112', '2K', 'base', None, None, 'dirty grey concrete flags'),
    ('slab_grey_green',          'acg', 'PavingStones111', '2K', 'base', None, None, 'grey-green weathered flags'),
    ('slab_grey_clean',          'acg', 'PavingStones028', '2K', 'base', None, None, 'blue-grey concrete flags, clean'),
    ('slab_dark',                'acg', 'PavingStones002', '1K', 'base', None, None, 'dark grey riven slabs'),
    ('block_grey_basket',        'acg', 'PavingStones081', '2K', 'base', None, None, 'grey block paving, basket weave'),
    ('block_grey_interlock',     'acg', 'PavingStones099', '2K', 'base', None, None, 'grey interlocking block paving'),
    ('block_mossy',              'acg', 'PavingStones108', '2K', 'var', None, None, 'block paving with moss in joints'),
    ('block_old_brick',          'acg', 'PavingStones124', '2K', 'base', None, None, 'old multi-colour brick paving, algae'),
    ('block_red',                'acg', 'PavingStones092', '2K', 'base', None, None, 'red/pink brick pavers'),
    ('block_charcoal',           'acg', 'PavingStones080', '2K', 'base', None, None, 'charcoal interlocking blocks'),
    ('herringbone_buff',         'acg', 'PavingStones137', '2K', 'base', None, None, 'buff herringbone garden paving'),
    ('herringbone_grey',         'acg', 'PavingStones110', '2K', 'base', None, None, 'grey herringbone block paving'),
    ('herringbone_red',          'acg', 'PavingStones118', '2K', 'base', None, None, 'red herringbone brick paving'),
    # ---- ground (1K)
    ('gravel_grey',              'acg', 'Gravel041', '1K', 'base', None, None, 'fine grey gravel drive'),
    ('gravel_pink',              'acg', 'Gravel038', '1K', 'base', None, None, 'pink/cream chippings drive'),
    ('gravel_dark',              'acg', 'Gravel040', '1K', 'base', None, None, 'dark grey gravel'),
    ('gravel_pebble',            'acg', 'Gravel026', '1K', 'base', None, None, 'mixed garden pebbles'),
    ('leaf_litter_a',            'acg', 'Ground041', '1K', 'base', None, None, 'soil with fallen autumn leaves'),
    ('leaf_litter_b',            'acg', 'Ground042', '1K', 'base', None, None, 'dark soil with leaf fragments'),
    ('leaf_litter_c',            'acg', 'ScatteredLeaves009', '1K', 'base', None, None, 'dense brown leaf litter'),
    ('leaf_litter_yellow',       'acg', 'ScatteredLeaves008', '1K', 'base', None, None, 'dense yellow leaf litter'),
    ('soil_dark',                'acg', 'Ground048', '1K', 'base', None, None, 'dark flowerbed soil/mulch'),
    ('soil_twigs',               'acg', 'Ground082S', '1K', 'base', None, None, 'soil with twigs and bark bits'),
    ('soil_purple',              'acg', 'Ground038', '1K', 'base', None, None, 'damp dark compost soil'),
    ('mud_dry',                  'acg', 'Ground076', '1K', 'base', None, None, 'dry orange-brown earth'),
    ('moss_ground',              'acg', 'Moss001', '1K', 'base', None, None, 'ground moss with debris'),
    ('moss_dense',               'acg', 'Moss003', '1K', 'base', None, None, 'dense bright moss'),
    ('grass_lawn_dark',          'acg', 'Grass001', '1K', 'base', None, None, 'dark mown lawn with leaves'),
    ('grass_lawn_olive',         'acg', 'Grass003', '1K', 'base', None, None, 'dark olive lawn'),
    ('grass_lawn_b',             'acg', 'Grass002', '1K', 'base', None, None, 'dark lawn variant'),
    ('grass_mossy',              'acg', 'Ground037', '1K', 'base', None, None, 'patchy mossy lawn'),
    # ---- wood / fences (1K)
    ('fence_larchlap_brown',     'acg', 'WoodSiding008', '1K', 'base', None, None, 'larch-lap fence panel, mid brown'),
    ('fence_larchlap_dark',      'acg', 'WoodSiding001', '1K', 'base', None, None, 'larch-lap / creosote dark brown'),
    ('fence_larchlap_grey',      'acg', 'WoodSiding011', '1K', 'base', None, None, 'larch-lap weathered grey'),
    ('fence_creosote',           'acg', 'Planks023A', '1K', 'base', None, None, 'creosoted weathered planks'),
    ('fence_grey_planks',        'acg', 'Planks027A', '1K', 'base', None, None, 'silver-grey weathered planks'),
    ('fence_green_mossy',        'acg', 'Planks038', '1K', 'var', None, None, 'planks with green algae'),
    ('wood_painted_white',       'acg', 'PaintedWood009C', '1K', 'base', None, None, 'white painted timber, scuffed'),
    ('wood_painted_cream',       'acg', 'PaintedWood006C', '1K', 'base', None, None, 'cream painted timber'),
    ('wood_painted_peeling',     'acg', 'Planks022', '1K', 'var', None, None, 'white paint peeling off boards'),
    ('door_navy_worn',           'acg', 'PaintedWood007A', '1K', 'base', None, None, 'navy painted door timber, scuffed'),
    ('door_green_worn',          'acg', 'PaintedWood009B', '1K', 'base', None, None, 'worn green painted timber'),
    # ---- metal (1K)
    ('metal_galvanised',         'acg', 'Metal041A', '1K', 'base', None, None, 'galvanised steel (dustbin)'),
    ('metal_galvanised_worn',    'acg', 'Metal020', '1K', 'var', None, None, 'worn galvanised with rust spots'),
    ('metal_galvanised_rust',    'acg', 'Metal041B', '1K', 'var', None, None, 'galvanised steel, rusty'),
    ('metal_rust',               'acg', 'Metal053C', '1K', 'base', None, None, 'rusted painted steel'),
    ('metal_garage_white',       'acg', 'CorrugatedSteel005', '1K', 'base', None, None, 'ribbed white steel (garage door)'),
    ('metal_garage_grime',       'acg', 'CorrugatedSteel003', '1K', 'var', None, None, 'ribbed white steel, dirty'),
    ('metal_dark_painted',       'acg', 'Metal038', '1K', 'base', None, None, 'dark grey painted steel (lamp column)'),
    ('metal_black_iron',         'acg', 'Metal046A', '1K', 'base', None, None, 'black cast iron (railings, bollards)'),
    # ---- concrete (1K)
    ('concrete_clean',           'acg', 'Concrete016', '1K', 'base', None, None, 'clean pale concrete, fine pits'),
    ('concrete_stained',         'acg', 'Concrete036', '1K', 'base', None, None, 'stained weathered concrete'),
    ('concrete_mossy',           'acg', 'Concrete005', '1K', 'var', None, None, 'concrete with green mould'),
    ('concrete_pocked',          'acg', 'Concrete014', '1K', 'base', None, None, 'grey concrete, air voids'),
    ('concrete_rough',           'acg', 'Concrete002', '1K', 'base', None, None, 'rough sandy concrete'),
    # ---- overlay sources (downloaded for processing in wx_overlays.py)
    ('src_leaves_alpha_a',       'acg', 'ScatteredLeaves001', '1K', 'decal', 1.2, None, 'orange/yellow leaves with opacity'),
    ('src_leaves_alpha_b',       'acg', 'ScatteredLeaves006', '1K', 'decal', 1.2, None, 'sparse leaves with opacity'),
    ('src_grunge_streaks',       'acg', 'SurfaceImperfections003', '1K', 'overlay', 1.0, None, 'rain streak grime'),
    ('src_grunge_blotch_a',      'acg', 'SurfaceImperfections014', '1K', 'overlay', 1.0, None, 'blotchy grunge'),
    ('src_grunge_blotch_b',      'acg', 'SurfaceImperfections016', '1K', 'overlay', 1.0, None, 'blotchy grunge'),
    ('src_grunge_stain',         'acg', 'SurfaceImperfections008', '1K', 'overlay', 1.0, None, 'stain grunge'),
]
NAMES = [s[0] for s in SPEC]


def get(url, tries=3):
    last = None
    for _ in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()
        except Exception as e:
            last = e
    raise last


def fetch_acg(aid, res):
    """-> dict of PIL images {color, nor, rough, ao, metal, opacity, disp}. Zip is stored in its own directory."""
    d = os.path.join(DL, 'acg', aid + '_' + res)
    zp = os.path.join(d, f'{aid}_{res}-JPG.zip')
    if not os.path.exists(zp):
        os.makedirs(d, exist_ok=True)
        open(zp, 'wb').write(get(f'https://ambientcg.com/get?file={aid}_{res}-JPG.zip'))
    z = zipfile.ZipFile(zp)
    keymap = {'_Color.jpg': 'color', '_NormalGL.jpg': 'nor', '_Roughness.jpg': 'rough', '_AmbientOcclusion.jpg': 'ao',
              '_Metalness.jpg': 'metal', '_Opacity.jpg': 'opacity', '_Displacement.jpg': 'disp'}
    out = {}
    for n in z.namelist():
        base = os.path.basename(n)
        for suf, key in keymap.items():
            if base.endswith(suf) and '/' not in n and '\\' not in n:
                out[key] = Image.open(io.BytesIO(z.read(n)))
                out[key].load()
    return out


def fetch_ph(pid, res):
    d = os.path.join(DL, 'ph', pid + '_' + res)
    os.makedirs(d, exist_ok=True)
    files = json.loads(get('https://api.polyhaven.com/files/' + pid))
    out = {}
    for key, mk in (('Diffuse', 'color'), ('nor_gl', 'nor'), ('arm', 'arm'), ('Rough', 'rough'), ('AO', 'ao'), ('Displacement', 'disp')):
        if key not in files:
            continue
        rr = files[key].get(res.lower()) or files[key].get('1k')
        fmt = rr.get('jpg') or rr.get('png')
        ext = 'jpg' if 'jpg' in rr else 'png'
        p = os.path.join(d, f'{pid}_{mk}.{ext}')
        if not os.path.exists(p):
            open(p, 'wb').write(get(fmt['url']))
        im = Image.open(p)
        im.load()
        out[mk] = im
    if 'arm' in out:      # R=AO G=rough B=metal
        a = np.asarray(out['arm'].convert('RGB'))
        out['ao'] = Image.fromarray(a[..., 0])
        out['rough'] = Image.fromarray(a[..., 1])
        out['metal'] = Image.fromarray(a[..., 2])
    return out


def lum(img):
    a = np.asarray(img.convert('RGB'), dtype=np.float32) / 255.0
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def seam(img):
    L = lum(img)
    inner_x = np.abs(np.diff(L, axis=1)).mean() + 1e-6
    inner_y = np.abs(np.diff(L, axis=0)).mean() + 1e-6
    return float(np.abs(L[:, 0] - L[:, -1]).mean() / inner_x), float(np.abs(L[0, :] - L[-1, :]).mean() / inner_y)


def period(prof, minlag=6, maxfrac=0.5):
    """Dominant period (in samples) of a 1D periodic profile via circular autocorrelation."""
    p = prof - prof.mean()
    f = np.fft.rfft(p)
    ac = np.fft.irfft(f * np.conj(f), n=len(p))
    ac /= ac[0] + 1e-9
    hi = int(len(p) * maxfrac)
    seg = ac[minlag:hi]
    # first local maximum above 0.15 after the first zero crossing region
    best = None
    for i in range(1, len(seg) - 1):
        if seg[i] > seg[i - 1] and seg[i] >= seg[i + 1] and seg[i] > 0.12:
            best = i + minlag
            break
    return best


def estimate_tile(color, course):
    """tile metres = whole number of courses per tile * course height. Course rows are horizontal bands -> profile along y."""
    L = lum(color)
    L = L - L.mean()
    prof = np.abs(L - np.roll(L, 1, axis=0)).mean(axis=1)      # horizontal-edge energy per row
    h = L.shape[0]
    pr = period(prof)
    if not pr:
        return None, None
    n = max(1, round(h / pr))
    return n * course, h / n


def to_png(arr_or_img, path):
    im = arr_or_img if isinstance(arr_or_img, Image.Image) else Image.fromarray(arr_or_img)
    im.save(path, optimize=False, compress_level=3)


def gray(im, size, default):
    if im is None:
        return np.full((size[1], size[0]), default, np.uint8)
    return np.asarray(im.convert('L').resize(size, Image.BILINEAR), dtype=np.uint8)


def build(spec, report):
    name, src, sid, res, kind, tile, course, note = spec
    maps = fetch_acg(sid, res) if src == 'acg' else fetch_ph(sid, res)
    if 'color' not in maps:
        raise RuntimeError('no colour map for ' + sid)
    color = maps['color'].convert('RGB')
    w, h = color.size
    # source textures from some sets are not square: keep as is, Unity handles NPOT with compression
    out = os.path.join(ROOT, 'Incoming', 'wx', 'src', name) if name.startswith('src_') else os.path.join(TEX, 'wx_' + name)
    os.makedirs(out, exist_ok=True)
    pre = os.path.join(out, 'wx_' + name)
    if kind == 'decal' and 'opacity' in maps:
        a = gray(maps['opacity'], (w, h), 255)
        rgba = np.dstack([np.asarray(color), a])
        to_png(Image.fromarray(rgba, 'RGBA'), pre + '_diff.png')
    else:
        to_png(color, pre + '_diff.png')
    if 'nor' in maps:
        to_png(maps['nor'].convert('RGB').resize((w, h), Image.BILINEAR), pre + '_nor.png')
    rough = gray(maps.get('rough'), (w, h), 170)
    ao = gray(maps.get('ao'), (w, h), 255)
    metal = gray(maps.get('metal'), (w, h), 0)
    mask = np.dstack([metal, ao, np.zeros_like(ao), 255 - rough])
    to_png(Image.fromarray(mask, 'RGBA'), pre + '_mask.png')
    sx, sy = seam(color)
    est, px = (estimate_tile(color, course) if course else (None, None))
    mean = np.asarray(color.resize((64, 64)), dtype=np.float32).reshape(-1, 3).mean(axis=0) / 255.0
    report[name] = {'src': src, 'id': sid, 'res': f'{w}x{h}', 'kind': kind, 'seam_x': round(sx, 2), 'seam_y': round(sy, 2),
                    'tile_m': tile if tile else (round(est, 3) if est else None), 'est_from_courses': round(est, 3) if est else None,
                    'px_per_course': round(px, 1) if px else None, 'mean_rgb': [round(float(x), 3) for x in mean], 'note': note,
                    'role': 'overlay' if kind == 'overlay' else kind}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'list'
    if cmd == 'list':
        for s in SPEC:
            print(s[0], s[1], s[2], s[3])
        return
    want = set(sys.argv[2:])
    report = json.load(open(REPORT)) if os.path.exists(REPORT) else {}
    todo = [s for s in SPEC if (not want or s[0] in want) and (want or s[0] not in report)]
    for s in todo:
        try:
            build(s, report)
            print('ok', s[0], report[s[0]]['res'], 'seam', report[s[0]]['seam_x'], report[s[0]]['seam_y'], 'tile', report[s[0]]['tile_m'], flush=True)
        except Exception as e:
            print('FAILED', s[0], s[2], e, file=sys.stderr, flush=True)
        json.dump(report, open(REPORT, 'w'), indent=1)


if __name__ == '__main__':
    main()
