#!/usr/bin/env python3
"""
Generador de perfil de GitHub hecho de "cuadritos de contribuciones".

Crea SVG animados (modo oscuro y claro) y el README.md:
  - Tu nombre se enciende cuadro por cuadro, como la grafica de contribuciones.
  - Tu foto aparece como cuadritos verdes y luego se transforma en pixeles a color.
  - Cada seccion se arma sola (titulos en cuadritos, terminal que se escribe, chips).

Uso:
    python generate.py

Edita config.json para cambiar tus datos. Pon tu foto como foto.jpg (cuadrada de
preferencia) junto a este archivo; si no existe, se usan tus iniciales.
Requiere Pillow solo para la foto:  pip install pillow
"""
import html
import json
import math
import random
import textwrap
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
PREFIX = "perfil-"  # todos los archivos nuevos llevan este prefijo

THEMES = {
    "dark": dict(
        levels=["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
        glow="#aff5b4", text="#e6edf3", muted="#7d8590",
        card="#0d1117", border="#30363d", accent="#3fb950",
    ),
    "light": dict(
        levels=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
        glow="#0a3d1c", text="#1f2328", muted="#59636e",
        card="#ffffff", border="#d0d7de", accent="#1a7f37",
    ),
}
FONT_UI = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
FONT_MONO = "ui-monospace,SFMono-Regular,Consolas,'Liberation Mono',Menlo,monospace"

# Fuente de 5x7 pixeles (cada letra son 7 filas de 5 cuadritos).
GLYPHS = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 10001 11001 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
    "-": "00000 00000 00000 11111 00000 00000 00000",
    ".": "00000 00000 00000 00000 00000 00000 00100",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    "?": "01110 10001 00001 00010 00100 00000 00100",
}


# ----------------------------------------------------------------- utilidades
def esc(s):
    return html.escape(str(s), quote=True)


def clean(text):
    """Quita acentos y deja solo caracteres que existen en la fuente."""
    t = unicodedata.normalize("NFKD", text)
    t = "".join(c for c in t if not unicodedata.combining(c)).upper()
    return "".join(c if c in GLYPHS else " " for c in t)


def text_bitmap(text):
    pts, x = set(), 0
    for ch in clean(text):
        for y, row in enumerate(GLYPHS[ch].split()):
            for i, bit in enumerate(row):
                if bit == "1":
                    pts.add((x + i, y))
        x += 6
    return max(x - 1, 0), pts


def svg(w, h, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="{esc(title)}">'
        f"<title>{esc(title)}</title>{body}</svg>\n"
    )


def hexrgb(rgb):
    return "#%02x%02x%02x" % tuple(int(v) for v in rgb)


# ------------------------------------------------ grafica de contribuciones
def grid_svg(text, theme, *, cell=11, gap=3, min_cols=53, pad=2, align="center",
             density=(0.72, 0.22), caption=None, legend=False, start=0.3,
             step=0.045, seed=7, shimmer=True):
    """Texto escrito con cuadritos de contribuciones que se encienden en orden."""
    t = THEMES[theme]
    L = t["levels"]
    if theme == "light":  # en fondo blanco el ruido verde tapa las letras
        density = (1 - (1 - density[0]) * 0.4, density[1] * 0.4)
    tw, pts = text_bitmap(text)
    cols = max(min_cols, tw + 2 * pad)
    x0 = (cols - tw) // 2 if align == "center" else pad
    lit = {(x + x0, y) for x, y in pts}
    pitch = cell + gap
    rows = 7
    foot = 26 if (caption or legend) else 0
    W, H = cols * pitch - gap, rows * pitch - gap + foot
    rng = random.Random(seed)
    end = start + tw * step + 0.6
    reveal = start + tw * step
    out = []
    for c in range(cols):
        for r in range(rows):
            x, y = c * pitch, r * pitch
            anim = ""
            if (c, r) in lit:
                b = start + (c - x0) * step + r * 0.012
                anim = (f'<animate attributeName="fill" values="{L[0]};{t["glow"]};{L[4]}" '
                        f'keyTimes="0;0.45;1" begin="{b:.3f}s" dur="0.35s" fill="freeze"/>')
                if shimmer:
                    sb = end + (c - x0) * 0.035
                    anim += (f'<animate attributeName="fill" '
                             f'values="{L[4]};{L[4]};{L[3]};{t["glow"]};{L[4]};{L[4]}" '
                             f'keyTimes="0;0.40;0.46;0.52;0.58;1" begin="{sb:.3f}s" '
                             f'dur="6s" repeatCount="indefinite"/>')
            else:
                roll = rng.random()
                lvl = 0 if roll < density[0] else (1 if roll < density[0] + density[1] else 2)
                if lvl:
                    b = rng.uniform(0.05, max(reveal, 0.4))
                    anim = (f'<animate attributeName="fill" to="{L[lvl]}" begin="{b:.3f}s" '
                            f'dur="0.4s" fill="freeze"/>')
            out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" '
                       f'fill="{L[0]}">{anim}</rect>')
    fy = rows * pitch - gap + 19
    if caption:
        out.append(f'<text x="0" y="{fy}" font-family="{FONT_UI}" font-size="12" '
                   f'fill="{t["muted"]}">{esc(caption)}</text>')
    if legend:
        sq, sg = 10, 3
        right = W - 30
        lx = right - 5 * (sq + sg)
        out.append(f'<text x="{W}" y="{fy}" text-anchor="end" font-family="{FONT_UI}" '
                   f'font-size="12" fill="{t["muted"]}">Más</text>')
        out.append(f'<text x="{lx - 6}" y="{fy}" text-anchor="end" font-family="{FONT_UI}" '
                   f'font-size="12" fill="{t["muted"]}">Menos</text>')
        for i in range(5):
            out.append(f'<rect x="{lx + i * (sq + sg)}" y="{fy - 10}" width="{sq}" '
                       f'height="{sq}" rx="2" fill="{L[i]}"/>')
    return svg(W, H, "".join(out), text)


