"""Render profile analytics cards (stats, languages, activity) as glow-style SVGs."""
import json, math, sys, os

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, 'JetBrains Mono', Consolas, monospace"
LANG_COLORS = ["#ff6b9d", "#ff9ecd", "#c084fc", "#7aa2f7", "#8b949e"]

def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;")
def fmt(n): return f"{n/1000:.2f}".rstrip("0").rstrip(".") + "k" if n >= 1000 else str(n)

def smooth(pts):
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(1, len(pts)):
        x0, y0 = pts[i-1]; x1, y1 = pts[i]; cx = (x0 + x1) / 2
        d += f" C{cx:.1f},{y0:.1f} {cx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}"
    return d

# ---------- shared frames ----------
def glow_frame(w, h, uid, flip=False):
    a, b = ("80%", "20%") if flip else ("15%", "15%")
    return f'''<defs>
<radialGradient id="ga{uid}" cx="{a}" cy="{b}" r="70%"><stop offset="0" stop-color="#ff6b9d" stop-opacity=".32"/><stop offset="1" stop-color="#ff6b9d" stop-opacity="0"/></radialGradient>
<radialGradient id="gb{uid}" cx="95%" cy="100%" r="60%"><stop offset="0" stop-color="#b33a77" stop-opacity=".3"/><stop offset="1" stop-color="#b33a77" stop-opacity="0"/></radialGradient>
<clipPath id="c{uid}"><rect width="{w}" height="{h}" rx="16"/></clipPath></defs>
<g clip-path="url(#c{uid})"><rect width="{w}" height="{h}" fill="#0d1117"/><rect width="{w}" height="{h}" fill="url(#ga{uid})"/><rect width="{w}" height="{h}" fill="url(#gb{uid})"/></g>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="16" fill="none" stroke="#ff6b9d" stroke-opacity=".25"/>'''

