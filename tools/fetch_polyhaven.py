"""Download CC0 Poly Haven textures/HDRIs into Assets/Art. Run: python tools/fetch_polyhaven.py
Skips files that already exist. License: CC0 (https://polyhaven.com/license)."""
import json, os, sys, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Assets', 'Art')
UA = {'User-Agent': 'hogwarts-fan-project-fetch'}
RES = '2k'

TEXTURES = [
    'red_brick_03', 'roof_slates_03', 'worn_asphalt', 'concrete_pavement', 'leafy_grass',
    'white_plaster_02', 'plastered_wall_02', 'wood_planks_dirt', 'cobblestone_floor_01',
    'old_stone_wall', 'asphalt_04', 'bark_brown_01', 'wood_planks_grey', 'yellow_brick', 'brown_brick_02', 'red_bricks_04', 'grey_plaster_03', 'clay_roof_tiles_03', 'roof_tiles_14', 'medieval_red_brick', 'grey_roof_tiles', 'painted_worn_brick',
]
HDRIS = ['kloofendal_overcast_puresky']
# Poly Haven map key -> our file suffix
MAPS = {'Diffuse': 'diff', 'nor_gl': 'nor', 'arm': 'arm', 'Rough': 'rough'}


def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA)))


def save(url, path):
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r, open(path, 'wb') as f:
        f.write(r.read())
    print('  got', os.path.relpath(path, ROOT))


def texture(tid):
    files = get('https://api.polyhaven.com/files/' + tid)
    have_arm = 'arm' in files
    for key, suffix in MAPS.items():
        if key not in files or (key == 'Rough' and have_arm):
            continue
        res = files[key].get(RES) or files[key].get('1k')
        if not res:
            continue
        fmt = res.get('jpg') or res.get('png')
        ext = 'jpg' if 'jpg' in res else 'png'
        save(fmt['url'], os.path.join(ROOT, 'Textures', tid, f'{tid}_{suffix}.{ext}'))


def hdri(hid):
    files = get('https://api.polyhaven.com/files/' + hid)
    res = files['hdri'].get(RES) or files['hdri']['1k']
    fmt = res.get('hdr') or res.get('exr')
    ext = 'hdr' if 'hdr' in res else 'exr'
    save(fmt['url'], os.path.join(ROOT, '..', 'Resources', 'Sky', f'{hid}.{ext}'))


if __name__ == '__main__':
    for t in TEXTURES:
        print(t)
        try:
            texture(t)
        except Exception as e:
            print('  FAILED', t, e, file=sys.stderr)
    for h in HDRIS:
        print(h)
        try:
            hdri(h)
        except Exception as e:
            print('  FAILED', h, e, file=sys.stderr)
