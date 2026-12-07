#!/usr/bin/env python3
"""Build sohil.co.in from site/content/*.md into site/docs/ (GitHub Pages serves this folder).

Essay files: front matter (title, film, date, slug) above a '---' line, then
paragraphs separated by blank lines. Special blocks:
    ~~~poem hi | ~~~poem en   (line breaks kept)
    ~~~source                 (attribution under a poem)
    ~~~coda                   (closing line, set apart)
_home.md and _about.md hold the home tagline and the about text.
Text in [square brackets] filling a whole block is shown as a dim placeholder.

Usage:  python3 site/build.py
"""
import html, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT, PUBLIC = ROOT / "content", ROOT / "docs"
SITE = "sohil"
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def page(title, body, current=""):
    nav = lambda href, label: (
        f'<a href="{href}"' + (' aria-current="page"' if current == label else "") + f">{label}</a>"
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="/style.css">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
</head>
<body>
<div class="wrap">
<header class="top">
  <a class="logo" href="/" aria-label="home"><svg viewBox="8 22 48 28" width="34" height="20" aria-hidden="true"><clipPath id="hz"><rect x="0" y="0" width="64" height="40"/></clipPath><circle cx="32" cy="40" r="14" class="sun" clip-path="url(#hz)"/><rect x="9" y="44" width="46" height="2.5" rx="1.25" class="horizon"/></svg></a>
  <nav>{nav("/", "essays")}{nav("/about/", "about")}</nav>
</header>
{body}
</div>
<script data-goatcounter="https://sohil.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
</body>
</html>
"""


def text_block(raw, cls=""):
    raw = raw.strip()
    if re.fullmatch(r"\[[^\]]*\]", raw, re.S):
        return f'<p class="placeholder">{html.escape(raw[1:-1])}</p>'
    c = f' class="{cls}"' if cls else ""
    return f"<p{c}>{inline(raw)}</p>"


def inline(raw):
    """Escape text; _underscores_ become italics, single line breaks are kept."""
    t = html.escape(raw)
    t = re.sub(r"(?<![\w])_(.+?)_(?![\w])", r"<em>\1</em>", t, flags=re.S)
    return re.sub(r"[ \t]*\n[ \t]*", "<br>\n", t)


def render_body(src):
    out, first = [], True
    # split out fenced blocks first, keeping their inner blank lines
    parts = re.split(r"^~~~(\w+)(?: (\w+))?\n(.*?)\n~~~\s*$", src, flags=re.M | re.S)
    i = 0
    while i < len(parts):
        prose = parts[i]
        for para in re.split(r"\n\s*\n", prose):
            if para.strip():
                out.append(text_block(para, "lede" if first else ""))
                first = False
        if i + 3 < len(parts) + 3 and i + 1 < len(parts):
            kind, lang, inner = parts[i + 1], parts[i + 2], parts[i + 3]
            if kind == "poem":
                la = f' lang="{lang}"' if lang else ""
                out.append(f'<div class="poem {lang or ""}"{la}>{html.escape(inner.strip())}</div>')
            elif kind == "source":
                out.append(f'<p class="source">{html.escape(inner.strip())}</p>')
            elif kind == "coda":
                out.append(text_block(inner, "coda"))
            first = False
        i += 4
    return "\n".join(out)


def read_essay(path):
    head, _, body = path.read_text(encoding="utf-8").partition("\n---\n")
    meta = dict(
        (k.strip(), v.strip()) for k, v in (l.split(":", 1) for l in head.splitlines() if ":" in l)
    )
    meta["body"] = body
    return meta


def nice_date(d):
    y, m, *_ = d.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def write(path, doc):
    """Write a page as path/index.html (clean URL /path/), plus a redirect at the old path.html."""
    d = PUBLIC / path
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(doc, encoding="utf-8")
    (PUBLIC / f"{path}.html").write_text(
        f'<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=/{path}/">'
        f'<link rel="canonical" href="/{path}/"><a href="/{path}/">moved</a>\n',
        encoding="utf-8",
    )


def main():
    essays = sorted(
        (read_essay(p) for p in CONTENT.glob("*.md") if not p.name.startswith("_")),
        key=lambda e: e["date"],
        reverse=True,
    )
    for e in essays:
        body = f"""<div class="meta">
  <h1>{html.escape(e["title"])}</h1>
  <div>{html.escape(e.get("film", ""))}</div>
  <div>written {nice_date(e["date"])}</div>
</div>
<article>
{render_body(e["body"])}
</article>
<footer><a href="/">← essays</a><span>— end —</span></footer>"""
        write(f'essays/{e["slug"]}', page(f'{e["title"]} — {SITE}', body))

    tagline = text_block((CONTENT / "_home.md").read_text(encoding="utf-8"))
    items = "\n".join(
        f'<li><span class="date">{e["date"][:7]}</span>'
        f'<a href="/essays/{e["slug"]}/">{html.escape(e["title"])}</a>'
        f'<span class="leader"></span><span class="film">{html.escape(e.get("film", ""))}</span></li>'
        for e in essays
    )
    home = f"""<section class="hello">
  <h1>{SITE}<span class="cursor"></span></h1>
  {tagline}
</section>
<p class="label">essays</p>
<ul class="essays">
{items}
</ul>"""
    (PUBLIC / "index.html").write_text(page(SITE, home, current="essays"), encoding="utf-8")

    about = render_body((CONTENT / "_about.md").read_text(encoding="utf-8")).replace(' class="lede"', "")
    write("about", page(f"about — {SITE}", about, current="about"))
    print(f"built {len(essays)} essay(s) → {PUBLIC}")


if __name__ == "__main__":
    main()
