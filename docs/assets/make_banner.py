"""Render the clauselens banner (1280x640 GitHub social-preview size, saved at 2x).

python docs/assets/make_banner.py   # needs: pip install cairosvg
"""

from pathlib import Path

import cairosvg

W, H = 1280, 640
BG, INK, MUTED, GRID = "#0C1120", "#E9EDF5", "#8B95AA", "#1A2235"
RED, AMBER, BLUE, PAPER = "#F87171", "#F5B942", "#60A5FA", "#F4F1EA"
OUT = Path(__file__).parent

s: list[str] = []
a = s.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
a(
    '<defs><radialGradient id="glow" cx="74%" cy="48%" r="60%"><stop offset="0" stop-color="#1B2746"/>'
    f'<stop offset="1" stop-color="{BG}"/></radialGradient>'
    '<filter id="shadow" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="10" stdDeviation="14" '
    'flood-color="#000" flood-opacity="0.45"/></filter></defs>'
)
a(f'<rect width="{W}" height="{H}" fill="url(#glow)"/>')
for x in range(20, W, 32):
    for y in range(20, H, 32):
        a(f'<circle cx="{x}" cy="{y}" r="1" fill="{GRID}"/>')

# ---- mark: a document with a lens over a highlighted line
mx, my = 80, 150
a(
    f'<g transform="translate({mx},{my})">'
    f'<path d="M0 0 h40 l16 16 v58 h-56 z" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
    f'<rect x="9" y="24" width="30" height="5" rx="2.5" fill="{MUTED}"/>'
    f'<rect x="9" y="36" width="38" height="7" rx="3.5" fill="{RED}"/>'
    f'<rect x="9" y="50" width="24" height="5" rx="2.5" fill="{MUTED}"/>'
    f'<circle cx="52" cy="56" r="15" fill="{BG}" stroke="{INK}" stroke-width="5"/>'
    f'<path d="M63 67 L76 80" stroke="{INK}" stroke-width="6" stroke-linecap="round"/></g>'
)
a(
    f'<text x="80" y="{my + 160}" font-family="Inter Display" font-weight="800" font-size="80" fill="{INK}" letter-spacing="-2">clauselens</text>'
)
a(
    f'<text x="80" y="{my + 208}" font-family="Inter" font-weight="500" font-size="27" fill="{MUTED}">Find the clauses that matter</text>'
)
a(
    f'<text x="80" y="{my + 242}" font-family="Inter" font-weight="500" font-size="27" fill="{MUTED}">in a commercial contract</text>'
)
chips = ["37 CUAD clause types", "Fine-tuned transformer", "Contract-level recall", "Review tiers"]
x, y = 80, my + 304
for c in chips:
    w = len(c) * 9.1 + 30
    if x + w > 590:
        x, y = 80, y + 46
    a(f'<rect x="{x}" y="{y - 24}" width="{w}" height="34" rx="17" fill="#121A2D" stroke="#27324A"/>')
    a(f'<text x="{x + 15}" y="{y - 1}" font-family="Inter" font-weight="600" font-size="16" fill="#C9D1E3">{c}</text>')
    x += w + 10

# ---- right: contract page with highlighted clauses + tags
px, py, pw, ph = 610, 70, 400, 500
a(f'<g filter="url(#shadow)"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="10" fill="{PAPER}"/></g>')
a(
    f'<text x="{px + 34}" y="{py + 48}" font-family="DejaVu Serif" font-weight="bold" font-size="15" fill="#2B2B2B" letter-spacing="1.5">DISTRIBUTION AGREEMENT</text>'
)
a(f'<rect x="{px + 34}" y="{py + 60}" width="150" height="2" fill="#C9C3B6"/>')

# rows: (width fraction list for text lines, highlight colour or None, tag, tag colour)
blocks = [
    (["A", [0.92, 0.85, 0.55]], None, None),
    (["6.2", [0.94, 0.9, 0.62]], RED, "Change of control"),
    (["7.1", [0.9, 0.93, 0.7]], AMBER, "Cap on liability"),
    (["7.2", [0.88, 0.6]], RED, "Uncapped liability"),
    (["8.2", [0.93, 0.8, 0.45]], AMBER, "Insurance"),
    (["10.1", [0.86, 0.5]], BLUE, "Governing law"),
]
yy = py + 92
lh = 15
for (num, widths), col, tag in blocks:
    hh = len(widths) * lh + 8
    if col:
        a(f'<rect x="{px + 26}" y="{yy - 13}" width="{pw - 52}" height="{hh}" rx="5" fill="{col}" opacity="0.28"/>')
        a(f'<rect x="{px + 26}" y="{yy - 13}" width="4" height="{hh}" rx="2" fill="{col}"/>')
    a(
        f'<text x="{px + 38}" y="{yy}" font-family="DejaVu Serif" font-size="12" font-weight="bold" fill="#4A4A4A">{num}</text>'
    )
    for i, f in enumerate(widths):
        a(
            f'<rect x="{px + 74}" y="{yy - 8 + i * lh}" width="{(pw - 120) * f:.0f}" height="6" rx="3" fill="#9C968A" opacity="0.75"/>'
        )
    if tag:
        tw = len(tag) * 7.6 + 22
        tx = px + pw + 14
        a(f'<path d="M{px + pw - 26} {yy - 2} H{tx}" stroke="{col}" stroke-width="1.5" stroke-dasharray="3 3"/>')
        a(
            f'<rect x="{tx}" y="{yy - 15}" width="{tw}" height="26" rx="13" fill="{BG}" stroke="{col}" stroke-width="2"/>'
        )
        a(
            f'<text x="{tx + 11}" y="{yy + 3}" font-family="Inter" font-weight="600" font-size="13" fill="{INK}">{tag}</text>'
        )
    yy += hh + 16

# legend
lx, ly = px + 34, py + ph - 26
for name, col in (("high priority", RED), ("medium", AMBER), ("info", BLUE)):
    a(f'<rect x="{lx}" y="{ly - 11}" width="14" height="14" rx="3" fill="{col}" opacity="0.85"/>')
    a(f'<text x="{lx + 20}" y="{ly + 1}" font-family="Inter" font-size="13" fill="#4A4A4A">{name}</text>')
    lx += 20 + len(name) * 7.2 + 24
a("</svg>")

svg = "\n".join(s)
(OUT / "clauselens-banner.svg").write_text(svg)
cairosvg.svg2png(
    bytestring=svg.encode(), write_to=str(OUT / "clauselens-banner.png"), output_width=W * 2, output_height=H * 2
)
