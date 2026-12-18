#!/usr/bin/env python3
"""
Gera os cartões SVG do perfil do GitHub feitos de quadradinhos de contribuição.
Uso:
  python3 generate.py --name CLAYTON --username SEU_USUARIO --photo foto.jpg
Sem --username, os stats ficam como exemplo. Com --username, busca dados públicos
na API do GitHub (repos, seguidores, estrelas, linguagens).
Sem dependências além da biblioteca padrão; a foto usa Pillow se estiver instalado.
"""
import argparse, json, os, sys, urllib.request

FONT = {
"A":["01110","10001","10001","11111","10001","10001","10001"],
"B":["11110","10001","10001","11110","10001","10001","11110"],
"C":["01110","10001","10000","10000","10000","10001","01110"],
"D":["11100","10010","10001","10001","10001","10010","11100"],
"E":["11111","10000","10000","11110","10000","10000","11111"],
"F":["11111","10000","10000","11110","10000","10000","10000"],
"G":["01110","10001","10000","10111","10001","10001","01111"],
"H":["10001","10001","10001","11111","10001","10001","10001"],
"I":["01110","00100","00100","00100","00100","00100","01110"],
"J":["00111","00010","00010","00010","00010","10010","01100"],
"K":["10001","10010","10100","11000","10100","10010","10001"],
"L":["10000","10000","10000","10000","10000","10000","11111"],
"M":["10001","11011","10101","10101","10001","10001","10001"],
"N":["10001","11001","10101","10011","10001","10001","10001"],
"O":["01110","10001","10001","10001","10001","10001","01110"],
"P":["11110","10001","10001","11110","10000","10000","10000"],
"Q":["01110","10001","10001","10001","10101","10010","01101"],
"R":["11110","10001","10001","11110","10100","10010","10001"],
"S":["01111","10000","10000","01110","00001","00001","11110"],
"T":["11111","00100","00100","00100","00100","00100","00100"],
"U":["10001","10001","10001","10001","10001","10001","01110"],
"V":["10001","10001","10001","10001","10001","01010","00100"],
"W":["10001","10001","10001","10101","10101","10101","01010"],
"X":["10001","01010","00100","00100","00100","01010","10001"],
"Y":["10001","01010","00100","00100","00100","00100","00100"],
"Z":["11111","00001","00010","00100","01000","10000","11111"],
" ":["00000"]*7,
}

THEMES = {
    "dark":  {"bg":"#0d1117","empty":"#161b22","levels":["#2a1a4a","#4c1d95","#7c3aed","#a78bfa"],"text":"#e6edf3","muted":"#8b949e"},
    "light": {"bg":"#ffffff","empty":"#ebedf0","levels":["#ddd6fe","#a78bfa","#7c3aed","#4c1d95"],"text":"#1f2328","muted":"#59636e"},
}

def esc(s): return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def name_squares(name, x0, y0, cell=13, gap=3):
    """Quadradinhos do nome, acendendo um por um (animação SMIL, sem JavaScript)."""
    out, delay = [], 0.0
    x = x0
    for ch in name.upper():
        glyph = FONT.get(ch, FONT[" "])
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                px, py = x + c*(cell+gap), y0 + r*(cell+gap)
                if bit == "1":
                    out.append(
                        f'<rect x="{px}" y="{py}" width="{cell}" height="{cell}" rx="2.5" fill="LEVEL3" opacity="0.12">'
                        f'<animate attributeName="opacity" values="0.12;1;1" keyTimes="0;0.15;1" '
                        f'dur="4s" begin="{delay:.2f}s" repeatCount="indefinite"/></rect>')
                    delay += 0.035
                else:
                    out.append(f'<rect x="{px}" y="{py}" width="{cell}" height="{cell}" rx="2.5" fill="EMPTY"/>')
        x += 6*(cell+gap)
    return "\n".join(out), x - (cell+gap)