# --------------------------------------------------------------- foto pixeles
def load_pixels(cfg, n):
    path = ROOT / cfg.get("foto", "foto.jpg")
    if path.exists():
        try:
            from PIL import Image, ImageOps
            img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
            crop = cfg.get("recorte_foto")  # {"x":..,"y":..,"lado":..} en pixeles de la foto
            if crop:
                s, left, top = crop["lado"], crop["x"], crop["y"]
            else:
                s = min(img.size)
                left, top = (img.width - s) // 2, (img.height - s) // 2
            img = img.crop((left, top, left + s, top + s)).resize((n, n), Image.BOX)
            px = img.load()
            print(f"  foto: {path.name} -> {n}x{n} pixeles")
            return [[px[x, y] for x in range(n)] for y in range(n)], True
        except ImportError:
            print("  (Pillow no instalado: pip install pillow) -> uso iniciales")
    else:
        print(f"  no encontre {path.name} -> uso tus iniciales")
    # Respaldo: iniciales en cuadritos sobre un degradado
    tw, pts = text_bitmap(cfg.get("iniciales", "ME"))
    scale = 2
    ox, oy = (n - tw * scale) // 2, (n - 7 * scale) // 2
    big = {(ox + x * scale + i, oy + y * scale + j)
           for x, y in pts for i in range(scale) for j in range(scale)}
    grid = []
    for y in range(n):
        row = []
        for x in range(n):
            if (x, y) in big:
                row.append((235, 255, 240))
            else:
                k = (x + y) / (2 * n)
                row.append((int(14 + 30 * k), int(68 + 90 * k), int(41 + 40 * k)))
        grid.append(row)
    return grid, False


def avatar_svg(cfg, theme, pixels, *, cell=7, gap=1, seed=3):
    t = THEMES[theme]
    L = t["levels"]
    n = len(pixels)
    pitch = cell + gap
    W = n * pitch - gap
    rng = random.Random(seed)
    c = (n - 1) / 2
    out = []
    for y in range(n):
        for x in range(n):
            d = math.hypot(x - c, y - c)
            if d > n / 2 - 0.3:
                continue  # recorte circular
            rgb = pixels[y][x]
            lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255
            if theme == "light":
                lum = 1 - lum
            lvl = 1 + min(3, int(lum * 4))
            b1 = 0.1 + d / (n / 2) * 1.1 + rng.random() * 0.15
            b2 = 1.9 + (x + y) / (2 * n) * 1.3
            out.append(
                f'<rect x="{x * pitch}" y="{y * pitch}" width="{cell}" height="{cell}" '
                f'rx="1.5" fill="{L[lvl]}" opacity="0">'
                f'<animate attributeName="opacity" to="1" begin="{b1:.2f}s" dur="0.25s" fill="freeze"/>'
                f'<animate attributeName="fill" to="{hexrgb(rgb)}" begin="{b2:.2f}s" dur="0.45s" fill="freeze"/>'
                f"</rect>")
    return svg(W, W, "".join(out), f"Foto de {cfg['nombre'].title()} en pixeles")


