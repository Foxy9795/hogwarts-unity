"""Download Poly Haven HDRIs (CC0, direct download, no login) into fresh per-asset directories.

Usage:  python tools/sky_fetch.py <res> <outroot> id1 id2 ...
Each asset goes to <outroot>/<id>_<res>/<id>_<res>.hdr in its own NEW directory (never reused). md5 is verified against
https://api.polyhaven.com/files/<id>. Files are treated as untrusted data: nothing here executes them.
"""
import hashlib
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "hogwarts-fan-project-asset-eval/1.0"}


def api(path):
    req = urllib.request.Request("https://api.polyhaven.com" + path, headers=UA)
    return json.load(urllib.request.urlopen(req, timeout=60))


def fetch(args):
    aid, res, root, fmt = args
    d = os.path.join(root, "%s_%s" % (aid, res))
    if os.path.exists(d) and os.listdir(d):
        return aid, "exists", d
    try:
        info = api("/files/" + aid)["hdri"][res][fmt]
    except Exception as e:  # noqa: BLE001
        return aid, "no-%s-%s (%s)" % (res, fmt, e), d
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, "%s_%s.%s" % (aid, res, fmt))
    req = urllib.request.Request(info["url"], headers=UA)
    h = hashlib.md5()
    with urllib.request.urlopen(req, timeout=300) as r, open(out, "wb") as f:
        while True:
            b = r.read(1 << 16)
            if not b:
                break
            h.update(b)
            f.write(b)
    ok = h.hexdigest() == info["md5"]
    return aid, ("ok %d bytes" % os.path.getsize(out)) if ok else "MD5 MISMATCH", d


if __name__ == "__main__":
    res, root = sys.argv[1], sys.argv[2]
    ids = sys.argv[3:]
    fmt = "hdr"
    os.makedirs(root, exist_ok=True)
    with ThreadPoolExecutor(4) as ex:
        for aid, status, d in ex.map(fetch, [(i, res, root, fmt) for i in ids]):
            print(aid, status)
