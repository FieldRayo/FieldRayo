"""Shared SVG primitives. Without animation support the completed frame stays visible."""
from html import escape


def palette(dark):
    if dark:
        return '#0d1117', '#f0f6fc', '#a7b2bf', '#ff414b', '#30363d'
    return '#ffffff', '#171d24', '#536171', '#c2182b', '#d1d9e0'


def svg(width, height, body, title):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<title>{escape(title)}</title>
<style>
text{{font-family:ui-monospace,'SFMono-Regular',Consolas,'Liberation Mono',monospace}}
@media (prefers-reduced-motion:no-preference){{
.reveal{{animation:build 12s ease-in-out infinite both}}
.signal{{stroke-dasharray:16 500;animation:fire 3s linear infinite}}
@keyframes build{{0%,100%{{opacity:0}} 5%,78%{{opacity:1}} 83%{{opacity:0}}}}
@keyframes fire{{from{{stroke-dashoffset:16}}to{{stroke-dashoffset:-500}}}}
}}
</style>
{body}</svg>'''


def text(x, y, value, size, color, bold=False, anchor='start'):
    weight = 700 if bold else 400
    return (f'<text x="{x}" y="{y}" fill="{color}" font-weight="{weight}" '
            f'font-size="{size}" text-anchor="{anchor}">{escape(str(value))}</text>')


def rect(x, y, w, h, color):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>'


def reveal(body, delay):
    return f'<g class="reveal" style="animation-delay:{delay:.2f}s">{body}</g>'


def heading(title, command, dark):
    _, fg, muted, red, _ = palette(dark)
    return (rect(12, 16, 9, 9, red) + text(30, 26, title, 17, fg, True)
            + text(49 + len(title) * 10, 26, command, 14, muted))
