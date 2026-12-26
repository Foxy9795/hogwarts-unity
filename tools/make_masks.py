"""Pack Poly Haven ARM (AO/Rough/Metal) maps into Unity URP 'mask' maps: R=metallic, G=AO, A=smoothness.
URP Lit reads metallic (R) + smoothness (A) from the metallic map and occlusion from the G channel of the occlusion map,
so one packed texture serves both slots. Run: python tools/make_masks.py"""
import glob, os
import numpy as np
from PIL import Image

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Assets', 'Art', 'Textures')
for arm in glob.glob(os.path.join(root, '*', '*_arm.*')):
    out = arm.rsplit('_arm.', 1)[0] + '_mask.png'
    if os.path.exists(out):
        continue
    a = np.asarray(Image.open(arm).convert('RGB'))
    ao, rough, metal = a[..., 0], a[..., 1], a[..., 2]
    mask = np.stack([metal, ao, np.zeros_like(ao), 255 - rough], axis=-1).astype(np.uint8)
    Image.fromarray(mask, 'RGBA').save(out)
    print('mask', os.path.relpath(out, root))
