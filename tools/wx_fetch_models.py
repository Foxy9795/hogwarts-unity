"""Download CC0 Poly Haven glTF models into Incoming/wx/ph_models/<id>/ (each in its own new directory, never executed).
    python -I tools/wx_fetch_models.py [--res 2k] id [id ...]"""
import json, os, sys, urllib.request
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Incoming', 'wx', 'ph_models')
UA = {'User-Agent': 'hogwarts-fan-project-fetch'}


def get(u):
    last = None
    for _ in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read()
        except Exception as e:
            last = e
    raise last


args = sys.argv[1:]
res = '1k'
if '--res' in args:
    i = args.index('--res')
    res = args[i + 1]
    del args[i:i + 2]
for mid in args:
    out = os.path.join(ROOT, mid)
    f = json.loads(get('https://api.polyhaven.com/files/' + mid))
    if 'gltf' not in f:
        print('no gltf for', mid)
        continue
    g = (f['gltf'].get(res) or f['gltf']['1k'])['gltf']
    if os.path.exists(os.path.join(out, os.path.basename(g['url']))):
        continue
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, os.path.basename(g['url'])), 'wb').write(get(g['url']))
    for rel, inc in g.get('include', {}).items():
        p = os.path.join(out, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(get(inc['url']))
    print('got', mid, round(sum(os.path.getsize(os.path.join(d, x)) for d, _, fs in os.walk(out) for x in fs) / 1e6, 1), 'MB', flush=True)
