"""Shared SVG primitives. Without animation support the completed frame stays visible."""
from html import escape


def palette(dark):
    if dark:
        return '#0d1117', '#f0f6fc', '#a7b2bf', '#ff414b', '#30363d'
    return '#ffffff', '#171d24', '#536171', '#c2182b', '#d1d9e0'


def reveal(body, delay):
    # Leave the final frame to the SVG itself, including when motion is disabled.
    return f'<g class="intro" style="animation-delay:{.25 + delay:.2f}s">{body}</g>'


def svg(width, height, body, title):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<title>{escape(title)}</title>
<style>
text{{font-family:ui-monospace,'SFMono-Regular',Consolas,'Liberation Mono',monospace}}
@media (prefers-reduced-motion:no-preference){{
.intro{{animation:enter .6s ease-out 1 backwards}}
@keyframes enter{{from{{opacity:0}} to{{opacity:1}}}}
}}
</style>
{body}</svg>'''


def text(x, y, value, size, color, bold=False, anchor='start'):
    weight = 700 if bold else 400
    return (f'<text x="{x}" y="{y}" fill="{color}" font-weight="{weight}" '
            f'font-size="{size}" text-anchor="{anchor}">{escape(str(value))}</text>')


def rect(x, y, w, h, color):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>'


def heading(title, command, dark):
    _, fg, muted, red, _ = palette(dark)
    return (rect(12, 16, 9, 9, red) + text(30, 26, title, 17, fg, True)
            + text(49 + len(title) * 10, 26, command, 14, muted))