# ---------------------------------------------------- texto que se escribe
def typing_svg(lines, theme, *, width=840, size=15, line_h=28, card=True,
               label="~/sobre-mi", start=0.4, cps=38, center=False, title="texto"):
    t = THEMES[theme]
    cw = size * 0.6
    top = 52 if card else 6
    H = top + len(lines) * line_h + (18 if card else 4)
    out, defs = [], []
    if card:
        out.append(f'<rect x="0.5" y="0.5" width="{width - 1}" height="{H - 1}" rx="10" '
                   f'fill="{t["card"]}" stroke="{t["border"]}"/>')
        for i, col in enumerate(t["levels"][2:]):
            out.append(f'<rect x="{18 + i * 18}" y="16" width="11" height="11" rx="2" fill="{col}"/>')
        out.append(f'<text x="{width / 2}" y="26" text-anchor="middle" font-family="{FONT_MONO}" '
                   f'font-size="12" fill="{t["muted"]}">{esc(label)}</text>')
        out.append(f'<line x1="0" y1="40" x2="{width}" y2="40" stroke="{t["border"]}"/>')
    tcur = start
    last = None
    for i, line in enumerate(lines):
        y = top + i * line_h + size
        prefix = "> " if card else ""
        full = prefix + line
        w = len(full) * cw + 6
        dur = max(0.3, len(full) / cps)
        cid = f"c{i}"
        if center:
            cx = width / 2
            defs.append(
                f'<clipPath id="{cid}"><rect x="{cx}" y="{y - size - 4}" width="0" height="{line_h}">'
                f'<animate attributeName="x" to="{cx - w / 2:.1f}" begin="{tcur:.2f}s" dur="{dur:.2f}s" fill="freeze"/>'
                f'<animate attributeName="width" to="{w:.1f}" begin="{tcur:.2f}s" dur="{dur:.2f}s" fill="freeze"/>'
                f"</rect></clipPath>")
            out.append(f'<text x="{cx}" y="{y}" text-anchor="middle" clip-path="url(#{cid})" '
                       f'font-family="{FONT_MONO}" font-size="{size}" fill="{t["text"]}">{esc(line)}</text>')
            last = (cx + w / 2 - 4, y)
        else:
            x = 24
            defs.append(
                f'<clipPath id="{cid}"><rect x="{x}" y="{y - size - 4}" width="0" height="{line_h}">'
                f'<animate attributeName="width" to="{w:.1f}" begin="{tcur:.2f}s" dur="{dur:.2f}s" fill="freeze"/>'
                f"</rect></clipPath>")
            out.append(f'<text x="{x}" y="{y}" clip-path="url(#{cid})" font-family="{FONT_MONO}" '
                       f'font-size="{size}" fill="{t["text"]}" xml:space="preserve">'
                       f'<tspan fill="{t["accent"]}">{esc(prefix)}</tspan>{esc(line)}</text>')
            last = (x + len(full) * cw + 4, y)
        tcur += dur + 0.25
    if last:
        out.append(f'<rect x="{last[0]:.1f}" y="{last[1] - size + 2}" width="{cw:.1f}" height="{size}" '
                   f'fill="{t["accent"]}" opacity="0"><animate attributeName="opacity" '
                   f'values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" begin="{tcur:.2f}s" '
                   f'repeatCount="indefinite"/></rect>')
    return svg(width, H, f"<defs>{''.join(defs)}</defs>{''.join(out)}", title)


def header_svg(text, theme):
    """Titulo de seccion en cuadritos (tamano natural para que se vea nitido)."""
    return grid_svg(text, theme, cell=5, gap=2, min_cols=0, pad=0, align="left",
                    density=(1, 0), shimmer=False, start=0.1, step=0.025)


def button_svg(label, color, theme, *, delay=0.3):
    """Boton propio (no depende de servicios externos)."""
    t = THEMES[theme]
    size = 14
    w = int(len(label) * size * 0.68 + 78)
    h = 40
    icon = "".join(
        f'<rect x="{14 + (i % 3) * 5}" y="{12 + (i // 3) * 5}" width="4" height="4" rx="1" fill="{color}" '
        f'opacity="0.35"><animate attributeName="opacity" values="0.35;1;0.35" dur="1.6s" '
        f'begin="{delay + i * 0.12:.2f}s" repeatCount="indefinite"/></rect>'
        for i in range(9))
    body = (f'<g opacity="0"><animate attributeName="opacity" to="1" begin="{delay:.2f}s" dur="0.3s" fill="freeze"/>'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="8" fill="{t["card"]}" stroke="{color}"/>'
            f'{icon}'
            f'<text x="40" y="25" font-family="{FONT_UI}" font-size="{size}" font-weight="700" '
            f'letter-spacing="1" fill="{t["text"]}">{esc(label)}</text>'
            f'<text x="{w - 16}" y="25" text-anchor="end" font-family="{FONT_UI}" font-size="{size}" '
            f'font-weight="700" fill="{color}">→</text></g>')
    return svg(w, h, body, label)


# ------------------------------------------------------------- chips stack
def chips_svg(items, theme, *, width=600, start=0.2, step=0.11):
    t = THEMES[theme]
    L = t["levels"]
    h, gx, gy, size = 34, 10, 10, 14
    x = y = 0
    out = []
    for i, name in enumerate(items):
        w = int(len(name) * size * 0.6 + 44)
        if x + w > width and x > 0:
            x, y = 0, y + h + gy
        b = start + i * step
        col = L[2 + i % 3]
        out.append(
            f'<g opacity="0"><animate attributeName="opacity" to="1" begin="{b:.2f}s" dur="0.3s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" from="0 10" to="0 0" '
            f'begin="{b:.2f}s" dur="0.3s" fill="freeze"/>'
            f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{w - 1}" height="{h - 1}" rx="8" '
            f'fill="{t["card"]}" stroke="{t["border"]}"/>'
            f'<rect x="{x + 14}" y="{y + 12}" width="10" height="10" rx="2" fill="{col}"/>'
            f'<text x="{x + 32}" y="{y + 22}" font-family="{FONT_UI}" font-size="{size}" '
            f'fill="{t["text"]}">{esc(name)}</text></g>')
        x += w + gx
    H = y + h + 2
    return svg(width, H, "".join(out), "Mi stack: " + ", ".join(items))


