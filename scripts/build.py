"""Genera todos los SVG del perfil en assets/light/ y assets/dark/.

    npm install          # fuentes y logos
    python scripts/build.py

El README usa <picture> para que GitHub elija la versión clara u oscura según
el tema de quien visita. Todos los textos están en el bloque CONTENIDO.
"""
from __future__ import annotations

import json
import math
import subprocess

from kit import (ROOT, THEMES, caps, card, document, draw_line, esc, fade_up, loop_window,
                 measure, pulse_dot, text, wrap)

# ── CONTENIDO ──────────────────────────────────────────────────────────────
NAME, SURNAME = "Pablo Alcolea", "Tórtola"
EYEBROW = "Data & Systems Engineering  ·  ETSIT – UPM"
TAGLINE = "Data engineering student working on LLM agents for smart-city data."
NOW = [
    "Erasmus+ semester at Wrocław University of Science and Technology",
    "Bachelor's thesis on an LLM agent for smart-city data",
    "Interested in AI, quantitative finance and defence technology",
]
FACTS = [
    ("Based in", "Madrid, Spain", False),
    ("Currently in", "Wrocław, Poland", True),
    ("Studying", "BSc Data & Systems Engineering", False),
    ("Languages", "Spanish · English C1 · French", False),
]
CONTACT = [("LinkedIn", "in/pablo-alcolea-tortola"), ("Email", "palcoleat@gmail.com"),
           ("GitHub", "Pablo-Alcolea")]

STACK = [
    ("Languages", [("Python", "python"), ("SQL", "g:db"), ("JavaScript", "javascript"),
                   ("TypeScript", "typescript"), ("HTML", "html5"), ("CSS", "css")]),
    ("Data & ML", [("pandas", "pandas"), ("NumPy", "numpy"), ("scikit-learn", "scikitlearn"),
                   ("XGBoost", "g:tree"), ("Matplotlib", "g:chart"), ("Jupyter", "jupyter"),
                   ("OpenCV", "opencv"), ("OpenAI API", "g:spark")]),
    ("Big data", [("Apache Spark", "apachespark"), ("Apache Kafka", "apachekafka"),
                  ("Apache Flink", "apacheflink"), ("MongoDB", "mongodb")]),
    ("Web & APIs", [("Flask", "flask"), ("FastAPI", "fastapi"), ("React", "react"),
                    ("Vite", "vite")]),
    ("Infra & tools", [("Docker", "docker"), ("Kubernetes", "kubernetes"),
                       ("Prometheus", "prometheus"), ("Grafana", "grafana"), ("Git", "git"),
                       ("Linux", "linux"), ("Wireshark", "wireshark"),
                       ("GnuPG", "gnuprivacyguard")]),
]

# (archivo, etiqueta, fecha, título, descripción, tecnologías, estado, enlace)
PROJECTS = [
    ("project-thesis", "Bachelor's thesis", "2026 – 27", "Smart-city LLM agent",
     "Design and implementation of an agent that answers natural-language questions about "
     "the mobility and energy data of a smart-city platform in Las Rozas, Madrid. It also "
     "involves migrating part of the existing platform.",
     ["LLM agents", "Mobility data", "Energy data"], "In progress", None),
    ("project-pipedream", "IndesIAhack 2025", "1st place", "PipeDream",
     "AI validator for engineering P&ID drawings. It finds the corrections marked by hand, "
     "checks each one with a vision model and returns a pass or fail report per change. "
     "Winner of the Técnicas Reunidas × Bravent challenge.",
     ["FastAPI", "OpenCV", "Azure OpenAI", "React"], "Winner",
     "https://github.com/Mveradc/PipeDream"),
    ("project-iot", "Coursework · UPM", "2025", "IoT monitoring on Kubernetes",
     "Simulated IoT sensors for several Madrid districts, deployed on a Kubernetes cluster "
     "and monitored end to end with Prometheus, Pushgateway and Grafana dashboards.",
     ["Kubernetes", "Docker", "Prometheus", "Grafana"], "Completed",
     "https://github.com/DRO98/k8s-iot-monitoring-madrid"),
    ("project-foodai", "Group project · Wrocław Tech", "2026", "FoodAI",
     "Web app that suggests recipes from what is already in your fridge, starting with the "
     "ingredients closest to expiry. Works offline, and the design comes from user interviews.",
     ["JavaScript", "PWA", "UX research"], "In progress",
     "https://github.com/Pablo-Alcolea/FoodAI"),
]

