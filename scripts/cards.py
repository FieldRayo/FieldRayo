"""Static portfolio artwork. Keep links in Markdown so each card is clickable."""
from art import heading, palette, rect, reveal, svg, text

HISTORY = (
    ('HEAD → main', 'Building Nous to design, validate and run AI architectures.', 'now'),
    ('inference', 'Exploring neural networks and low-level performance on Arch Linux.', 'research'),
    ('graphics', 'Wrote a voxel renderer and GLSL shaders for AyalaCraft.', 'C++'),
    ('init', 'Software Development Technologist at CETI Colomos.', 'Guadalajara'),
)
AWARDS = (
    ('AI track', 'Samsung Innovation Campus', '2026'),
    ('team', 'ICPC Gran Premio de México · Jalisco Dos', '2025'),
    ('scholarship', 'SOLACYT · Talent Land', '2025'),
    ('bronze', 'Mexican Olympiad in Informatics', 'national'),
    ('silver', 'Jalisco Olympiad in Informatics', 'state'),
    ('round 1', 'TCS CodeVita', 'season 12'),
)
PROJECTS = {
    'AyalaCraft': ('A voxel engine built from scratch.', 'Custom renderer, scene graph and shaders.', 'C++   OpenGL   GLFW   GLSL'),
    'NeuronalNetwork': ('From a single perceptron to multilayer', 'networks, implemented from scratch.', 'Python'),
    'chat-cliente-servidor': ('A TCP chat client and server built by', 'a team of eleven, with a shared database.', 'Java   Swing   SQLite'),
    'TechStore-ecommerce': ('A PC parts store backend with ports and', 'adapters around a pure domain model.', 'Python   FastAPI'),
}


def compact_timeline(title, command, rows, dark):
    from textwrap import wrap
    _, fg, muted, red, _ = palette(dark)
    parts = [heading(title, command, dark)]
    y = 62
    for i, (tag, detail, label) in enumerate(rows):
        row = (rect(13, y-11, 9, 9, red) + text(33, y, tag, 17, red, True)
               + text(435, y, label, 16, muted, anchor='end'))
        for line in wrap(detail, 41):
            y += 23
            row += text(33, y, line, 16, fg)
        parts.append(reveal(row, i*.25))
        y += 36
    return svg(450, y-15, ''.join(parts), title)


def timeline(title, command, rows, dark):
    bg, fg, muted, red, _ = palette(dark)
    parts = [heading(title, command, dark)]
    for i, (tag, detail, label) in enumerate(rows):
        y = 65 + i * 32
        node = rect(28, y-10, 10, 10, red)
        if not i:
            node += rect(30, y-8, 6, 6, bg)
        else:
            node += rect(32, y-32, 2, 22, red)
        parts.append(reveal(node + text(54, y, tag, 15, red, True)
                            + text(174, y, detail, 15, fg)
                            + text(885, y, label, 14, muted, anchor='end'), .25*i))
    return svg(900, 58 + 32*len(rows), ''.join(parts), title)


def project(name, dark):
    _, fg, muted, red, line = palette(dark)
    first, second, tools = PROJECTS[name]
    icon = f'<path d="M18 16h13v16H18q-3 0-3-3V19q0-3 3-3ZM15 29q0-3 3-3h13" stroke="{muted}" fill="none" stroke-width="1.6"/>'
    title = icon + text(42, 30, name, 19, red, True) + text(428, 29, 'public', 13, muted, anchor='end')
    description = text(15, 64, first, 16, fg) + text(15, 87, second, 16, fg)
    stack = rect(16, 112, 9, 9, red) + text(35, 122, tools, 15, muted, True)
    return svg(444, 149, rect(12, 1, 418, 1, line) + reveal(title, .2)
               + reveal(description, .55) + reveal(stack, .85), name)


def projects(dark):
    _, fg, muted, red, _ = palette(dark)
    parts = [heading('projects', 'gh repo list FieldRayo', dark),
             text(15, 68, 'Nous', 21, red, True), text(82, 67, 'in development', 14, muted),
             text(15, 98, 'A visual editor for AI architectures. Draw a graph, validate it, then run it.', 17, fg)]
    for i, label in enumerate(('Tauri editor', 'Python SDK', 'Rust runtime', 'C++20 / LibTorch')):
        x = 16 + 219*i
        part = rect(x, 126, 9, 9, red) + text(x+18, 136, label, 16, fg, True)
        if i < 3:
            part += text(x+168, 136, '──→', 17, red)
        parts.append(reveal(part, i * .42))
    return svg(900, 164, ''.join(parts), 'Projects · Nous')


def footer(dark):
    _, fg, muted, red, _ = palette(dark)
    prompt = text(13, 34, '$', 18, red, True) + text(35, 34, 'git push origin main', 18, fg, True)
    bar = ''.join(reveal(rect(14+i*13, 55, 11, 11, red), i*.035) for i in range(50))
    return svg(900, 91, prompt + bar + reveal(text(885, 66, 'Everything up-to-date', 16, muted,
                                                anchor='end'), 2), 'git push origin main')
