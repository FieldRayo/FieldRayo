"""Offline only: python scripts/portrait.py <local portrait.png> (requires Pillow)."""
from collections import defaultdict
from itertools import product
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from art import palette, rect, reveal, svg, text

# Left offset, outer contour, counter. Coordinates are in portrait pixels.
BOLT_OFFSET = 63
GLYPHS = (
    (0, [(0,0),(23,0),(29,6),(29,16),(23,22),(21,22),(30,34),(20,34),
         (11,22),(8,22),(8,34),(0,34)], [(8,7),(19,7),(21,9),(21,13),(19,15),(8,15)]),
    (34, [(0,34),(10,0),(22,0),(32,34),(23,34),(21,27),(10,27),(8,34)],
     [(12,20),(16,7),(19,20)]),
    (BOLT_OFFSET, [(0,0),(10,0),(16,12),(23,0),(33,0),(20,18),(26,18),(9,38),
          (14,23),(8,23),(12,19)], None),
    (96, [(0,6),(6,0),(24,0),(30,6),(30,28),(24,34),(6,34),(0,28)],
     [(8,9),(10,7),(20,7),(22,9),(22,25),(20,27),(10,27),(8,25)]),
)


def pixel(x, y):
    return f'M{x*4} {y*4}h3.55v3.55h-3.55z'


def portrait(image, dark):
    colors = (('#420f19', '#70121f', '#a91622', '#d61d2c', '#ff3841', '#ff7167', '#ffb097')
              if dark else ('#510917', '#761224', '#a61327', '#c71c33', '#df3746', '#f4675b', '#ffa990'))
    # Batch pixels by shade and frame instead of animating thousands of DOM nodes.
    paths = defaultdict(list)
    rng = Random(11)
    # Close small holes in dark hair that would otherwise expose a white background.
    if not dark:
        silhouette = image.convert('L').filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
    for y, x in product(range(image.height), range(image.width)):
        r, g, b = image.getpixel((x, y))
        brightness = (r * 2 + g + b) // 4
        if brightness < 19 and (dark or silhouette.getpixel((x, y)) < 22):
            continue
        shade = max(0, min(6, (brightness - 19) // 30))
        frame = rng.randrange(10) + x // 12
        paths[frame, shade].append(pixel(x, y))
    return ''.join(reveal(f'<path fill="{colors[shade]}" d="{"".join(path)}"/>', frame * .075)
                   for (frame, shade), path in paths.items())


def current(rows):
    # Start the next pass 2.5 seconds after the last row has faded.
    travel_step = .028
    fade = .54
    period = max(rows) * travel_step + fade + 2.5
    progress = 100 * fade / period
    style = f'''<style>
@media (prefers-reduced-motion:no-preference){{
  .current{{animation:discharge {period:.3f}s ease-out infinite}}
  @keyframes discharge{{
    0%{{opacity:0;fill:#ff6926}}
    {progress*.14:.6f}%{{opacity:1;fill:#fffdeb}}
    {progress*.32:.6f}%{{opacity:1;fill:#ffd068}}
    {progress*.65:.6f}%{{opacity:.65;fill:#ff5722}}
    {progress:.6f}%,100%{{opacity:0;fill:#ff414b}}
  }}
}}
</style>'''
    return style + ''.join(
        f'<path class="current" opacity="0" style="animation-delay:{2.55 + row*travel_step:.3f}s" '
        f'd="{"".join(cells)}"/>' for row, cells in rows.items())


def wordmark(dark):
    paths = defaultdict(list)
    bolt = defaultdict(list)
    rng = Random(54)
    for offset, outline, counter in GLYPHS:
        mask = Image.new('1', (40, 40))
        draw = ImageDraw.Draw(mask)
        draw.polygon(outline, fill=1)
        if counter:
            draw.polygon(counter, fill=0)
        for x, y in product(range(40), repeat=2):
            if not mask.getpixel((x, y)):
                continue
            column = offset + x + round((34 - y) * .2)
            shade = rng.randrange(-9, 10)
            frame = column // 12 + shade % 4
            cell = pixel(85 + column, 11 + y)
            paths[frame, shade].append(cell)
            if offset == BOLT_OFFSET:
                # Stagger neighboring pixels slightly to break up the leading edge.
                bolt[y + x % 3].append(cell)

    # A shared vertical gradient keeps the shading continuous across all four letters.
    gradients = []
    for shade in range(-9, 10):
        top = (min(255, 255 + shade), 82 + shade, 79 + shade) if dark else (223 + shade, 48 + shade, 55 + shade)
        bottom = (221 + shade, 22 + shade, 39 + shade) if dark else (162 + shade, 16 + shade, 35 + shade)
        gradients.append(f'<linearGradient id="red{shade}" gradientUnits="userSpaceOnUse" '
                         f'x1="0" x2="0" y1="44" y2="184"><stop stop-color="rgb{top}"/>'
                         f'<stop offset="1" stop-color="rgb{bottom}"/></linearGradient>')
    letters = ''.join(reveal(f'<path fill="url(#red{shade})" d="{"".join(path)}"/>', .45 + frame * .1)
                      for (frame, shade), path in paths.items())
    return '<defs>' + ''.join(gradients) + '</defs>' + letters + current(bolt)


def hero(image, dark):
    bg, fg, muted, red, _ = palette(dark)
    caption = (text(340, 224, 'Systems & AI Infrastructure Developer', 21, fg, True)
               + rect(341, 247, 8, 8, red) + text(362, 257, 'Guadalajara, México', 18, muted))
    body = rect(0, 0, 900, 300, bg) + portrait(image, dark) + wordmark(dark)
    return svg(900, 300, body + reveal(caption, 1.7), 'Jesus Emir Ayala Rayo · Systems & AI Infrastructure')


if __name__ == '__main__':
    with Image.open(sys.argv[1]) as source:
        pixels = ImageOps.fit(source.convert('RGB'), (75, 75), centering=(.5, .04))
    for theme in ('dark', 'light'):
        directory = Path('assets') / theme
        directory.mkdir(parents=True, exist_ok=True)
        (directory / 'rayo-current.svg').write_text(hero(pixels, theme == 'dark'), encoding='utf-8')
