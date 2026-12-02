"""Genera assets/header.svg para el README del perfil de GitHub.

    python scripts/build_header.py [salida.svg]

Todo va dentro del SVG (fuentes incluidas) porque GitHub lo sirve como <img>
y no deja cargar nada externo. Las animaciones son SMIL, que sí funcionan ahí.
Para cambiar textos, toca el bloque CONTENIDO.
"""
from __future__ import annotations

import base64
import io
import math
import sys
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
ROOT = HERE.parent

# ── CONTENIDO ──────────────────────────────────────────────────────────────
NAME_1 = "Pablo Alcolea"
NAME_2 = "Tórtola"
PROMPT = "~/pablo $"
PHRASES = [
    "Data & Systems Engineering @ ETSIT-UPM",
    "Erasmus @ PWr · Wrocław, Poland",
    "TFG: LLM agents for smart-city data",
    "Into AI/ML, quant finance & defence tech",
]
CHIPS = ["Madrid · Wrocław", "ETSIT · UPM", "Erasmus · PWr", "English C1"]
# Contacto en el pie: (etiqueta, texto). Dentro de un SVG servido como <img> los
# enlaces no se pueden pulsar, por eso el README repite estos datos como enlaces.
FOOTER_L = [("in", "linkedin.com/in/pablo-alcolea-tortola"),
            ("@", "palcoleat@gmail.com"),
            ("gh", "github.com/Pablo-Alcolea")]
FOOTER_R = "data · ai · systems"
# Nodos del grafo de la derecha (nombre, ángulo en grados)
NODES = [("mobility", -90), ("energy", -30), ("traffic", 30),
         ("parking", 90), ("air", 150), ("transit", 210)]
HUB = "agent"

# ── ESTILO ─────────────────────────────────────────────────────────────────
W, H = 1200, 420
BG0, BG1 = "#070B16", "#0D1426"
STROKE = "#1C2742"
TEXT = "#E8EEF8"
MUTED = "#8391AD"
DIM = "#4A5675"
TEAL = "#5EEAD4"
AMBER = "#FBBF24"
VIOLET = "#A78BFA"

INTER = Path("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf")
INTER_LIGHT = Path("/usr/share/fonts/opentype/inter/InterDisplay-Light.otf")
PLEX = ROOT / "node_modules/@fontsource/ibm-plex-mono/files"
PLEX_400 = [PLEX / "ibm-plex-mono-latin-400-normal.woff2",
            PLEX / "ibm-plex-mono-latin-ext-400-normal.woff2"]
PLEX_500 = [PLEX / "ibm-plex-mono-latin-500-normal.woff2",
            PLEX / "ibm-plex-mono-latin-ext-500-normal.woff2"]


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ── ANIMACIONES COMPARTIDAS ────────────────────────────────────────────────
# Solo opacidad, color de trazo, transformaciones y stroke-dashoffset: son las
# que se ven igual en Safari, Chrome y Firefox cuando GitHub sirve el SVG.
def border_runner(w: float, h: float, r: float, inset: float = .75, dur: float = 12,
                  dash: float = 150, colors: tuple[str, str] = ("#5EEAD4", "#A78BFA"),
                  sw: float = 1.6) -> str:
    """Dos destellos que recorren el borde redondeado de la tarjeta."""
    rw, rh, rr = w - 2 * inset, h - 2 * inset, r - inset
    per = 2 * (rw - 2 * rr) + 2 * (rh - 2 * rr) + 2 * math.pi * rr
    out = []
    for k, col in enumerate(colors):
        start = -k * per / len(colors)
        for width, op in ((sw * 3.5, .18), (sw, .95)):
            out.append(
                f'<rect x="{inset}" y="{inset}" width="{rw:.2f}" height="{rh:.2f}" rx="{rr:.2f}" '
                f'fill="none" stroke="{col}" stroke-width="{width}" stroke-linecap="round" '
                f'opacity="{op}" stroke-dasharray="{dash} {per - dash:.2f}" '
                f'stroke-dashoffset="{start:.2f}">'
                f'<animate attributeName="stroke-dashoffset" from="{start:.2f}" '
                f'to="{start - per:.2f}" dur="{dur}s" repeatCount="indefinite"/></rect>')
    return "".join(out)


