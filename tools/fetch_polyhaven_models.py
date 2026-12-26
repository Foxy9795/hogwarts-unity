"""Download CC0 Poly Haven glTF models (1k textures) into Incoming/ph_models/<id>/. Run: python tools/fetch_polyhaven_models.py id [id...]"""
import json, os, sys, urllib.request
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Incoming', 'ph_models')
UA = {'User-Agent': 'hogwarts-fan-project-fetch'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()
for mid in sys.argv[1:]:
    out = os.path.join(ROOT, mid)
    if os.path.exists(os.path.join(out, mid + '_1k.gltf')):
        continue
    f = json.loads(get('https://api.polyhaven.com/files/' + mid))
    g = f['gltf']['1k']['gltf']
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, os.path.basename(g['url'])), 'wb').write(get(g['url']))
    for rel, inc in g.get('include', {}).items():
        p = os.path.join(out, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(get(inc['url']))
    print('got', mid, round(sum(os.path.getsize(os.path.join(d, x)) for d, _, fs in os.walk(out) for x in fs) / 1e6, 1), 'MB')