JOURNEY = [  # (año, lugar, texto, estado: done | now | next)
    ("2023", "Madrid", "Started the BSc in Data & Systems Engineering at ETSIT-UPM.", "done"),
    ("2025", "Madrid", "1st place in the Técnicas Reunidas × Bravent challenge at IndesIAhack.",
     "done"),
    ("2026", "Wrocław", "Erasmus+ semester at Wrocław University of Science and Technology.",
     "now"),
    ("2026 – 27", "Thesis", "Bachelor's thesis: an LLM agent for smart-city mobility and energy data.",
     "now"),
    ("Next", "Industry", "An internship in industry, then a master's abroad.", "next"),
]

SECTIONS = [("01", "Stack", "Tools I have worked with"),
            ("02", "Projects", "Selected work"),
            ("03", "Journey", "How I got here")]

W = 1200
PAD = 72

# ── ICONOS ─────────────────────────────────────────────────────────────────
GENERIC = {
    "db": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/>'
          '<path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M7 15l4-5 3 3 5-7"/>',
    "tree": '<circle cx="12" cy="4" r="2.2"/><circle cx="5" cy="19" r="2.2"/>'
            '<circle cx="12" cy="19" r="2.2"/><circle cx="19" cy="19" r="2.2"/>'
            '<path d="M12 6.2v10.6M12 10l-7 6.8M12 10l7 6.8"/>',
    "spark": '<path d="M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2z"/>',
}


def simple_icons(slugs: list[str]) -> dict[str, str]:
    js = ("const si=require('simple-icons');const o={};for(const s of process.argv.slice(1)){"
          "const i=si['si'+s[0].toUpperCase()+s.slice(1)];if(!i)throw new Error('falta '+s);"
          "o[s]=i.path}console.log(JSON.stringify(o))")
    r = subprocess.run(["node", "-e", js, *slugs], cwd=ROOT, check=True, capture_output=True,
                       text=True)
    return json.loads(r.stdout)


ICONS = simple_icons([s for _, items in STACK for _, s in items if not s.startswith("g:")])


def icon(slug: str, x: float, y: float, size: float, color: str, inner_anim: str = "") -> str:
    s = size / 24
    if slug.startswith("g:"):
        return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.4f})" stroke="{color}" '
                f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none">'
                f'{inner_anim.replace("fill", "stroke")}{GENERIC[slug[2:]]}</g>')
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.4f})" fill="{color}">'
            f'{inner_anim}<path d="{ICONS[slug]}"/></g>')


