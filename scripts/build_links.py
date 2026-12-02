"""Genera los botones de contacto del README (assets/btn-*.svg).

    python scripts/build_links.py

Una imagen no se puede pulsar por zonas, así que cada botón es un SVG aparte y
el README lo envuelve en su propio <a href>.
"""
from __future__ import annotations

from build_header import (AMBER, BG0, BG1, INTER, MUTED, PLEX_400, PLEX_500, ROOT, TEAL,
                          TEXT, border_runner, esc, font_face, mono_advance)

BTN_W, BTN_H = 320, 68

BUTTONS = [
    # (archivo, título, subtítulo, icono, color de acento)
    ("btn-linkedin.svg", "LinkedIn", "in/pablo-alcolea-tortola", "linkedin", "#4A9EE8"),
    ("btn-email.svg", "Email", "palcoleat@gmail.com", "mail", AMBER),
]


def icon(kind: str, cx: float, cy: float, col: str) -> str:
    if kind == "linkedin":
        s = 26
        return (f'<rect x="{cx - s / 2}" y="{cy - s / 2}" width="{s}" height="{s}" rx="6" '
                f'fill="{col}"/>'
                f'<text x="{cx}" y="{cy + 6.5}" class="n" font-size="18" fill="{BG0}" '
                f'text-anchor="middle" letter-spacing="-.5">in</text>')
    # sobre
    w, h = 26, 19
    x, y = cx - w / 2, cy - h / 2
    return (f'<g stroke="{col}" stroke-width="2" stroke-linejoin="round" fill="none">'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3.5"/>'
            f'<path d="M{x + 1.5},{y + 2} L{cx},{cy + 1.5} L{x + w - 1.5},{y + 2}"/></g>')


def build(title: str, sub: str, kind: str, accent: str) -> str:
    text = title + sub
    css = (font_face("PI", 700, [INTER], "in")
           + font_face("PM", 400, PLEX_400, text)
           + font_face("PM", 500, PLEX_500, text)
           + ".n{font-family:'PI',sans-serif;font-weight:700}"
             ".m{font-family:'PM',monospace;font-weight:400}"
             ".mb{font-family:'PM',monospace;font-weight:500}")
    W, H = BTN_W, BTN_H
    r = H / 2
    p = []
    a = p.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
      f'fill="none" role="img"><title>{esc(title)}: {esc(sub)}</title><style>{css}</style>')
    a(f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" '
      f'stop-color="{BG1}"/><stop offset="1" stop-color="{BG0}"/></linearGradient>'
      f'<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{accent}" '
      f'stop-opacity=".28"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/>'
      f'</radialGradient></defs>')
    a(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{r - .75}" fill="url(#bg)" '
      f'stroke="#26365C" stroke-width="1.5"/>')
    # círculo del icono con halo que late
    icx, icy = r, H / 2
    a(f'<circle cx="{icx}" cy="{icy}" r="26" fill="url(#glow)">'
      f'<animate attributeName="opacity" values=".5;1;.5" dur="2.6s" repeatCount="indefinite"/>'
      f'</circle>')
    a(f'<circle cx="{icx}" cy="{icy}" r="22" fill="{BG0}" stroke="{accent}" stroke-opacity=".45" '
      f'stroke-width="1.2"/>')
    a(icon(kind, icx, icy, accent))
    tx = H + 6
    a(f'<text x="{tx}" y="{H / 2 - 3}" class="mb" font-size="17" fill="{TEXT}">{esc(title)}</text>')
    a(f'<text x="{tx}" y="{H / 2 + 17}" class="m" font-size="13" fill="{MUTED}">{esc(sub)}</text>')
    # flecha ↗ que se mueve un poco
    ax, ay = W - 36, H / 2
    a(f'<g stroke="{accent}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
      f'<path d="M{ax - 6},{ay + 6} L{ax + 6},{ay - 6} M{ax - 3},{ay - 6} L{ax + 6},{ay - 6} '
      f'L{ax + 6},{ay + 3}"/>'
      f'<animateTransform attributeName="transform" type="translate" values="0 0;3 -3;0 0;0 0" '
      f'keyTimes="0;.15;.3;1" dur="2.6s" repeatCount="indefinite"/></g>')
    a(border_runner(W, H, r, dur=6, dash=70, colors=(accent,), sw=1.4))
    a("</svg>")
    return "".join(p)


if __name__ == "__main__":
    for fname, title, sub, kind, accent in BUTTONS:
        assert len(sub) * mono_advance(13) + BTN_H + 6 < BTN_W - 56, f"{sub} no cabe"
        out = ROOT / "assets" / fname
        out.write_text(build(title, sub, kind, accent), encoding="utf-8")
        print(f"{out}  {out.stat().st_size / 1024:.1f} KB")
