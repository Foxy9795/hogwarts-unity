"""Download CC0 ambientCG materials (2K JPG) into Assets/Art/Textures/<id lowercase>/ as <id>_diff / _nor / _mask.
Mask = R metallic, G ambient occlusion, A smoothness (URP Lit layout).  Run: python tools/fetch_ambientcg.py [extra ids...]
Licence: CC0 (https://docs.ambientcg.com/license/)."""
import io, json, os, sys, urllib.request, zipfile
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Assets', 'Art', 'Textures')
UA = {'User-Agent': 'hogwarts-fan-project-fetch'}
IDS = ['Grass005', 'Grass004', 'Bricks097', 'Bricks085', 'Bricks092', 'Bricks059', 'Bricks075A', 'Asphalt031', 'Road007']


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def roof_ids():
    d = json.loads(get('https://ambientcg.com/api/v2/full_json?type=Material&q=roof&limit=30&sort=Popular'))
    return [a['assetId'] for a in d['foundAssets'] if 'roof' in a['assetId'].lower()][:4]


def fetch(aid):
    out = os.path.join(ROOT, aid.lower())
    if os.path.exists(os.path.join(out, aid.lower() + '_diff.jpg')):
        return
    os.makedirs(out, exist_ok=True)
    z = zipfile.ZipFile(io.BytesIO(get(f'https://ambientcg.com/get?file={aid}_2K-JPG.zip')))
    names = {n.split('_')[-1].lower(): n for n in z.namelist() if n.lower().endswith(('.jpg', '.png'))}
    def read(key):
        for k, n in names.items():
            if k.startswith(key):
                return Image.open(io.BytesIO(z.read(n)))
        return None
    color, nor = read('color'), read('normalgl')
    rough, ao, metal = read('roughness'), read('ambientocclusion'), read('metalness')
    base = aid.lower()
    color.convert('RGB').save(os.path.join(out, f'{base}_diff.jpg'), quality=92)
    if nor is not None:
        nor.convert('RGB').save(os.path.join(out, f'{base}_nor.jpg'), quality=92)
    h, w = color.size[1], color.size[0]
    g = lambda im, default: np.asarray(im.convert('L').resize((w, h)), dtype=np.uint8) if im is not None else np.full((h, w), default, np.uint8)
    mask = np.stack([g(metal, 0), g(ao, 255), np.zeros((h, w), np.uint8), 255 - g(rough, 140)], axis=-1)
    Image.fromarray(mask, 'RGBA').save(os.path.join(out, f'{base}_mask.png'))
    print('got', aid)


if __name__ == '__main__':
    ids = IDS + roof_ids() + sys.argv[1:]
    for a in dict.fromkeys(ids):
        try:
            fetch(a)
        except Exception as e:
            print('FAILED', a, e, file=sys.stderr)
    print('roof candidates:', roof_ids())
