"""Render the stack from a local subset of Iconify SVGs, normalized to 128×128.

Sources: https://github.com/devicons/devicon via @iconify-json/devicon 1.2.93
(MIT), except bash-icon, fastapi-icon, linux-tux and docker-icon from
https://github.com/gilbarbara/logos via @iconify-json/logos 1.2.21 (CC0).
Gradient IDs are namespaced; Rust inherits the theme's foreground color.
"""
import json
from pathlib import Path

from art import heading, palette, reveal, svg, text


ICONS = json.loads(Path(__file__).with_name('stack-icons.json').read_text(encoding='utf-8'))
DEVICON_LICENSE = '''<!-- Devicon: The MIT License (MIT)
Copyright (c) 2015 konpa

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
-->
'''


def stack(dark: bool, columns=8) -> str:
    _, fg, _, _, _ = palette(dark)
    title = heading('stack', f'ls ~/stack | wc -l   {len(ICONS)}', dark)
    parts = [DEVICON_LICENSE, f'<g xml:space="preserve">{title}</g>']
    size = 44
    for index, (name, icon) in enumerate(ICONS.items()):
        row, column = divmod(index, columns)
        x, y = 65 + column * 110, 54 + row * 96
        logo = (f'<g color="{fg}" transform="translate({x - size // 2} {y}) '
                f'scale({size / 128})">{icon}</g>')
        label = text(x, y + size + 24, name, 15, fg, anchor='middle')
        parts.append(reveal(logo + label, index * 0.12))
    return svg(20 + columns*110, 48 + 96*(len(ICONS)//columns), '\n'.join(parts), 'Tech stack: ' + ', '.join(ICONS))