# ── CABECERA ───────────────────────────────────────────────────────────────
def build_header(t: dict) -> str:
    H = 400
    p = [card(W, H, t)]
    a = p.append
    divider = 790

    o, c = fade_up(.1)
    a(o + caps(PAD, 92, EYEBROW, t["accent"], 12.5) + c)

    # nombre: lo ajusto para que quepa a la izquierda del divisor
    size = 88
    while measure(NAME + " " + SURNAME, "s", size) > divider - PAD - 50:
        size -= 2
    w1 = measure(NAME + " ", "s", size)
    o, c = fade_up(.25, 16, 1.0)
    a(o + text(PAD - 2, 178, NAME, "s", size, t["ink"], ls=-.5)
      + text(PAD - 2 + w1, 178, SURNAME, "si", size, t["muted"], ls=-.5) + c)
    a(draw_line(PAD, 208, PAD + 64, 208, t["accent"], .9, 1.0, 2))

    o, c = fade_up(1.0)
    a(o + text(PAD, 252, TAGLINE, "r", 19, t["body"]) + c)

    # «Now»: tres frases que se van alternando con un fundido
    o, c = fade_up(1.2)
    a(o + pulse_dot(PAD + 4, 287, 3.5, t["accent"]) + caps(PAD + 18, 291, "Now", t["accent"], 11.5))
    T, show, fade = 15.0, 5.0, .6
    for i, s in enumerate(NOW):
        t0 = i * show
        ks = [0, t0, t0 + fade, t0 + show - fade, t0 + show, T]
        vs = [0, 0, 1, 1, 0, 0]
        if i == 0:  # la primera ya está visible al empezar
            ks, vs = [0, show - fade, show, T - fade, T], [1, 1, 0, 0, 1]
        a(text(PAD + 64, 291.5, s, "r", 15, t["ink"],
               extra=' opacity="0"' if i else "",
               inner=f'<animate attributeName="opacity" dur="{T}s" repeatCount="indefinite" '
                     f'keyTimes="{";".join(f"{k / T:.4f}" for k in ks)}" '
                     f'values="{";".join(map(str, vs))}"/>'))
    a(c)

    # contacto
    a(draw_line(PAD, 326, divider - 48, 326, t["hair"], 1.3, 1.2, 1))
    o, c = fade_up(1.5)
    a(o)
    x = PAD
    for label, val in CONTACT:
        a(caps(x, 362, label, t["muted"], 10.5))
        x += measure(label.upper(), "b", 10.5, 1.6) + 10
        a(text(x, 362, val, "m", 14, t["ink"]))
        x += measure(val, "m", 14) + 30
    assert x < divider, "el contacto no cabe"
    a(c)

    # columna derecha
    a(draw_line(divider, 64, divider, H - 64, t["hair"], .6, 1.4, 1))
    fx = divider + 48
    for i, (label, val, live) in enumerate(FACTS):
        y = 100 + i * 66
        o, c = fade_up(.8 + i * .15)
        a(o + caps(fx, y, label, t["muted"], 10.5) + text(fx, y + 25, val, "m", 16.5, t["ink"]))
        if live:
            a(pulse_dot(fx + measure(val, "m", 16.5) + 14, y + 19.5, 3.5, t["accent"]))
        a(c)
        assert fx + measure(val, "m", 16.5) < W - 40, val
    return document(W, H, f"{NAME} {SURNAME} — {TAGLINE}", "".join(p))


# ── TÍTULOS DE SECCIÓN ─────────────────────────────────────────────────────
def build_title(t: dict, num: str, name: str, aside: str) -> str:
    H = 110
    p = []
    a = p.append
    o, c = fade_up(.1)
    a(o + text(0, 72, num, "b", 14, t["accent"], ls=1.5)
      + text(36, 72, name, "s", 46, t["ink"], ls=-.3)
      + text(W, 72, aside, "si", 21, t["muted"], anchor="end") + c)
    a(f'<line x1="0" y1="96" x2="{W}" y2="96" stroke="{t["hair"]}"/>')
    a(draw_line(0, 96, 120, 96, t["accent"], .3, 1.1, 1.5))
    return document(W, H, f"{num} {name}", "".join(p))


