"""Dump the ambientCG material catalogue and the Poly Haven texture + model catalogues to Incoming/wx/catalog_*.json.
Run: python tools/wx_catalog.py   (public APIs, no login).  Then browse with the filters in tools/wx_browse.py."""
import json, os, urllib.request

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Incoming', 'wx')
UA = {'User-Agent': 'hogwarts-fan-project-fetch'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def ambient():
    items, off = [], 0
    while True:
        d = json.loads(get(f'https://ambientcg.com/api/v2/full_json?type=Material&limit=100&offset={off}&include=tagData,dimensions'))
        found = d['foundAssets']
        for a in found:
            items.append({'id': a['assetId'], 'cat': a.get('displayCategory'), 'tags': a.get('tags'), 'dim': [a.get('dimensionX'), a.get('dimensionY')], 'name': a.get('displayName'), 'dl': a.get('downloadCount')})
        off += 100
        if off >= d['numberOfResults'] or not found:
            break
    json.dump(items, open(os.path.join(OUT, 'catalog_ambientcg.json'), 'w'), indent=0)
    print('ambientcg', len(items))


def ph():
    for t in ('textures', 'models'):
        d = json.loads(get(f'https://api.polyhaven.com/assets?t={t}'))
        json.dump(d, open(os.path.join(OUT, f'catalog_polyhaven_{t}.json'), 'w'), indent=0)
        print('polyhaven', t, len(d))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    ambient()
    ph()