def wave(attr: str, base: str, hi: str, start: float, length: float, T: float) -> str:
    """Pasa de `base` a `hi` y vuelve en [start, start+length] dentro de un ciclo T."""
    k = [0, start / T, (start + length / 2) / T, (start + length) / T, 1]
    assert k[3] < 1, (start, length, T)
    return (f'<animate attributeName="{attr}" dur="{T}s" repeatCount="indefinite" '
            f'keyTimes="{";".join(f"{v:.4f}" for v in k)}" '
            f'values="{base};{base};{hi};{base};{base}"/>')


def subset_b64(path: Path, text: str) -> str | None:
    font = TTFont(path)
    cmap = font.getBestCmap()
    chars = {c for c in text if ord(c) in cmap}
    if not chars:
        return None
    opts = Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    opts.notdef_outline = True
    sub = Subsetter(opts)
    sub.populate(text="".join(sorted(chars)))
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def font_face(family: str, weight: int, paths: list[Path], text: str) -> str:
    out = []
    for p in paths:
        data = subset_b64(p, text)
        if data:
            out.append(f"@font-face{{font-family:'{family}';font-weight:{weight};"
                       f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return "".join(out)


def mono_advance(size: float) -> float:
    f = TTFont(PLEX_400[0])
    upm = f["head"].unitsPerEm
    return f["hmtx"]["a"][0] / upm * size


def text_width(path: Path, text: str, size: float) -> float:
    f = TTFont(path)
    cmap, hmtx = f.getBestCmap(), f["hmtx"]
    upm = f["head"].unitsPerEm
    return sum(hmtx[cmap[ord(c)]][0] for c in text if ord(c) in cmap) / upm * size


# ── ANIMACIÓN DE ESCRITURA ─────────────────────────────────────────────────
CPS, DEL_CPS, HOLD, GAP = 20, 55, 2.2, 0.35


def typing_timeline() -> tuple[float, list[list[tuple[float, int]]]]:
    """Para cada frase, lista de (t, caracteres visibles). Todas comparten ciclo."""
    t = 0.9
    per_phrase: list[list[tuple[float, int]]] = []
    for ph in PHRASES:
        pts = [(t, 0)]
        for k in range(1, len(ph) + 1):
            t += 1 / CPS
            pts.append((t, k))
        t += HOLD
        for k in range(len(ph) - 1, -1, -1):
            t += 1 / DEL_CPS
            pts.append((t, k))
        t += GAP
        per_phrase.append(pts)
    return t, per_phrase


def discrete_anim(attr: str, pts: list[tuple[float, str]], T: float, start: str) -> str:
    """SMIL discreto: `start` hasta el primer punto y luego cada (t, valor)."""
    keys, vals = [0.0], [start]
    for tt, v in pts:
        kt = round(tt / T, 5)
        if kt <= keys[-1]:
            vals[-1] = v
            continue
        keys.append(kt)
        vals.append(v)
    return (f'<animate attributeName="{attr}" calcMode="discrete" dur="{T:.3f}s" '
            f'repeatCount="indefinite" keyTimes="{";".join(map(str, keys))}" '
            f'values="{";".join(vals)}"/>')


# ── CONSTRUCCIÓN ───────────────────────────────────────────────────────────
def build() -> str:
    mono_text = PROMPT + "".join(PHRASES) + "".join(CHIPS) + "".join(k + v for k, v in FOOTER_L) + FOOTER_R.upper() \
        + "".join(n for n, _ in NODES) + HUB + "0123456789"
    css = (font_face("PI", 700, [INTER], NAME_1)
           + font_face("PL", 300, [INTER_LIGHT], NAME_2)
           + font_face("PM", 400, PLEX_400, mono_text)
           + font_face("PM", 500, PLEX_500, mono_text))
    css += (".n{font-family:'PI',sans-serif;font-weight:700}"
            ".l{font-family:'PL',sans-serif;font-weight:300}"
            ".m{font-family:'PM',monospace;font-weight:400}"
            ".mb{font-family:'PM',monospace;font-weight:500}")

    p = []
    a = p.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" '
      f'viewBox="0 0 {W} {H}" fill="none" role="img">')
    a(f"<title>{esc(NAME_1 + ' ' + NAME_2)} — {esc(PHRASES[0])}</title>")
    a(f"<style>{css}</style>")

    # defs
    a("<defs>")
    a(f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
      f'<stop offset="0" stop-color="{BG1}"/><stop offset="1" stop-color="{BG0}"/></linearGradient>')
    a(f'<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">'
      f'<stop offset="0" stop-color="{TEAL}" stop-opacity=".16"/>'
      f'<stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></radialGradient>')
    a(f'<radialGradient id="glow2" cx="0.5" cy="0.5" r="0.5">'
      f'<stop offset="0" stop-color="{VIOLET}" stop-opacity=".12"/>'
      f'<stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>')
    # brillo que recorre el nombre
    a(f'<linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="-400" y1="0" x2="0" y2="0">'
      f'<stop offset="0" stop-color="{TEXT}"/><stop offset=".45" stop-color="{TEXT}"/>'
      f'<stop offset=".5" stop-color="{TEAL}"/><stop offset=".55" stop-color="{TEXT}"/>'
      f'<stop offset="1" stop-color="{TEXT}"/>'
      f'<animateTransform attributeName="gradientTransform" type="translate" '
      f'values="0 0;0 0;1300 0" keyTimes="0;.55;1" dur="7s" repeatCount="indefinite"/>'
      f'</linearGradient>')
    a('<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
      f'<circle cx="1" cy="1" r="1" fill="{STROKE}"/></pattern>')
    a(f'<clipPath id="card"><rect x="0" y="0" width="{W}" height="{H}" rx="22"/></clipPath>')
    a(f'<linearGradient id="fadeR" x1="0" y1="0" x2="1" y2="0">'
      f'<stop offset="0" stop-color="{BG0}" stop-opacity="1"/>'
      f'<stop offset=".55" stop-color="{BG0}" stop-opacity=".85"/>'
      f'<stop offset="1" stop-color="{BG0}" stop-opacity="0"/></linearGradient>')
    a("</defs>")

    # fondo
    a('<g clip-path="url(#card)">')
    a(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    a(f'<rect width="{W}" height="{H}" fill="url(#dots)" opacity=".7"/>')
    a(f'<circle cx="930" cy="200" r="300" fill="url(#glow)"/>')
    a(f'<circle cx="120" cy="420" r="260" fill="url(#glow2)"/>')

    # grafo a la derecha
    cx, cy, R = 935, 186, 116
    a('<g>')
    # anillos
    for r, op in ((R + 30, .35), (R, .6), (62, .45)):
        a(f'<circle cx="{cx}" cy="{cy}" r="{r}" stroke="{STROKE}" stroke-width="1" '
          f'stroke-dasharray="2 6" opacity="{op}"/>')
    a(f'<g opacity=".55"><circle cx="{cx}" cy="{cy}" r="{R + 30}" stroke="{TEAL}" '
      f'stroke-width="1.2" stroke-dasharray="40 {2 * math.pi * (R + 30) - 40:.1f}" fill="none">'
      f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" '
      f'to="360 {cx} {cy}" dur="18s" repeatCount="indefinite"/></circle></g>')
    pos = []
    for name, ang in NODES:
        rad = math.radians(ang)
        pos.append((name, cx + R * math.cos(rad), cy + R * math.sin(rad)))
    # barrido de radar desde el agente
    sweep_r = R + 30
    a(f'<linearGradient id="sweep" gradientUnits="userSpaceOnUse" x1="{cx}" y1="{cy}" '
      f'x2="{cx + sweep_r}" y2="{cy - sweep_r * .35:.1f}"><stop offset="0" stop-color="{TEAL}" '
      f'stop-opacity=".22"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></linearGradient>')
    ang = math.radians(38)
    a(f'<g><path d="M{cx},{cy} L{cx + sweep_r},{cy} A{sweep_r},{sweep_r} 0 0 0 '
      f'{cx + sweep_r * math.cos(ang):.1f},{cy - sweep_r * math.sin(ang):.1f} Z" fill="url(#sweep)"/>'
      f'<line x1="{cx}" y1="{cy}" x2="{cx + sweep_r}" y2="{cy}" stroke="{TEAL}" stroke-width="1.2" '
      f'opacity=".55"/>'
      f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" '
      f'to="360 {cx} {cy}" dur="7s" repeatCount="indefinite"/></g>')
    # aristas entre nodos vecinos
    for i in range(len(pos)):
        _, x1, y1 = pos[i]
        _, x2, y2 = pos[(i + 1) % len(pos)]
        a(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
          f'stroke="#26365C" stroke-width="1.2"/>')
    # radios + paquetes que viajan hacia el agente y vuelven
    for i, (name, x, y) in enumerate(pos):
        a(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{cx}" y2="{cy}" stroke="#26365C" stroke-width="1.4"/>')
        col = TEAL if i % 2 == 0 else AMBER
        dur = 2.6 + (i % 3) * 0.5
        a(f'<circle r="3" fill="{col}"><animateMotion dur="{dur}s" begin="{i * 0.45:.2f}s" '
          f'repeatCount="indefinite" path="M{x:.1f},{y:.1f} L{cx},{cy}"/>'
          f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.1;.85;1" '
          f'dur="{dur}s" begin="{i * 0.45:.2f}s" repeatCount="indefinite"/></circle>')
        a(f'<circle r="2.2" fill="{VIOLET}"><animateMotion dur="{dur + 0.8}s" '
          f'begin="{1.3 + i * 0.6:.2f}s" repeatCount="indefinite" path="M{cx},{cy} L{x:.1f},{y:.1f}"/>'
          f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.1;.85;1" '
          f'dur="{dur + 0.8}s" begin="{1.3 + i * 0.6:.2f}s" repeatCount="indefinite"/></circle>')
    # nodos
    for i, (name, x, y) in enumerate(pos):
        a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{BG1}" stroke="{MUTED}" stroke-width="1.4"/>')
        a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{TEXT}">'
          f'<animate attributeName="opacity" values="1;.35;1" dur="{2.2 + i * 0.3:.1f}s" '
          f'repeatCount="indefinite"/></circle>')
        ang = NODES[i][1]
        dx = math.cos(math.radians(ang))
        lx = x + 16 * (1 if dx > 0.2 else -1 if dx < -0.2 else 0)
        ly = y + (-16 if ang == -90 else 26 if ang == 90 else 5)
        anchor = "start" if dx > 0.2 else "end" if dx < -0.2 else "middle"
        a(f'<text x="{lx:.1f}" y="{ly:.1f}" class="m" font-size="13" fill="{MUTED}" '
          f'text-anchor="{anchor}">{esc(name)}</text>')
    # agente central
    a(f'<circle cx="{cx}" cy="{cy}" r="16" stroke="{TEAL}" stroke-width="1.5" fill="none" opacity="0">'
      f'<animate attributeName="r" values="16;48" dur="2.8s" repeatCount="indefinite"/>'
      f'<animate attributeName="opacity" values=".7;0" dur="2.8s" repeatCount="indefinite"/></circle>')
    a(f'<circle cx="{cx}" cy="{cy}" r="16" stroke="{TEAL}" stroke-width="1.5" fill="none" opacity="0">'
      f'<animate attributeName="r" values="16;48" dur="2.8s" begin="1.4s" repeatCount="indefinite"/>'
      f'<animate attributeName="opacity" values=".7;0" dur="2.8s" begin="1.4s" repeatCount="indefinite"/></circle>')
    a(f'<rect x="{cx - 34}" y="{cy - 16}" width="68" height="32" rx="16" fill="{BG0}" '
      f'stroke="{TEAL}" stroke-width="1.5"/>')
    a(f'<text x="{cx}" y="{cy + 5}" class="mb" font-size="14" fill="{TEAL}" '
      f'text-anchor="middle">{HUB}</text>')
    a('</g>')

    # degradado para que el grafo no se coma el texto
    a(f'<rect x="0" y="0" width="720" height="{H}" fill="url(#fadeR)" opacity=".9"/>')

    # texto izquierda
    X = 64
    # prompt superior
    a(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur=".6s" '
      f'begin=".1s" fill="freeze"/>')
    a(f'<circle cx="{X + 5}" cy="76" r="5" fill="{TEAL}"><animate attributeName="opacity" '
      f'values="1;.3;1" dur="2s" repeatCount="indefinite"/></circle>')
    a(f'<text x="{X + 20}" y="81" class="m" font-size="15" fill="{MUTED}" letter-spacing=".5">'
      f'{esc("whoami")}</text>')
    a('</g>')

    # nombre
    n1 = 64
    w1 = text_width(INTER, NAME_1, n1)
    a(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur=".8s" '
      f'begin=".25s" fill="freeze"/>'
      f'<animateTransform attributeName="transform" type="translate" from="0 14" to="0 0" '
      f'dur=".8s" begin=".25s" fill="freeze" calcMode="spline" keySplines=".2 .7 .2 1" keyTimes="0;1"/>')
    a(f'<text x="{X - 3}" y="162" class="n" font-size="{n1}" fill="url(#shine)" '
      f'letter-spacing="-1.5">{esc(NAME_1)}</text>')
    a(f'<text x="{X - 3 + w1 + 4}" y="162" class="l" font-size="{n1}" fill="{MUTED}" '
      f'letter-spacing="-1.5">{esc(NAME_2)}</text>')
    a('</g>')

    # línea de escritura
    fs = 22
    cw = mono_advance(fs)
    py = 218
    pw = len(PROMPT) * cw + cw
    a(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur=".5s" '
      f'begin=".6s" fill="freeze"/>')
    a(f'<text x="{X}" y="{py}" class="m" font-size="{fs}" fill="{DIM}">{esc(PROMPT)}</text>')
    T, timeline = typing_timeline()
    tx = X + pw
    # Cada letra es un <text> suelto que se enciende al escribirse y se apaga al
    # borrarse (opacidad discreta). Ni clipPath ni textPath: Safari no recorta
    # bien con ninguno de los dos, y esto es lo que mejor soporta cualquier
    # navegador. La fuente es monoespaciada, así que la x de cada letra es fija.
    cursor_pts: list[tuple[float, str]] = []
    for i, (ph, pts) in enumerate(zip(PHRASES, timeline)):
        col = [TEAL, TEXT, AMBER, VIOLET][i % 4]
        on = {k: t for t, k in pts[1:len(ph) + 1]}      # t en que aparece la letra k
        off = {k: t for t, k in pts[len(ph) + 1:]}      # t en que desaparece
        a(f'<g class="m" font-size="{fs}" fill="{col}">')
        for j, ch in enumerate(ph):
            if ch == " ":
                continue
            t_on, t_off = on[j + 1], off[j]
            a(f'<text x="{tx + j * cw:.1f}" y="{py}" opacity="0">{esc(ch)}'
              f'<animate attributeName="opacity" calcMode="discrete" dur="{T:.3f}s" '
              f'repeatCount="indefinite" keyTimes="0;{t_on / T:.5f};{t_off / T:.5f}" '
              f'values="0;1;0"/></text>')
        a('</g>')
        cursor_pts += [(t, f"{tx + k * cw:.1f}") for t, k in pts]
    cursor_pts.sort(key=lambda p: p[0])
    a(f'<rect x="{tx}" y="{py - fs + 3}" width="{cw * 0.55:.1f}" height="{fs + 3}" fill="{TEAL}">'
      + discrete_anim("x", cursor_pts, T, f"{tx:.1f}")
      + '<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1s" '
        'repeatCount="indefinite"/></rect>')
    a('</g>')

    # chips
    cy0 = 272
    x = X
    a(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur=".6s" '
      f'begin="1s" fill="freeze"/>')
    for i, chip in enumerate(CHIPS):
        cfs = 14
        w = len(chip) * mono_advance(cfs) + 28
        a(f'<rect x="{x}" y="{cy0}" width="{w:.1f}" height="32" rx="16" fill="{BG1}" '
          f'stroke="#26365C" stroke-width="1.2">'
          + wave("stroke", "#26365C", TEAL, 1.8 + i * 0.45, 1.2, 9) + '</rect>')
        a(f'<text x="{x + 14}" y="{cy0 + 21}" class="m" font-size="{cfs}" fill="{TEXT}">'
          f'{esc(chip)}</text>')
        x += w + 10
    a('</g>')

    # pie
    fy = H - 44
    a(f'<line x1="{X}" y1="{fy - 26}" x2="{W - X}" y2="{fy - 26}" stroke="{STROKE}" stroke-width="1"/>')
    fx, fcw = X, mono_advance(14)
    for i, (tag, val) in enumerate(FOOTER_L):
        if i:
            a(f'<text x="{fx:.1f}" y="{fy}" class="m" font-size="14" fill="{DIM}">·</text>')
            fx += 2 * fcw
        a(f'<text x="{fx:.1f}" y="{fy}" class="m" font-size="14" fill="{TEAL}">{esc(tag)}</text>')
        fx += (len(tag) + 1) * fcw
        a(f'<text x="{fx:.1f}" y="{fy}" class="m" font-size="14" fill="{MUTED}">{esc(val)}</text>')
        fx += (len(val) + 1) * fcw
    assert fx < W - X - 220, "el pie no cabe: acorta FOOTER_L o FOOTER_R"
    a(f'<text x="{W - X}" y="{fy}" class="m" font-size="14" fill="{DIM}" text-anchor="end" '
      f'letter-spacing="2">{esc(FOOTER_R.upper())}</text>')

    a('</g>')
    a(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="21.5" stroke="{STROKE}" '
      f'stroke-width="1.5"/>')
    a(border_runner(W, H, 22, dur=14))
    a("</svg>")
    return "".join(p)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "assets/header.svg")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(), encoding="utf-8")
    print(f"{out}  {out.stat().st_size / 1024:.1f} KB")
