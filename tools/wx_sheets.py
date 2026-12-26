"""Build labelled contact sheets of texture thumbnails so candidates can be judged by eye.
python -I tools/wx_sheets.py <sheet_name> acg:Bricks097,acg:Asphalt031,ph:red_brick_03 ...   (ids separated by commas or spaces)
Thumbnails are cached in Incoming/wx/thumbs/, sheets are written to Incoming/wx/sheets/<sheet_name>_<n>.jpg"""
import io, json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Incoming', 'wx')
UA = {'User-Agent': 'hogwarts-fan-project-fetch'}
TH = int(os.environ.get('WX_TH', 256))
COLS, ROWS = int(os.environ.get('WX_COLS', 5)), int(os.environ.get('WX_ROWS', 4))


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def thumb(src, tid):
    d = os.path.join(ROOT, 'thumbs', src)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, tid + '.jpg')
    if not os.path.exists(p):
        if src == 'acg':
            url = f'https://acg-media.struffelproductions.com/file/ambientCG-Web/media/thumbnail/256-JPG-242424/{tid}.jpg'
        else:
            url = f'https://cdn.polyhaven.com/asset_img/thumbs/{tid}.png?width=256&height=256&format=jpg'
        open(p, 'wb').write(get(url))
    return p


def main():
    name = sys.argv[1]
    ids = [x for a in sys.argv[2:] for x in a.replace(',', ' ').split()]
    items = []
    for x in ids:
        src, tid = x.split(':', 1)
        items.append((src, tid))

    def load(it):
        try:
            return Image.open(thumb(*it)).convert('RGB').resize((TH, TH))
        except Exception as e:
            print('thumb failed', it, e)
            return Image.new('RGB', (TH, TH), (60, 0, 0))

    with ThreadPoolExecutor(8) as ex:
        imgs = list(ex.map(load, items))
    os.makedirs(os.path.join(ROOT, 'sheets'), exist_ok=True)
    per = COLS * ROWS
    for n in range(0, len(items), per):
        sheet = Image.new('RGB', (COLS * TH, ROWS * (TH + 14)), (20, 20, 20))
        dr = ImageDraw.Draw(sheet)
        for i, (it, im) in enumerate(zip(items[n:n + per], imgs[n:n + per])):
            x, y = (i % COLS) * TH, (i // COLS) * (TH + 14)
            sheet.paste(im, (x, y + 14))
            dr.text((x + 3, y + 1), it[1], fill=(255, 255, 0))
        out = os.path.join(ROOT, 'sheets', f'{name}_{n // per}.jpg')
        sheet.save(out, quality=88)
        print(out)


if __name__ == '__main__':
    main()
