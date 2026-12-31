"""Lay named sprites out large, for looking at. preview.py OUT.png SCALE NAME..."""
import json, sys
from PIL import Image
out, scale, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
sheet, index = Image.open('web/art/sprites.png').convert('RGBA'), json.load(open('web/art/sprites.json'))
rows = [index[n] for n in names]
im = Image.new('RGBA', (max(r['w'] * len(r['at']) for r in rows), sum(r['h'] for r in rows)), '#26343a')
y = 0
for n, r in zip(names, rows):
    if n.endswith('_r'):
        im.paste('#1c080b', (0, y, im.width, y + r['h']))
    for i, (sx, sy) in enumerate(r['at']):
        f = sheet.crop((sx, sy, sx + r['w'], sy + r['h']))
        im.alpha_composite(f, (i * r['w'], y))
    y += r['h']
im.resize((im.width * scale, im.height * scale), 0).convert('RGB').save(out)
