"""Genera assets/stack.svg: la sección de tecnologías del README.

    python scripts/build_stack.py [salida.svg]

Logos de Simple Icons (paquete npm `simple-icons`, licencia CC0). Las que no
tienen logo ahí (SQL, Matplotlib, XGBoost, OpenAI API) llevan un icono genérico.
Para añadir o quitar tecnologías, toca GROUPS.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from build_header import (AMBER, BG0, BG1, DIM, MUTED, PLEX_400, PLEX_500, ROOT, STROKE,
                          TEAL, TEXT, VIOLET, border_runner, esc, font_face, mono_advance,
                          wave)

# (nombre que se ve, slug de Simple Icons o "generic:<icono>")
GROUPS: list[tuple[str, list[tuple[str, str]]]] = [
    ("languages", [
        ("Python", "python"), ("SQL", "generic:db"), ("JavaScript", "javascript"),
        ("TypeScript", "typescript"), ("HTML5", "html5"), ("CSS", "css"),
    ]),
    ("data & ml", [
        ("pandas", "pandas"), ("NumPy", "numpy"), ("scikit-learn", "scikitlearn"),
        ("XGBoost", "generic:tree"), ("Matplotlib", "generic:chart"),
        ("Jupyter", "jupyter"), ("OpenCV", "opencv"), ("OpenAI API", "generic:spark"),
    ]),
    ("big data", [
        ("Apache Spark", "apachespark"), ("Apache Kafka", "apachekafka"),
        ("Apache Flink", "apacheflink"), ("MongoDB", "mongodb"),
    ]),
    ("web & apis", [
        ("Flask", "flask"), ("FastAPI", "fastapi"), ("React", "react"), ("Vite", "vite"),
    ]),
    ("infra & tools", [
        ("Docker", "docker"), ("Kubernetes", "kubernetes"), ("Prometheus", "prometheus"),
        ("Grafana", "grafana"), ("Git", "git"), ("Linux", "linux"),
        ("Wireshark", "wireshark"), ("GnuPG", "gnuprivacyguard"),
    ]),
]

# Iconos genéricos dibujados a mano en una caja de 24x24 (trazo, sin relleno)
GENERIC = {
    "db": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/>'
          '<path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M7 15l4-5 3 3 5-7"/>',
    "tree": '<circle cx="12" cy="4" r="2.2"/><circle cx="5" cy="19" r="2.2"/>'
            '<circle cx="12" cy="19" r="2.2"/><circle cx="19" cy="19" r="2.2"/>'
            '<path d="M12 6.2v10.6M12 10l-7 6.8M12 10l7 6.8"/>',
    "spark": '<path d="M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2z"/>',
}
GENERIC_COLOR = "#9FB0CC"

W = 1200
X = 64
LABEL_W = 200
TILE_H = 40
GAP = 10
ROW_GAP = 10
GROUP_GAP = 26
ICON = 18
FS = 14


def load_icons(slugs: list[str]) -> dict[str, dict]:
    js = ("const si=require('simple-icons');const out={};"
          "for(const s of process.argv.slice(1)){const k='si'+s[0].toUpperCase()+s.slice(1);"
          "const i=si[k];if(!i)throw new Error('falta '+s);out[s]={hex:i.hex,path:i.path}}"
          "console.log(JSON.stringify(out))")
    res = subprocess.run(["node", "-e", js, *slugs], cwd=ROOT, check=True,
                         capture_output=True, text=True)
    return json.loads(res.stdout)


def _lum(hex_: str) -> float:
    def ch(v: int) -> float:
        c = v / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def readable(hex_: str, bg: str = BG1[1:], min_ratio: float = 3.2) -> str:
    """Aclara el color de marca hasta que se lea sobre el fondo oscuro."""
    lb = _lum(bg)
    r, g, b = (int(hex_[i:i + 2], 16) for i in (0, 2, 4))
    for step in range(0, 101, 5):
        t = step / 100
        c = "".join(f"{round(v + (255 - v) * t):02X}" for v in (r, g, b))
        if (_lum(c) + 0.05) / (lb + 0.05) >= min_ratio:
            return "#" + c
    return "#FFFFFF"


def build() -> str:
    slugs = [s for _, items in GROUPS for _, s in items if not s.startswith("generic:")]
    icons = load_icons(slugs)
    cw = mono_advance(FS)

    # Colocación: fichas en filas que se parten al llegar al borde derecho
    x0, x_max = X + LABEL_W, W - X
    y = 132
    placed = []  # (grupo, nombre, slug, x, y, w)
    labels = []  # (texto, y)
    for gi, (group, items) in enumerate(GROUPS):
        labels.append((group, y))
        x = x0
        for name, slug in items:
            w = 42 + len(name) * cw + 16
            if x + w > x_max:
                x = x0
                y += TILE_H + ROW_GAP
            placed.append((gi, name, slug, x, y, w))
            x += w + GAP
        y += TILE_H + (GROUP_GAP if gi < len(GROUPS) - 1 else 0)
    H = int(y + 64)

    total = len(placed)
    mono_text = "".join(n for _, n, *_ in placed) + "".join(g.upper() for g, _ in GROUPS) \
        + "01/stackTECHNOLOGIESI'VEUSED0123456789 ·"
    css = font_face("PM", 400, PLEX_400, mono_text) + font_face("PM", 500, PLEX_500, mono_text)
    css += (".m{font-family:'PM',monospace;font-weight:400}"
            ".mb{font-family:'PM',monospace;font-weight:500}")

    p: list[str] = []
    a = p.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
      f'fill="none" role="img">')
    a("<title>Tech stack: " + esc(", ".join(n for _, n, *_ in placed)) + "</title>")
    a(f"<style>{css}</style>")
    a("<defs>")
    a(f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG1}"/>'
      f'<stop offset="1" stop-color="{BG0}"/></linearGradient>')
    a('<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
      f'<circle cx="1" cy="1" r="1" fill="{STROKE}"/></pattern>')
    a(f'<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{TEAL}" '
      f'stop-opacity=".10"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></radialGradient>')
    a(f'<clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>')
    a("</defs>")
    a('<g clip-path="url(#card)">')
    a(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    a(f'<rect width="{W}" height="{H}" fill="url(#dots)" opacity=".55"/>')
    a(f'<circle cx="{W - 120}" cy="40" r="320" fill="url(#glow)"/>')

    # Cabecera de la sección
    a(f'<text x="{X}" y="74" class="mb" font-size="20" fill="{TEAL}">01</text>')
    a(f'<text x="{X + 2.4 * mono_advance(20)}" y="74" class="m" font-size="20" fill="{TEXT}">'
      f'/ stack</text>')
    cx_cur = X + 2.4 * mono_advance(20) + 8 * mono_advance(20)
    a(f'<rect x="{cx_cur:.1f}" y="57" width="{mono_advance(20) * .55:.1f}" height="22" fill="{TEAL}">'
      f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1s" '
      f'repeatCount="indefinite"/></rect>')
    a(f'<text x="{W - X}" y="74" class="m" font-size="13" fill="{DIM}" text-anchor="end" '
      f'letter-spacing="2">{total} TECHNOLOGIES I\'VE USED</text>')
    a(f'<line x1="{X}" y1="98" x2="{W - X}" y2="98" stroke="{STROKE}" stroke-width="1"/>')

    # Etiquetas de grupo
    for group, ly in labels:
        a(f'<circle cx="{X + 4}" cy="{ly + TILE_H / 2}" r="3" fill="{TEAL}" opacity=".8">'
          f'<animate attributeName="opacity" values=".8;.25;.8" dur="2.4s" '
          f'begin="{labels.index((group, ly)) * 0.4:.1f}s" repeatCount="indefinite"/></circle>')
        a(f'<text x="{X + 18}" y="{ly + TILE_H / 2 + 4.5}" class="m" font-size="13" '
          f'fill="{MUTED}" letter-spacing="1.5">{esc(group.upper())}</text>')

    # Fichas. Al cargar suben y aparecen una detrás de otra. Después, en bucle:
    # una ola ilumina borde y fondo de cada ficha y hace saltar su icono, y un
    # brillo diagonal barre todas las fichas cada pocos segundos.
    T_WAVE, WAVE_LEN, WAVE_START, WAVE_STEP = 12, 1.1, 2.5, 0.16

    def keyt(start: float) -> str:
        k = [0, start / T_WAVE, (start + WAVE_LEN / 2) / T_WAVE, (start + WAVE_LEN) / T_WAVE, 1]
        return ";".join(f"{v:.4f}" for v in k)

    clip = "".join(f'<rect x="{x:.1f}" y="{ty}" width="{w:.1f}" height="{TILE_H}" rx="10"/>'
                   for _, _, _, x, ty, w in placed)
    a(f'<clipPath id="tiles">{clip}</clipPath>')
    a(f'<linearGradient id="shimmer" x1="0" y1="0" x2="1" y2="0">'
      f'<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
      f'<stop offset=".5" stop-color="#FFFFFF" stop-opacity=".09"/>'
      f'<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>')

    for i, (gi, name, slug, x, ty, w) in enumerate(placed):
        begin = 0.15 + i * 0.045
        st = WAVE_START + i * WAVE_STEP
        a(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur=".45s" '
          f'begin="{begin:.2f}s" fill="freeze"/>'
          f'<animateTransform attributeName="transform" type="translate" from="0 12" to="0 0" '
          f'dur=".55s" begin="{begin:.2f}s" fill="freeze" calcMode="spline" keyTimes="0;1" '
          f'keySplines=".2 .7 .2 1"/>')
        hi = [TEAL, VIOLET, AMBER, TEAL, VIOLET][gi]
        a(f'<rect x="{x:.1f}" y="{ty}" width="{w:.1f}" height="{TILE_H}" rx="10" fill="{BG1}" '
          f'stroke="#26365C" stroke-width="1.2">'
          + wave("stroke", "#26365C", hi, st, WAVE_LEN, T_WAVE)
          + wave("fill", BG1, "#15223F", st, WAVE_LEN, T_WAVE) + '</rect>')
        icx, icy = x + 14 + ICON / 2, ty + TILE_H / 2
        s = ICON / 24
        if slug.startswith("generic:"):
            body = (f'<g stroke="{GENERIC_COLOR}" stroke-width="2" stroke-linecap="round" '
                    f'stroke-linejoin="round" fill="none">{GENERIC[slug.split(":")[1]]}</g>')
        else:
            col = readable(icons[slug]["hex"])
            body = f'<path fill="{col}" d="{icons[slug]["path"]}"/>'
        a(f'<g transform="translate({icx:.1f} {icy:.1f})"><g>'
          f'<animateTransform attributeName="transform" type="scale" dur="{T_WAVE}s" '
          f'repeatCount="indefinite" keyTimes="{keyt(st)}" values="1;1;1.28;1;1"/>'
          f'<g transform="translate({-ICON / 2} {-ICON / 2}) scale({s:.4f})">{body}</g></g></g>')
        a(f'<text x="{x + 42:.1f}" y="{ty + TILE_H / 2 + 5}" class="m" font-size="{FS}" '
          f'fill="{TEXT}">{esc(name)}'
          + wave("fill", TEXT, "#FFFFFF", st, WAVE_LEN, T_WAVE) + '</text>')
        a('</g>')

    # brillo diagonal que barre las fichas
    y_top, y_bot = placed[0][4], placed[-1][4] + TILE_H
    a(f'<g clip-path="url(#tiles)"><g transform="skewX(-20)">'
      f'<rect x="{x0 - 220}" y="{y_top}" width="180" height="{y_bot - y_top}" fill="url(#shimmer)">'
      f'<animateTransform attributeName="transform" type="translate" '
      f'values="0 0;0 0;{W - x0 + 520} 0" keyTimes="0;.6;1" dur="6s" repeatCount="indefinite"/>'
      f'</rect></g></g>')

    a('</g>')
    a(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="21.5" stroke="{STROKE}" '
      f'stroke-width="1.5"/>')
    a(border_runner(W, H, 22, dur=18))
    a("</svg>")
    return "".join(p)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "assets/stack.svg")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(), encoding="utf-8")
    print(f"{out}  {out.stat().st_size / 1024:.1f} KB")