# ----------------------------------------------------------- proyecto card
def project_svg(p, theme, *, width=840, seed=11):
    t = THEMES[theme]
    L = t["levels"]
    rng = random.Random(seed)
    lines = textwrap.wrap(p["descripcion"], 88)[:3]
    H = 96 + len(lines) * 22 + 40
    out = [f'<rect x="0.5" y="0.5" width="{width - 1}" height="{H - 1}" rx="10" '
           f'fill="{t["card"]}" stroke="{t["border"]}"/>']
    out.append(f'<rect x="24" y="24" width="14" height="14" rx="3" fill="{L[4]}"/>')
    out.append(f'<text x="48" y="36" font-family="{FONT_UI}" font-size="18" font-weight="600" '
               f'fill="{t["accent"]}">{esc(p["nombre"])}</text>')
    out.append(f'<text x="{width - 24}" y="36" text-anchor="end" font-family="{FONT_MONO}" '
               f'font-size="12" fill="{t["muted"]}">{esc(p.get("repo", ""))}</text>')
    for i, ln in enumerate(lines):
        out.append(f'<text x="24" y="{72 + i * 22}" font-family="{FONT_UI}" font-size="14" '
                   f'fill="{t["muted"]}">{esc(ln)}</text>')
    # stack del proyecto
    sx, sy = 24, 72 + len(lines) * 22 + 8
    for i, s in enumerate(p.get("stack", [])):
        w = int(len(s) * 12 * 0.6 + 22)
        out.append(f'<rect x="{sx}" y="{sy}" width="{w}" height="22" rx="11" fill="{L[1]}" '
                   f'opacity="0"><animate attributeName="opacity" to="1" begin="{0.6 + i * 0.15:.2f}s" '
                   f'dur="0.3s" fill="freeze"/></rect>')
        out.append(f'<text x="{sx + w / 2}" y="{sy + 15}" text-anchor="middle" font-family="{FONT_UI}" '
                   f'font-size="12" fill="{t["text"]}" opacity="0"><animate attributeName="opacity" '
                   f'to="1" begin="{0.6 + i * 0.15:.2f}s" dur="0.3s" fill="freeze"/>{esc(s)}</text>')
        sx += w + 8
    # tira de actividad que se va llenando
    n = 52
    pitch = (width - 48) / n
    y = H - 26
    for i in range(n):
        lvl = rng.choice([0, 1, 1, 2, 2, 3, 4])
        out.append(f'<rect x="{24 + i * pitch:.1f}" y="{y}" width="{pitch - 3:.1f}" height="10" rx="2" '
                   f'fill="{L[0]}"><animate attributeName="fill" to="{L[lvl]}" '
                   f'begin="{1.0 + i * 0.03:.2f}s" dur="0.3s" fill="freeze"/></rect>')
    return svg(width, H, "".join(out), f"Proyecto destacado: {p['nombre']}")


# ------------------------------------------------------ estadisticas reales
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def _get(url, as_json=True):
    import os
    import urllib.request
    headers = {"User-Agent": "perfil-animado-generator"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        data = r.read().decode("utf-8")
    return json.loads(data) if as_json else data


def fetch_stats(user):
    """Lee tus datos PUBLICOS de GitHub. Si no hay internet usa stats-cache.json."""
    import datetime as dt
    import re
    cache = ROOT / "stats-cache.json"
    try:
        u = _get(f"https://api.github.com/users/{user}")
        repos = _get(f"https://api.github.com/users/{user}/repos?per_page=100&type=owner")
        page = _get(f"https://github.com/users/{user}/contributions", as_json=False)
    except Exception as e:  # sin red: usa la ultima copia
        if cache.exists():
            print(f"  (sin conexion a GitHub: {e}) -> uso stats-cache.json")
            return json.loads(cache.read_text(encoding="utf-8"))
        raise
    # calendario de contribuciones: fecha, nivel y numero exacto
    tips = {}
    for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)<', page):
        n = re.match(r"\s*(\d[\d,]*)\s+contribution", m.group(2))
        tips[m.group(1)] = int(n.group(1).replace(",", "")) if n else 0
    days = []
    for m in re.finditer(r'<td[^>]*?data-date="([\d-]+)"[^>]*?id="([^"]+)"[^>]*?data-level="(\d)"', page):
        days.append([m.group(1), int(m.group(3)), tips.get(m.group(2), 0)])
    days.sort()
    # rachas
    longest = cur = 0
    for _, _, c in days:
        cur = cur + 1 if c > 0 else 0
        longest = max(longest, cur)
    streak = 0
    rev = days[::-1]
    if rev and rev[0][2] == 0:
        rev = rev[1:]  # hoy todavia no cuenta si no hay contribuciones
    for _, _, c in rev:
        if c == 0:
            break
        streak += 1
    own = [r for r in repos if not r.get("fork")]
    langs = {}
    for r in own:
        if r.get("language"):
            langs[r["language"]] = langs.get(r["language"], 0) + 1
    data = {
        "usuario": user,
        "desde": u["created_at"][:4],
        "repos": u.get("public_repos", len(own)),
        "estrellas": sum(r.get("stargazers_count", 0) for r in own),
        "seguidores": u.get("followers", 0),
        "contribuciones": sum(d[2] for d in days),
        "dias_activos": sum(1 for d in days if d[2] > 0),
        "racha_actual": streak,
        "racha_mayor": longest,
        "lenguaje": max(langs, key=langs.get) if langs else "—",
        "lenguajes": fetch_languages(user, repos),
        "dias": days,
        "actualizado": dt.date.today().isoformat(),
    }
    cache.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(f"  GitHub: {data['contribuciones']} contribuciones, {data['repos']} repos, "
          f"{data['estrellas']} estrellas")
    return data