def photo_squares(path, x0, y0, cols=26, cell=5, gap=1.4):
    """Foto virando pixels de quadradinhos, em tons de violeta."""
    try:
        from PIL import Image
    except ImportError:
        return "", 0
    im = Image.open(path).convert("L")
    w, h = im.size
    side = min(w, h)
    im = im.crop(((w-side)//2, (h-side)//2, (w+side)//2, (h+side)//2)).resize((cols, cols))
    out = []
    for r in range(cols):
        for c in range(cols):
            v = im.getpixel((c, r)) / 255.0
            level = min(3, int(v * 4))
            px, py = x0 + c*(cell+gap), y0 + r*(cell+gap)
            out.append(f'<rect x="{px:.1f}" y="{py:.1f}" width="{cell}" height="{cell}" rx="1.2" fill="LEVEL{level}"/>')
    return "\n".join(out), cols*(cell+gap)

def fetch_stats(username):
    def get(url):
        req = urllib.request.Request(url, headers={"User-Agent":"profile-squares","Accept":"application/vnd.github+json"})
        token = os.environ.get("GITHUB_TOKEN")
        if token: req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=20) as r: return json.load(r)
    user = get(f"https://api.github.com/users/{username}")
    repos = get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
    langs = {}
    for repo in repos:
        if repo.get("language"): langs[repo["language"]] = langs.get(repo["language"], 0) + 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    total = sum(v for _, v in top) or 1
    return {
        "repos": user.get("public_repos", 0),
        "followers": user.get("followers", 0),
        "stars": sum(r.get("stargazers_count", 0) for r in repos),
        "forks": sum(r.get("forks_count", 0) for r in repos),
        "languages": [(k, round(v*100/total)) for k, v in top],
        "projects": [{"name": r["name"], "desc": (r.get("description") or "")[:70],
                      "lang": r.get("language") or ""} for r in repos[:4]],
    }

def hero_svg(name, tagline, photo, theme):
    t = THEMES[theme]
    lines = name.upper().split()
    if len(lines) > 1:
        # Nome em duas linhas (ex.: NEXUS / ARCHITECT), foto maior ao lado.
        photo_svg, photo_w = ("", 0)
        if photo and os.path.exists(photo):
            photo_svg, photo_w = photo_squares(photo, 34, 34, cols=30, cell=6, gap=1.6)
        name_x = 34 + (photo_w + 30 if photo_w else 0)
        parts, name_end, y = [], name_x, 44
        for line in lines:
            sq, end = name_squares(line, name_x, y, cell=11, gap=2.5)
            parts.append(sq); name_end = max(name_end, end); y += 7*13.5 + 24
        squares = "\n".join(parts)
        width, height, tag_y = max(860, name_end + 34), 300, 272
    else:
        photo_svg, photo_w = ("", 0)
        if photo and os.path.exists(photo):
            photo_svg, photo_w = photo_squares(photo, 36, 36)
        name_x = 36 + (photo_w + 28 if photo_w else 0)
        squares, name_end = name_squares(name, name_x, 52)
        width, height, tag_y = max(860, name_end + 36), 230, 192
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(name)}">
<rect width="{width}" height="{height}" rx="14" fill="{t['bg']}"/>
{photo_svg}
{squares}
<text x="{name_x}" y="{tag_y}" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="17" fill="{t['text']}">{esc(tagline)}</text>
</svg>'''
    for i, color in enumerate(t["levels"]): svg = svg.replace(f"LEVEL{i}", color)
    return svg.replace("EMPTY", t["empty"])

def stats_svg(stats, theme):
    t = THEMES[theme]
    items = [("repos", stats["repos"]), ("seguidores", stats["followers"]),
             ("estrelas", stats["stars"]), ("forks", stats["forks"])]
    cells = []
    for i, (label, value) in enumerate(items):
        x = 36 + i*205
        cells.append(f'<text x="{x}" y="62" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="30" font-weight="bold" fill="{t["levels"][3]}">{value}</text>')
        cells.append(f'<text x="{x}" y="88" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="14" fill="{t["muted"]}">{label}</text>')
        for k in range(12):
            fill = t["levels"][min(3, k//3)] if k < 3 + i*2 else t["empty"]
            cells.append(f'<rect x="{x + k*15}" y="104" width="12" height="12" rx="2.5" fill="{fill}"/>')
    langs = "  ·  ".join(f"{k} {v}%" for k, v in stats["languages"]) or "—"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="860" height="175" viewBox="0 0 860 175" role="img" aria-label="stats">
<rect width="860" height="175" rx="14" fill="{t['bg']}"/>
<text x="36" y="34" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="15" fill="{t['muted']}">stats</text>
{chr(10).join(cells)}
<text x="36" y="152" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="15" fill="{t['text']}">{esc(langs)}</text>
</svg>'''

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="CLAYTON")
    ap.add_argument("--tagline", default="IA que trabalha por você · novidades, dicas e repositórios de IA")
    ap.add_argument("--username", default=os.environ.get("GITHUB_REPOSITORY_OWNER", ""))
    ap.add_argument("--photo", default="")
    ap.add_argument("--out", default="assets")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    stats = {"repos":0,"followers":0,"stars":0,"forks":0,"languages":[],"projects":[]}
    if a.username:
        try: stats = fetch_stats(a.username)
        except Exception as e: print(f"aviso: não consegui buscar stats ({e}); usando zeros", file=sys.stderr)
    for theme in ("dark", "light"):
        open(os.path.join(a.out, f"hero-{theme}.svg"), "w").write(hero_svg(a.name, a.tagline, a.photo, theme))
        open(os.path.join(a.out, f"stats-{theme}.svg"), "w").write(stats_svg(stats, theme))
    json.dump(stats, open(os.path.join(a.out, "stats.json"), "w"), ensure_ascii=False, indent=2)
    print("pronto:", ", ".join(sorted(os.listdir(a.out))))

if __name__ == "__main__":
    main()
