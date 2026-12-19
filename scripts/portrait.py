"""Offline only: python scripts/portrait.py <local portrait.png> (requires Pillow)."""
from collections import defaultdict
from itertools import pairwise, product
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageOps

from art import palette, rect, reveal, svg, text

GLYPHS = (
    ('11110', '10001', '10001', '11110', '10100', '10010', '10001'),
    ('01110', '10001', '10001', '11111', '10001', '10001', '10001'),
    ('10001', '10001', '01010', '00100', '00100', '00100', '00100'),
    ('01110', '10001', '10001', '10001', '10001', '10001', '01110'),
)


def portrait(image, dark):
    colors = (('#420f19', '#70121f', '#a91622', '#d61d2c', '#ff3841', '#ff7167', '#ffb097')
              if dark else ('#510917', '#761224', '#a61327', '#c71c33', '#df3746', '#f4675b', '#ffa990'))
    # Batch pixels by shade and frame instead of animating thousands of DOM nodes.
    paths = defaultdict(list)
    rng = Random(11)
    # Close small holes in dark hair that would otherwise expose a white background.
    from PIL import ImageFilter
    if not dark:
        silhouette = image.convert('L').filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
    for y, x in product(range(image.height), range(image.width)):
        r, g, b = image.getpixel((x, y))
        brightness = (r * 2 + g + b) // 4
        if brightness < 19 and (dark or silhouette.getpixel((x, y)) < 22):
            continue
        shade = max(0, min(6, (brightness - 19) // 30))
        frame = rng.randrange(10) + x // 12
        paths[frame, shade].append(f'M{x*4} {y*4}h3.55v3.55h-3.55z')
    return ''.join(reveal(f'<path fill="{colors[shade]}" d="{"".join(path)}"/>', frame * .075)
                   for (frame, shade), path in paths.items())


def network(dark):
    _, _, _, red, _ = palette(dark)
    layers = [[(x, 146 + (i - (count - 1) / 2) * gap) for i in range(count)]
              for x, count, gap in [(224, 3, 43), (270, 6, 41), (325, 4, 49), (377, 2, 92)]]
    edges = ''.join(f'M{x} {y}L{u} {v}' for left, right in pairwise(layers)
                    for (x, y), (u, v) in product(left, right))
    pulse = 'M224 146L270 84.5L325 170.5L377 100'
    nodes = ''.join(rect(x-3, y-3, 6, 6, red) for layer in layers for x, y in layer)
    return (f'<path d="{edges}" stroke="{red}" opacity=".28" fill="none"/>'
            f'<path class="signal" d="{pulse}" stroke="{red}" stroke-width="2" fill="none"/>'
            + reveal(nodes, .6))


def hero(image, dark):
    _, fg, muted, red, _ = palette(dark)
    rng = Random(17)
    shades = (red, '#ed2838', '#db1b30')
    letters = ''.join(
        reveal(rect(396 + (6*i+x)*21, 44+y*21, 19, 19, rng.choice(shades)), .45 + rng.random()*1.4)
        for i, letter in enumerate(GLYPHS) for y, row in enumerate(letter)
        for x, bit in enumerate(row) if bit == '1')
    caption = (text(396, 224, 'Systems & AI Infrastructure Developer', 20, fg, True)
               + rect(397, 247, 8, 8, red) + text(417, 257, 'Guadalajara, México', 16, muted))
    return svg(900, 300, rect(0, 0, 900, 300, palette(dark)[0]) + portrait(image, dark) + network(dark) + letters + reveal(caption, 1.9),
               'Jesus Emir Ayala Rayo · Systems & AI Infrastructure')


if __name__ == '__main__':
    with Image.open(sys.argv[1]) as source:
        pixels = ImageOps.fit(source.convert('RGB'), (75, 75), centering=(.5, .04))
    for theme in ('dark', 'light'):
        directory = Path('assets') / theme
        directory.mkdir(parents=True, exist_ok=True)
        (directory / 'hero.svg').write_text(hero(pixels, theme == 'dark'), encoding='utf-8')