def counter(x, y, value, t, begin, *, size=30, anchor="start", steps=14, dur=1.2):
    """Numero que cuenta desde 0 hasta value."""
    if not isinstance(value, int):
        return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT_UI}" '
                f'font-size="{size}" font-weight="700" fill="{t["text"]}" opacity="0">'
                f'<set attributeName="opacity" to="1" begin="{begin:.2f}s"/>{esc(value)}</text>')
    steps = max(1, min(steps, value))
    out = []
    for k in range(steps + 1):
        v = round(value * k / steps)
        tb = begin + dur * k / steps
        vis = (f'<set attributeName="opacity" to="1" begin="{tb:.2f}s" dur="{dur / steps:.3f}s"/>'
               if k < steps else f'<set attributeName="opacity" to="1" begin="{tb:.2f}s"/>')
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FONT_UI}" '
                   f'font-size="{size}" font-weight="700" fill="{t["text"]}" opacity="0">'
                   f'{vis}{v:,}</text>')
    return "".join(out)


def stats_svg(s, theme, *, width=840):
    t = THEMES[theme]
    L = t["levels"]
    pad = 24
    out = []
    tiles = [
        ("Contribuciones", s["contribuciones"], "último año"),
        ("Días activos", s["dias_activos"], "último año"),
        ("Racha más larga", s["racha_mayor"], "días seguidos"),
        ("Repositorios", s["repos"], "públicos"),
        ("Estrellas", s["estrellas"], "recibidas"),
        ("Lenguaje principal", s["lenguaje"], f"en GitHub desde {s['desde']}"),
    ]
    cols, tg = 3, 12
    tw = (width - 2 * pad - (cols - 1) * tg) / cols
    th = 92
    top = 58
    for i, (label, val, sub) in enumerate(tiles):
        cx = pad + (i % cols) * (tw + tg)
        cy = top + (i // cols) * (th + tg)
        b = 0.2 + i * 0.15
        out.append(
            f'<g opacity="0"><animate attributeName="opacity" to="1" begin="{b:.2f}s" dur="0.3s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" from="0 8" to="0 0" '
            f'begin="{b:.2f}s" dur="0.3s" fill="freeze"/>'
            f'<rect x="{cx + 0.5:.1f}" y="{cy + 0.5}" width="{tw - 1:.1f}" height="{th - 1}" rx="8" '
            f'fill="{t["card"]}" stroke="{t["border"]}"/>'
            f'<rect x="{cx + 16:.1f}" y="{cy + 16}" width="10" height="10" rx="2" fill="{L[2 + i % 3]}"/>'
            f'<text x="{cx + 34:.1f}" y="{cy + 25}" font-family="{FONT_UI}" font-size="13" '
            f'fill="{t["muted"]}">{esc(label)}</text>'
            f'<text x="{cx + 16:.1f}" y="{cy + 80}" font-family="{FONT_UI}" font-size="12" '
            f'fill="{t["muted"]}">{esc(sub)}</text></g>')
        size = 30 if isinstance(val, int) else 24
        out.append(counter(cx + 16, cy + 61, val, t, b + 0.2, size=size))
    # calendario real de contribuciones
    days = s["dias"]
    gy = top + 2 * (th + tg) + 34
    cell, gap = 11, 3
    pitch = cell + gap
    weeks = []
    import datetime as dt
    for d, lvl, c in days:
        dd = dt.date.fromisoformat(d)
        wd = (dd.weekday() + 1) % 7  # domingo = 0, como GitHub
        if wd == 0 or not weeks:
            weeks.append([])
        weeks[-1].append((dd, wd, lvl, c))
    weeks = weeks[-53:]
    gw = len(weeks) * pitch - gap
    gx = (width - gw) / 2
    out.append(f'<text x="{pad}" y="{gy - 22}" font-family="{FONT_UI}" font-size="13" '
               f'fill="{t["muted"]}">{s["contribuciones"]} contribuciones en el último año</text>')
    last_month = None
    for wi, wk in enumerate(weeks):
        m = wk[0][0].month
        if m != last_month and wk[0][0].day <= 7:
            out.append(f'<text x="{gx + wi * pitch:.1f}" y="{gy - 6}" font-family="{FONT_UI}" '
                       f'font-size="11" fill="{t["muted"]}">{MESES[m - 1]}</text>')
            last_month = m
        for dd, wd, lvl, c in wk:
            x, y = gx + wi * pitch, gy + wd * pitch
            b = 1.2 + wi * 0.035 + wd * 0.01
            anim = ""
            if lvl:
                anim = (f'<animate attributeName="fill" values="{L[0]};{t["glow"]};{L[lvl]}" '
                        f'keyTimes="0;0.5;1" begin="{b:.2f}s" dur="0.4s" fill="freeze"/>')
            tip = f"{c} contribuciones el {dd.day} {MESES[dd.month - 1]} {dd.year}"
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" rx="2" '
                       f'fill="{L[0]}" opacity="0"><title>{tip}</title>'
                       f'<animate attributeName="opacity" to="1" begin="{1.0 + wi * 0.012:.2f}s" '
                       f'dur="0.2s" fill="freeze"/>{anim}</rect>')
    fy = gy + 7 * pitch + 14
    out.append(f'<text x="{gx:.1f}" y="{fy}" font-family="{FONT_UI}" font-size="11" '
               f'fill="{t["muted"]}">Actualizado {esc(s["actualizado"])}</text>')
    lx = gx + gw - 30 - 5 * 13
    out.append(f'<text x="{gx + gw:.1f}" y="{fy}" text-anchor="end" font-family="{FONT_UI}" '
               f'font-size="11" fill="{t["muted"]}">Más</text>')
    out.append(f'<text x="{lx - 6:.1f}" y="{fy}" text-anchor="end" font-family="{FONT_UI}" '
               f'font-size="11" fill="{t["muted"]}">Menos</text>')
    for i in range(5):
        out.append(f'<rect x="{lx + i * 13:.1f}" y="{fy - 9}" width="10" height="10" rx="2" fill="{L[i]}"/>')
    H = fy + 20
    head = (f'<rect x="0.5" y="0.5" width="{width - 1}" height="{H - 1}" rx="10" fill="{t["card"]}" '
            f'stroke="{t["border"]}"/>'
            f'<text x="{pad}" y="34" font-family="{FONT_UI}" font-size="16" font-weight="600" '
            f'fill="{t["text"]}">Estadísticas de GitHub</text>'
            f'<text x="{width - pad}" y="34" text-anchor="end" font-family="{FONT_MONO}" '
            f'font-size="12" fill="{t["muted"]}">@{esc(s["usuario"])}</text>')
    return svg(width, H, head + "".join(out), f"Estadísticas de GitHub de @{s['usuario']}")


