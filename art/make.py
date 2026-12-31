"""Paint the games' sprites into web/*/art/. Needs numpy, scipy and Pillow: python3 art/make.py [evensong] [gravetide]"""
import json
import sys
from pathlib import Path
from px import Atlas

web = Path(__file__).resolve().parent.parent / 'web'


def save(game, file, sheet, index):
    out = web / game / 'art'
    out.mkdir(parents=True, exist_ok=True)
    sheet.save(out / f'{file}.png', optimize=True)
    (out / f'{file}.json').write_text(json.dumps(index, separators=(',', ':'), sort_keys=True) + '\n')
    print(f'{game}/{file}: {len(index)} sprites, {sheet.width}x{sheet.height}')


def evensong():
    import actors, things, world
    atlas = Atlas(1024)
    for part in (actors, world, things):
        part.add(atlas)
    save('evensong', 'sprites', *atlas.pack())


def gravetide():
    import realm, soldiers
    # The battlefield is drawn by the GPU, which needs clear pixels between frames.
    field = Atlas(2048, 2)
    soldiers.add(field, 'map')
    realm.add(field)
    save('gravetide', 'sprites', *field.pack())
    # Battle scenes use the same dolls painted larger, from a sheet of their own.
    duel = Atlas(2048)
    soldiers.add(duel, 'duel')
    realm.add_backdrops(duel)
    save('gravetide', 'duel', *duel.pack_tight())


if __name__ == '__main__':
    for game in sys.argv[1:] or ('evensong', 'gravetide'):
        {'evensong': evensong, 'gravetide': gravetide}[game]()
