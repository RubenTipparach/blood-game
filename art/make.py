"""Draw every sprite and tile into web/art/. Needs numpy and Pillow: python3 art/make.py"""
import json
from pathlib import Path
import actors
import things
import world
from px import Atlas

out = Path(__file__).resolve().parent.parent / 'web' / 'art'
out.mkdir(parents=True, exist_ok=True)
atlas = Atlas()
actors.add(atlas)
world.add(atlas)
things.add(atlas)
sheet, index = atlas.pack()
sheet.save(out / 'sprites.png', optimize=True)
(out / 'sprites.json').write_text(json.dumps(index, separators=(',', ':'), sort_keys=True) + '\n')
print(f'{len(index)} sprites, {sheet.width}x{sheet.height}')