# ── 01 STACK ───────────────────────────────────────────────────────────────
def build_stack(t: dict) -> str:
    col_w = (W - 2 * PAD) / len(STACK)
    row = 36
    top = 70
    H = int(top + 44 + max(len(i) for _, i in STACK) * row + 40)
    p = [card(W, H, t)]
    a = p.append
    n = 0
    total = sum(len(i) for _, i in STACK)
    T = 14.0
    for ci, (group, items) in enumerate(STACK):
        x = PAD + ci * col_w
        o, c = fade_up(.1 + ci * .08)
        a(o + caps(x, top, group, t["accent"], 11) + c)
        a(draw_line(x, top + 16, x + col_w - 28, top + 16, t["hair"], .2 + ci * .08, .9, 1))
        for ri, (name, slug) in enumerate(items):
            y = top + 50 + ri * row
            o, c = fade_up(.35 + n * .035, 8, .6)
            # en bucle, cada tecnología se tiñe un momento del color de acento
            st = 2.0 + n * (9.0 / total)
            anim = loop_window("fill", t["body"], t["accent"], st, 1.4, T)
            a(o + icon(slug, x, y - 13, 16, t["body"], anim)
              + text(x + 28, y, name, "r", 15.5, t["ink"],
                     inner=loop_window("fill", t["ink"], t["accent"], st, 1.4, T)) + c)
            n += 1
    names = ", ".join(n for _, i in STACK for n, _ in i)
    return document(W, H, f"Stack: {names}", "".join(p))


# ── 02 PROYECTOS ───────────────────────────────────────────────────────────
def build_project(t: dict, pr: tuple, idx: int) -> str:
    _, label, date, title, desc, tech, status, link = pr
    CW, CH, P = 588, 330, 40
    p = [card(CW, CH, t)]
    a = p.append
    d = .1 + idx * .15
    o, c = fade_up(d, 12, .9)
    a(o)
    a(caps(P, 62, label, t["accent"], 11))
    a(text(CW - P, 62, date, "m", 13, t["muted"], anchor="end"))
    a(text(P - 1, 116, title, "s", 38, t["ink"], ls=-.3))
    lines = wrap(desc, "r", 15, CW - 2 * P)
    assert len(lines) <= 4, (title, lines)
    for k, ln in enumerate(lines):
        a(text(P, 156 + k * 24, ln, "r", 15, t["body"]))
    a(f'<line x1="{P}" y1="{CH - 74}" x2="{CW - P}" y2="{CH - 74}" stroke="{t["hair"]}"/>')
    a(caps(P, CH - 40, "  ·  ".join(tech), t["muted"], 10.5))
    # estado
    sw = measure(status, "m", 12.5) + 30
    sx = CW - P - sw - (30 if link else 0)
    a(f'<rect x="{sx:.1f}" y="{CH - 57}" width="{sw:.1f}" height="26" rx="13" fill="{t["soft"]}"/>')
    if status == "In progress":
        a(pulse_dot(sx + 13, CH - 44, 3, t["accent"], 2.0))
    else:
        a(f'<circle cx="{sx + 13}" cy="{CH - 44}" r="3" fill="{t["accent"]}"/>')
    a(text(sx + 22, CH - 39.5, status, "m", 12.5, t["accent"]))
    if link:
        ax, ay = CW - P - 8, CH - 44
        a(f'<g stroke="{t["ink"]}" stroke-width="1.6" stroke-linecap="round" '
          f'stroke-linejoin="round"><path d="M{ax - 5},{ay + 5} L{ax + 5},{ay - 5} '
          f'M{ax - 3},{ay - 5} L{ax + 5},{ay - 5} L{ax + 5},{ay + 3}"/>'
          f'<animateTransform attributeName="transform" type="translate" '
          f'values="0 0;0 0;2.5 -2.5;0 0" keyTimes="0;.8;.9;1" dur="4s" '
          f'begin="{idx * .7:.1f}s" repeatCount="indefinite"/></g>')
    a(c)
    # línea de acento arriba que se dibuja al cargar
    a(draw_line(P, 1, P + 90, 1, t["accent"], d + .4, 1.0, 2))
    return document(CW, CH, f"{title} — {label}, {date}. {desc}", "".join(p))


