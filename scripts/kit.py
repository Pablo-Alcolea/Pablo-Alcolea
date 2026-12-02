"""Piezas comunes para los SVG del perfil: temas, fuentes, medidas y animaciones.

Las animaciones usan solo opacidad, transformaciones, colores, el radio de un
círculo, stroke-dashoffset y animateMotion. Es lo que se ve igual en Safari,
Chrome y Firefox cuando GitHub sirve el SVG como imagen. Nada de recortes
animados (clipPath) ni textPath: Safari no los respeta.
"""
from __future__ import annotations

import base64
import io
import re
from functools import lru_cache
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
ROOT = HERE.parent
NM = ROOT / "node_modules"

# ── TEMAS ──────────────────────────────────────────────────────────────────
THEMES = {
    "light": dict(bg="#FBFAF6", border="#E4DFD3", hair="#EAE5DA", ink="#1B1A17",
                  body="#4A4740", muted="#8E897E", accent="#B0502F", soft="#F4E6DD",
                  dot="#D6CFC0"),
    "dark": dict(bg="#161513", border="#2E2C27", hair="#2A2824", ink="#F3F0E9",
                 body="#C8C3B8", muted="#8D887D", accent="#E39270", soft="#3A2A22",
                 dot="#46423A"),
}

# ── FUENTES ────────────────────────────────────────────────────────────────
_IS = NM / "@fontsource/instrument-serif/files"
_INTER = Path("/usr/share/fonts/opentype/inter")
FONTS = {
    # clase: (familia, peso, estilo, [archivos])
    "s": ("PSerif", 400, "normal", [_IS / "instrument-serif-latin-400-normal.woff2",
                                    _IS / "instrument-serif-latin-ext-400-normal.woff2"]),
    "si": ("PSerif", 400, "italic", [_IS / "instrument-serif-latin-400-italic.woff2",
                                     _IS / "instrument-serif-latin-ext-400-italic.woff2"]),
    "r": ("PSans", 400, "normal", [_INTER / "Inter-Regular.otf"]),
    "m": ("PSans", 500, "normal", [_INTER / "Inter-Medium.otf"]),
    "b": ("PSans", 600, "normal", [_INTER / "Inter-SemiBold.otf"]),
}


@lru_cache(maxsize=None)
def _font(path: Path) -> TTFont:
    return TTFont(path)


def measure(text: str, cls: str, size: float, ls: float = 0) -> float:
    """Ancho aproximado del texto (sin kerning) en px."""
    w = 0.0
    for p in FONTS[cls][3]:
        f = _font(p)
        cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
        for c in text:
            if ord(c) in cmap:
                w += hmtx[cmap[ord(c)]][0] / upm * size
        if all(ord(c) in cmap for c in text):
            break
    return w + ls * len(text)


def wrap(text: str, cls: str, size: float, width: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        cand = f"{cur} {word}".strip()
        if cur and measure(cand, cls, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def _subset_b64(path: Path, chars: set[str]) -> str | None:
    font = TTFont(path)
    cmap = font.getBestCmap()
    use = "".join(sorted(c for c in chars if ord(c) in cmap))
    if not use:
        return None
    opts = Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    sub = Subsetter(opts)
    sub.populate(text=use)
    sub.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def _css(body: str) -> str:
    """@font-face solo con los glifos que aparecen en el SVG, y las clases."""
    chars = set("".join(re.findall(r">([^<>]+)<", body))) | set(" ")
    chars = {c for c in chars} | set("&;")
    out = []
    for cls, (fam, wt, st, paths) in FONTS.items():
        if f'class="{cls}"' not in body and f"class='{cls}'" not in body:
            continue
        for p in paths:
            data = _subset_b64(p, chars)
            if data:
                out.append(f"@font-face{{font-family:'{fam}';font-weight:{wt};font-style:{st};"
                           f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")
        fallback = "serif" if fam == "PSerif" else "sans-serif"
        out.append(f".{cls}{{font-family:'{fam}',{fallback};font-weight:{wt};font-style:{st}}}")
    return "".join(out)


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def document(w: float, h: float, title: str, body: str, defs: str = "") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" fill="none" role="img"><title>{esc(title)}</title>'
            f'<style>{_css(body)}</style>{"<defs>" + defs + "</defs>" if defs else ""}'
            f'{body}</svg>')


def card(w: float, h: float, t: dict, r: float = 16) -> str:
    return (f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{r}" fill="{t["bg"]}" '
            f'stroke="{t["border"]}"/>')


def text(x: float, y: float, s: str, cls: str, size: float, fill: str, *, anchor: str = "start",
         ls: float = 0, extra: str = "", inner: str = "") -> str:
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    l = f' letter-spacing="{ls}"' if ls else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" font-size="{size}" fill="{fill}"{a}{l}'
            f'{extra}>{esc(s)}{inner}</text>')


def caps(x: float, y: float, s: str, fill: str, size: float = 11.5, **kw) -> str:
    """Versalitas falsas: mayúsculas pequeñas con tracking."""
    return text(x, y, s.upper(), "b", size, fill, ls=1.6, **kw)


# ── ANIMACIONES ────────────────────────────────────────────────────────────
def fade_up(begin: float, dy: float = 10, dur: float = .8) -> tuple[str, str]:
    """(apertura, cierre) de un <g> que aparece subiendo una vez al cargar."""
    return (f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur="{dur}s" '
            f'begin="{begin:.2f}s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" from="0 {dy}" to="0 0" '
            f'dur="{dur}s" begin="{begin:.2f}s" fill="freeze" calcMode="spline" keyTimes="0;1" '
            f'keySplines=".2 .7 .2 1"/>', "</g>")


def draw_line(x1: float, y1: float, x2: float, y2: float, stroke: str, begin: float,
              dur: float = 1.2, width: float = 1.5, dash: str = "") -> str:
    """Línea que se dibuja una vez de x1 a x2."""
    import math
    L = math.hypot(x2 - x1, y2 - y1)
    if dash:
        # línea discontinua: se revela con una máscara de opacidad por tramos
        return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" '
                f'stroke-width="{width}" stroke-dasharray="{dash}" opacity="0">'
                f'<animate attributeName="opacity" from="0" to="1" dur="{dur}s" '
                f'begin="{begin:.2f}s" fill="freeze"/></line>')
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-dasharray="{L:.1f} {L:.1f}" stroke-dashoffset="{L:.1f}">'
            f'<animate attributeName="stroke-dashoffset" from="{L:.1f}" to="0" dur="{dur}s" '
            f'begin="{begin:.2f}s" fill="freeze" calcMode="spline" keyTimes="0;1" '
            f'keySplines=".4 0 .2 1"/></line>')


def pulse_dot(cx: float, cy: float, r: float, color: str, dur: float = 2.4) -> str:
    """Punto con un anillo que se expande y se desvanece en bucle."""
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="1.2">'
            f'<animate attributeName="r" values="{r};{r * 3.2}" dur="{dur}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values=".7;0" dur="{dur}s" repeatCount="indefinite"/>'
            f'</circle><circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>')


def loop_window(attr: str, base: str, hi: str, start: float, length: float, T: float) -> str:
    """En bucle de T s: pasa de base a hi y vuelve dentro de [start, start+length]."""
    k = [0, start / T, (start + length * .3) / T, (start + length * .7) / T, (start + length) / T, 1]
    assert k[4] < 1, (start, length, T)
    return (f'<animate attributeName="{attr}" dur="{T}s" repeatCount="indefinite" '
            f'keyTimes="{";".join(f"{v:.4f}" for v in k)}" '
            f'values="{base};{base};{hi};{hi};{base};{base}"/>')