# ---------------------------------------------------- lenguajes en cuadritos
LANG_COLORS = {  # mismos colores de tu tarjeta anterior (+ algunos extra)
    "JavaScript": "#f1e05a", "CSS": "#a371f7", "Dockerfile": "#79c0ff", "HTML": "#e34c26",
    "TypeScript": "#3178c6", "Python": "#3572A5", "Java": "#b07219", "PHP": "#4F5D95",
    "C#": "#178600", "C++": "#f34b7d", "Shell": "#89e051", "SCSS": "#c6538c", "Vue": "#41b883",
}


def fetch_languages(user, repos):
    total = {}
    for r in repos:
        if r.get("fork"):
            continue
        try:
            for k, v in _get(f"https://api.github.com/repos/{user}/{r['name']}/languages").items():
                total[k] = total.get(k, 0) + v
        except Exception:
            pass
    return total


def languages_svg(langs, theme, fecha, *, cols=25, rows=4):
    t = THEMES[theme]
    L = t["levels"]
    title_col = "#f7c948" if theme == "dark" else "#9a6700"
    tot = sum(langs.values()) or 1
    items = sorted(langs.items(), key=lambda kv: -kv[1])[:6]
    n = cols * rows
    # reparto de los 100 cuadritos (cada uno = 1%), minimo 1 por lenguaje
    raw = [(k, v / tot * n) for k, v in items]
    alloc = {k: max(1, int(x)) for k, x in raw}
    while sum(alloc.values()) < n:
        k = max(raw, key=lambda kx: kx[1] - alloc[kx[0]])[0]
        alloc[k] += 1
    while sum(alloc.values()) > n:
        k = max(alloc, key=alloc.get)
        alloc[k] -= 1
    seq = [k for k, _ in items for _ in range(alloc[k])]
    cell, gap, pad = 12, 3, 24
    pitch = cell + gap
    gw = cols * pitch - gap
    W = gw + 2 * pad
    gy = 54
    out = [f'<text x="{pad}" y="34" fill="{title_col}" font-family="{FONT_UI}" font-size="17" '
           f'font-weight="700">Lenguajes más usados</text>']
    for i, lang in enumerate(seq):
        c, r = i // rows, i % rows
        col = LANG_COLORS.get(lang, t["muted"])
        b = 0.3 + i * 0.022
        out.append(f'<rect x="{pad + c * pitch}" y="{gy + r * pitch}" width="{cell}" height="{cell}" rx="2" '
                   f'fill="{L[0]}"><title>{esc(lang)}</title>'
                   f'<animate attributeName="fill" values="{L[0]};{t["glow"]};{col}" keyTimes="0;0.4;1" '
                   f'begin="{b:.3f}s" dur="0.35s" fill="freeze"/></rect>')
    ly = gy + rows * pitch + 20
    half = W / 2
    for i, (k, v) in enumerate(items):
        x = pad + (i % 2) * (half - pad + 4)
        y = ly + (i // 2) * 24
        b = 0.5 + i * 0.25
        out.append(f'<g opacity="0"><animate attributeName="opacity" to="1" begin="{b:.2f}s" dur="0.3s" fill="freeze"/>'
                   f'<rect x="{x}" y="{y - 9}" width="10" height="10" rx="2" fill="{LANG_COLORS.get(k, t["muted"])}"/>'
                   f'<text x="{x + 17}" y="{y}" fill="{t["text"]}" font-family="{FONT_UI}" font-size="12">'
                   f'{esc(k)} {v / tot * 100:.1f}%</text></g>')
    fy = ly + ((len(items) + 1) // 2) * 24 + 2
    out.append(f'<text x="{pad}" y="{fy}" fill="{t["muted"]}" font-family="{FONT_UI}" font-size="10">'
               f'Código público · {esc(fecha)} · cada cuadrito = 1%</text>')
    H = fy + 18
    bg = (f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{t["card"]}" '
          f'stroke="{t["border"]}"/>')
    return svg(W, H, bg + "".join(out), "Lenguajes más usados: " +
               ", ".join(f"{k} {v / tot * 100:.1f}%" for k, v in items))


# ------------------------------------------------------------------ README
def pic(name, alt, width=None, mode="readme", extra=""):
    w = f' width="{width}"' if width else ""
    if mode == "readme":
        return (f"<picture>\n"
                f'  <source media="(prefers-color-scheme: dark)" srcset="./assets/{PREFIX}{name}-dark.svg" />\n'
                f'  <source media="(prefers-color-scheme: light)" srcset="./assets/{PREFIX}{name}-light.svg" />\n'
                f'  <img src="./assets/{PREFIX}{name}-dark.svg"{w} alt="{esc(alt)}"{extra} />\n'
                f"</picture>")
    return f'<img src="./assets/{PREFIX}{name}-{mode}.svg"{w} alt="{esc(alt)}"{extra} />'


def existing(src, alt, width, mode, extra=""):
    """Assets que ya tienes en tu repo (no los toca el generador)."""
    if mode != "readme" and not (ROOT / src).exists():
        return (f'<span class="ph" style="width:{width}">{esc(src)}<br>'
                f'<small>ya lo tienes en tu repo</small></span>')
    return f'<img src="./{src}" width="{width}" alt="{esc(alt)}"{extra} />'


def build_readme(cfg, mode="readme"):
    user = cfg["usuario_github"]
    p = cfg["proyecto_destacado"]
    sp = cfg["spotify"]
    pac = ("<picture>\n"
           '  <source media="(prefers-color-scheme: dark)" srcset="./assets/pacman-contribution-graph-dark.svg" />\n'
           '  <source media="(prefers-color-scheme: light)" srcset="./assets/pacman-contribution-graph.svg" />\n'
           '  <img src="./assets/pacman-contribution-graph-dark.svg" width="100%" alt="Pac-Man animado recorriendo mi calendario de contribuciones de GitHub" />\n'
           "</picture>") if mode == "readme" else existing(
        "assets/pacman-contribution-graph-dark.svg" if mode == "dark" else "assets/pacman-contribution-graph.svg",
        "Pac-Man", "100%", mode)
    return f"""<div align="center">

{pic("nombre", cfg["nombre"].title(), None, mode)}

<br />

{pic("foto", "Foto de " + cfg["nombre"].title() + " en pixeles", 240, mode)}
<br />

{pic("subtitulo", cfg["subtitulo"], 620, mode)}

</div>

<br />

{pic("titulo-sobre-mi", "Sobre mí", None, mode)}

{pic("sobre-mi", " · ".join(cfg["sobre_mi"]), "100%", mode)}

{pic("titulo-estadisticas", "Estadísticas", None, mode)}

{pic("estadisticas", "Estadísticas de GitHub de @" + user, "100%", mode)}

<p align="center">
  {pic("lenguajes", "Lenguajes más usados en mis repositorios públicos", None, mode)}
</p>

{pic("titulo-stack", "Mi stack", None, mode)}

{existing("assets/coder.svg", "Programador con capucha e iniciales ER", 130, mode, ' align="right"')}

{pic("stack", "Mi stack: " + ", ".join(cfg["tecnologias"]), 600, mode)}

<p>
  <a href="{esc(p["url"])}">{pic("boton-proyecto", "Ver mi proyecto", None, mode)}</a>
  <a href="{esc(sp["url"])}">{pic("boton-spotify", "Escuchar en Spotify", None, mode)}</a>
</p>

<br clear="both" />

{pic("titulo-arcade", "Un poco de código, un poco de arcade", None, mode)}

{pac}

<br />

<p align="center">
  <a href="{esc(sp["url"])}">
    {existing("assets/spotify.svg", sp["alt"], 440, mode)}
  </a>
</p>

{pic("titulo-proyecto", "Proyecto destacado", None, mode)}

<a href="{esc(p["url"])}">
{pic("proyecto", "Proyecto destacado: " + p["nombre"], "100%", mode)}
</a>

<details>
<summary><b>🛍️ Proyecto destacado · {esc(p["nombre"])}</b></summary>

{esc(p["descripcion"])} Hecho con **React + Vite**, una **API Express** y **SQLite**.

[Explorar el código y la documentación →]({p["url"]})

</details>

<br />

<div align="center">

{pic("despedida", cfg["despedida"].title(), None, mode)}

<sub>@{esc(user)}</sub>

</div>
"""


PREVIEW = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Vista previa del perfil</title>
<style>
body{{margin:0;font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}
.bar{{position:sticky;top:0;z-index:2;display:flex;gap:8px;padding:10px 16px;background:#24292f;color:#fff;align-items:center}}
.bar button{{background:#2da44e;color:#fff;border:0;border-radius:6px;padding:6px 12px;cursor:pointer}}
.bar span{{opacity:.75;font-size:13px}}
.page{{padding:32px 16px}} .page.dark{{background:#0d1117;color:#e6edf3}} .page.light{{background:#fff;color:#1f2328}}
.readme{{max-width:880px;margin:0 auto;border:1px solid #30363d55;border-radius:8px;padding:32px}}
img{{max-width:100%}} a{{color:#2f81f7}}
.ph{{display:inline-block;border:1px dashed #8b949e;border-radius:8px;padding:18px 8px;color:#8b949e;font:12px monospace;text-align:center;max-width:100%;box-sizing:border-box}}
</style></head><body>
<div class="bar"><button onclick="location.reload()">Repetir animación</button><span>Arriba: modo oscuro · abajo: modo claro</span></div>
<div class="page dark"><div class="readme">{dark}</div></div>
<div class="page light"><div class="readme">{light}</div></div>
</body></html>
"""


def md_to_preview(s):
    """Conversion minima del markdown del README para la vista previa."""
    import re
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', s)
    return s


def main():
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    ASSETS.mkdir(exist_ok=True)
    pixels, _ = load_pixels(cfg, int(cfg.get("pixeles_foto", 36)))
    first = cfg["nombre"].split()[0].title()
    stats = fetch_stats(cfg["usuario_github"])
    for theme in THEMES:
        files = {
            "nombre": grid_svg(cfg["nombre"], theme, cell=8, gap=2, caption=f"{first} · contribuciones en GitHub",
                               legend=True),
            "foto": avatar_svg(cfg, theme, pixels),
            "subtitulo": typing_svg([cfg["subtitulo"]], theme, width=620, size=16, card=False,
                                    center=True, start=2.2, title=cfg["subtitulo"]),
            "titulo-sobre-mi": header_svg("SOBRE MI", theme),
            "sobre-mi": typing_svg(cfg["sobre_mi"], theme, title="Sobre mí"),
            "titulo-stack": header_svg("MI STACK", theme),
            "stack": chips_svg(cfg["tecnologias"], theme),
            "boton-proyecto": button_svg("MI PROYECTO", THEMES[theme]["accent"], theme, delay=1.2),
            "boton-spotify": button_svg("SPOTIFY", "#1DB954", theme, delay=1.4),
            "titulo-estadisticas": header_svg("ESTADISTICAS", theme),
            "estadisticas": stats_svg(stats, theme),
            "lenguajes": languages_svg(stats.get("lenguajes", {}), theme, stats["actualizado"]),
            "titulo-arcade": header_svg("ARCADE", theme),
            "titulo-proyecto": header_svg("PROYECTO DESTACADO", theme),
            "proyecto": project_svg(cfg["proyecto_destacado"], theme),
            "despedida": grid_svg(cfg["despedida"], theme, cell=5, gap=2, min_cols=0, pad=3,
                                  density=(0.8, 0.2), start=0.2, step=0.03, seed=21),
        }
        for name, content in files.items():
            (ASSETS / f"{PREFIX}{name}-{theme}.svg").write_text(content, encoding="utf-8")
    (ROOT / "README.md").write_text(build_readme(cfg), encoding="utf-8")
    (ROOT / "vista-previa.html").write_text(
        PREVIEW.format(dark=md_to_preview(build_readme(cfg, "dark")),
                       light=md_to_preview(build_readme(cfg, "light"))),
        encoding="utf-8")
    print(f"Listo: README.md, vista-previa.html y {len(list(ASSETS.glob(PREFIX + '*.svg')))} SVG en assets/")


if __name__ == "__main__":
    main()