# ── 03 JOURNEY ─────────────────────────────────────────────────────────────
def build_journey(t: dict) -> str:
    H = 292
    p = [card(W, H, t)]
    a = p.append
    n = len(JOURNEY)
    x0, x1 = PAD + 6, W - PAD
    step = (x1 - x0 - 190) / (n - 1)
    xs = [x0 + i * step for i in range(n)]
    ly = 132
    last_done = max(i for i, j in enumerate(JOURNEY) if j[3] != "next")

    # línea: tramo hecho (se dibuja) y tramo futuro (discontinuo)
    a(f'<line x1="{x0}" y1="{ly}" x2="{x1}" y2="{ly}" stroke="{t["hair"]}" stroke-width="1"/>')
    a(draw_line(x0, ly, xs[last_done], ly, t["accent"], .3, 2.2, 1.5))
    a(draw_line(xs[last_done], ly, x1, ly, t["dot"], 2.4, .8, 1.5, dash="4 6"))
    # un punto que recorre el tramo hecho una y otra vez
    a(f'<circle r="3" fill="{t["accent"]}" opacity="0">'
      f'<animateMotion path="M{x0},{ly} L{xs[last_done]},{ly}" dur="5s" begin="3s" '
      f'repeatCount="indefinite"/>'
      f'<animate attributeName="opacity" values="0;.9;.9;0" keyTimes="0;.1;.85;1" dur="5s" '
      f'begin="3s" repeatCount="indefinite"/></circle>')

    for i, (year, place, desc, state) in enumerate(JOURNEY):
        x = xs[i]
        d = .4 + i * (2.0 / (n - 1))
        # hito
        if state == "next":
            a(f'<circle cx="{x}" cy="{ly}" r="0" fill="{t["bg"]}" stroke="{t["muted"]}" '
              f'stroke-width="1.5"><animate attributeName="r" from="0" to="6" dur=".5s" '
              f'begin="{d:.2f}s" fill="freeze"/></circle>')
        else:
            if state == "now":
                a(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur=".3s" '
                  f'begin="{d + .4:.2f}s" fill="freeze"/>{pulse_dot(x, ly, 6, t["accent"], 2.6)}</g>')
            a(f'<circle cx="{x}" cy="{ly}" r="0" fill="{t["accent"]}" stroke="{t["bg"]}" '
              f'stroke-width="3"><animate attributeName="r" values="0;8.5;7" keyTimes="0;.7;1" '
              f'dur=".5s" begin="{d:.2f}s" fill="freeze"/></circle>')
        o, c = fade_up(d + .1, 10, .8)
        col = t["muted"] if state == "next" else t["ink"]
        a(o + text(x - 2, ly - 30, year, "si" if state == "next" else "s", 34, col))
        a(caps(x, ly + 40, place, t["accent"] if state != "next" else t["muted"], 10.5))
        for k, ln in enumerate(wrap(desc, "r", 14.5, 178)):
            a(text(x, ly + 68 + k * 22, ln, "r", 14.5, t["body"]))
        a(c)
        assert len(wrap(desc, "r", 14.5, 178)) <= 4, desc
    return document(W, H, "Journey: " + " · ".join(f"{y} {d}" for y, _, d, _ in JOURNEY),
                    "".join(p))


# ── SALIDA ─────────────────────────────────────────────────────────────────
def main() -> None:
    for theme, t in THEMES.items():
        out = ROOT / "assets" / theme
        out.mkdir(parents=True, exist_ok=True)
        files = {"header.svg": build_header(t), "stack.svg": build_stack(t),
                 "journey.svg": build_journey(t)}
        for num, name, aside in SECTIONS:
            files[f"title-{num}.svg"] = build_title(t, num, name, aside)
        for i, pr in enumerate(PROJECTS):
            files[f"{pr[0]}.svg"] = build_project(t, pr, i)
        for fname, svg in files.items():
            (out / fname).write_text(svg, encoding="utf-8")
        size = sum((out / f).stat().st_size for f in files) / 1024
        print(f"{theme}: {len(files)} SVG, {size:.0f} KB")


if __name__ == "__main__":
    main()