def svg(w, h, body, style=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><style>.s{{font-family:{SANS}}}.m{{font-family:{MONO}}}{style}</style>{body}</svg>\n'

# ---------- STYLE 1: glow ----------
def glow_stats(d):
    w, h = 410, 230
    items = [("Commits", d["commits"]), ("Pull requests", d["prs"]), ("Contributed to", d["contributed"]),
             ("Public repos", d["repos"]), ("Stars", d["stars"]), ("Issues", d["issues"])]
    b = glow_frame(w, h, "s")
    b += '<text x="24" y="38" class="s" font-size="12" letter-spacing="2.5" font-weight="700" fill="#ff9ecd">GITHUB STATS</text>'
    for i, (k, v) in enumerate(items):
        x = 24 + (i % 3) * 126; y = 72 + (i // 3) * 76
        b += f'<rect x="{x}" y="{y}" width="114" height="64" rx="10" fill="#ffffff" fill-opacity=".04" stroke="#ffffff" stroke-opacity=".08"/>'
        b += f'<text x="{x+12}" y="{y+32}" class="s" font-size="24" font-weight="800" fill="#ffffff">{fmt(v)}</text>'
        b += f'<text x="{x+12}" y="{y+51}" class="s" font-size="11.5" fill="#c9d1d9" fill-opacity=".75">{k}</text>'
    return svg(w, h, b)

def glow_langs(d):
    w, h = 410, 230
    langs = d["languages"]; tot = sum(p for _, p in langs)
    b = glow_frame(w, h, "l", True)
    b += '<text x="24" y="38" class="s" font-size="12" letter-spacing="2.5" font-weight="700" fill="#ff9ecd">TOP LANGUAGES</text>'
    b += '<clipPath id="bar"><rect x="24" y="58" width="362" height="12" rx="6"/></clipPath><g clip-path="url(#bar)">'
    x = 24
    for i, (n, p) in enumerate(langs):
        wd = 362 * p / tot; b += f'<rect x="{x:.1f}" y="58" width="{wd+0.5:.1f}" height="12" fill="{LANG_COLORS[i]}"/>'; x += wd
    b += '</g>'
    for i, (n, p) in enumerate(langs):
        y = 100 + i * 24
        b += f'<circle cx="31" cy="{y-4}" r="5" fill="{LANG_COLORS[i]}"/><text x="46" y="{y}" class="s" font-size="14" fill="#f0f6fc">{esc(n)}</text>'
        b += f'<text x="386" y="{y}" text-anchor="end" class="s" font-size="13" fill="#c9d1d9" fill-opacity=".75">{p/tot*100:.1f}%</text>'
    return svg(w, h, b)

def activity_points(d, x0, x1, y0, y1):
    m = d["monthly"]; mx = max(v for _, v in m) or 1
    return [(x0 + i * (x1 - x0) / (len(m) - 1), y1 - (v / mx) * (y1 - y0)) for i, (_, v) in enumerate(m)]

def glow_activity(d):
    w, h = 840, 250
    b = glow_frame(w, h, "a")
    b += '<defs><linearGradient id="af" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff6b9d" stop-opacity=".55"/><stop offset="1" stop-color="#ff6b9d" stop-opacity="0"/></linearGradient></defs>'
    b += '<text x="24" y="38" class="s" font-size="12" letter-spacing="2.5" font-weight="700" fill="#ff9ecd">CONTRIBUTIONS · LAST 12 MONTHS</text>'
    b += f'<text x="816" y="42" text-anchor="end" class="s" font-size="28" font-weight="800" fill="#ffffff">{fmt(d["contributions"])}</text>'
    pts = activity_points(d, 24, 816, 70, 200)
    line = smooth(pts)
    for gy in (70, 113, 157, 200):
        b += f'<line x1="24" y1="{gy}" x2="816" y2="{gy}" stroke="#ffffff" stroke-opacity=".06"/>'
    b += f'<path d="{line} L816,200 L24,200 Z" fill="url(#af)"/><path d="{line}" fill="none" stroke="#ff6b9d" stroke-width="2.5"/>'
    pk = max(range(len(pts)), key=lambda i: d["monthly"][i][1])
    b += f'<circle cx="{pts[pk][0]:.1f}" cy="{pts[pk][1]:.1f}" r="5" fill="#0d1117" stroke="#ff6b9d" stroke-width="2.5"/>'
    b += f'<text x="{pts[pk][0]:.1f}" y="{pts[pk][1]-12:.1f}" text-anchor="middle" class="s" font-size="12" font-weight="700" fill="#ffffff">{d["monthly"][pk][1]}</text>'
    for i, (lab, _) in enumerate(d["monthly"]):
        if i % 2 == 0:
            b += f'<text x="{pts[i][0]:.1f}" y="226" text-anchor="middle" class="s" font-size="11" fill="#8b949e">{lab}</text>'
    return svg(w, h, b)

LEVELS = {"NONE": "#161b22", "FIRST_QUARTILE": "#4d1933", "SECOND_QUARTILE": "#802955",
          "THIRD_QUARTILE": "#b33a77", "FOURTH_QUARTILE": "#ff6b9d"}
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

def glow_heatmap(d):
    """Contribution calendar in the same layout as GitHub's, glow-themed."""
    weeks = d["weeks"]; cell, gap = 11, 3; step = cell + gap
    x0, y0 = 62, 76
    w = 840; h = y0 + 7 * step + 46
    b = glow_frame(w, h, "h")
    b += '<text x="24" y="38" class="s" font-size="12" letter-spacing="2.5" font-weight="700" fill="#ff9ecd">CONTRIBUTION GRAPH</text>'
    b += f'<text x="816" y="40" text-anchor="end" class="s" font-size="13" fill="#c9d1d9"><tspan font-size="18" font-weight="800" fill="#ffffff">{d["contributions"]:,}</tspan>  contributions in the last year</text>'
    last_month = None
    for wi, week in enumerate(weeks):
        x = x0 + wi * step
        first = week[0][0]
        month = int(first[5:7])
        if month != last_month and int(first[8:10]) <= 7 and wi < len(weeks) - 2:
            b += f'<text x="{x}" y="{y0-10}" class="s" font-size="10.5" fill="#8b949e">{MONTH_NAMES[month-1]}</text>'
            last_month = month
        elif last_month is None:
            last_month = month
        for date, count, level, wd in week:
            y = y0 + wd * step
            b += (f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{LEVELS.get(level, "#161b22")}"'
                  f'{"" if level != "NONE" else " stroke=\"#ffffff\" stroke-opacity=\".04\""}><title>{count} on {date}</title></rect>')
    for wd, lab in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        b += f'<text x="24" y="{y0 + wd*step + 9}" class="s" font-size="10.5" fill="#8b949e">{lab}</text>'
    ly = y0 + 7 * step + 18
    lx = 816 - 5 * step - 34
    b += f'<text x="{lx-8}" y="{ly+9}" text-anchor="end" class="s" font-size="10.5" fill="#8b949e">Less</text>'
    for i, c in enumerate(LEVELS.values()):
        b += f'<rect x="{lx + i*step}" y="{ly}" width="{cell}" height="{cell}" rx="2.5" fill="{c}"/>'
    b += f'<text x="{lx + 5*step + 4}" y="{ly+9}" class="s" font-size="10.5" fill="#8b949e">More</text>'
    return svg(w, h, b)

STYLES = {"glow": (glow_stats, glow_langs, glow_activity)}

def render(data, style, out):
    os.makedirs(out, exist_ok=True)
    for name, fn in zip(("stats", "languages", "activity"), STYLES[style]):
        open(os.path.join(out, f"{name}.svg"), "w").write(fn(data))
    if data.get("weeks"):
        open(os.path.join(out, "contributions.svg"), "w").write(glow_heatmap(data))

if __name__ == "__main__":
    data = json.load(open(sys.argv[1])); render(data, sys.argv[2], sys.argv[3])
