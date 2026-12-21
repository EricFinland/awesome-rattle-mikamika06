import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site"
BASE = "https://mikamika06.github.io/awesome-rattle/"
REPO = "https://github.com/mikamika06/awesome-rattle"
SKIP = {"Contents", "Licence"}
TITLE = "Awesome Rattle: tools, libraries and projects for the Rattle language"
DESC = ("A list of tools, libraries, guides and community projects for Rattle, "
        "Anthropic's verified Rust-like language, and for the AnTT proof assistant. "
        "Every link was opened before it went in. Unofficial.")

LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def anchor(text):
    return re.sub(r"[^\w\- ]", "", text.lower()).strip().replace(" ", "-")


def plain(md):
    return LINK.sub(r"\1", md).replace("`", "").replace("**", "")


def rich(md):
    out = html.escape(LINK.sub(r"\1", md).replace("**", ""), quote=False)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", out)


def where(url):
    p = urlparse(url)
    return (p.netloc.removeprefix("www.") + p.path).rstrip("/")[:70]


def parse(md):
    items, top = [], []
    h2 = h3 = None
    for raw in md.splitlines():
        line = raw.strip()
        if m := re.match(r"^## (.+)", line):
            h2, h3 = m[1], None
            continue
        if m := re.match(r"^### (.+)", line):
            h3 = m[1]
            continue
        if not h2 or h2 in SKIP:
            continue
        if h3 == "Most starred":
            if m := re.match(r"^\| \[([^\]]+)\]\(([^)]+)\) \| ([\d,]+) \| (.+) \|$", line):
                top.append({"name": m[1], "url": m[2], "stars": m[3], "description": m[4]})
            continue
        if m := re.match(r"^(?:- |\d+\. )\[([^\]]+)\]\(([^)]+)\)\s*[-:]?\s*(.*)$", line):
            items.append({"name": m[1], "url": m[2], "description": m[3], "section": h2, "subsection": h3})
    return items, top


def checked_on(md):
    m = re.search(r"last%20checked-(\d+)%20(\w+)%20(\d{4})", md)
    return f"{m[1]} {m[2]} {m[3]}" if m else ""


def body(items, top):
    parts = []
    sections = []
    for it in items:
        if not sections or sections[-1][0] != it["section"]:
            sections.append((it["section"], []))
        groups = sections[-1][1]
        if not groups or groups[-1][0] != it["subsection"]:
            groups.append((it["subsection"], []))
        groups[-1][1].append(it)
    for name, groups in sections:
        parts.append(f'<section class="sec" data-s="{html.escape(name)}">')
        parts.append(f'<h2 id="{anchor(name)}">{html.escape(name)}</h2>')
        if name == "Community projects" and top:
            parts.append('<div class="grp" id="most-starred"><h3>Most starred</h3><ol class="top">')
            for t in top:
                parts.append(
                    f'<li><a href="{html.escape(t["url"])}"><span>{html.escape(t["name"])}'
                    f'<i>{html.escape(t["description"])}</i></span><b>★ {t["stars"]}</b></a></li>')
            parts.append("</ol></div>")
        for sub, entries in groups:
            parts.append('<div class="grp">')
            if sub:
                parts.append(f'<h3 id="{anchor(sub)}">{html.escape(sub)}</h3>')
            parts.append('<div class="grid">')
            for k, it in enumerate(entries):
                text = " ".join([plain(it["name"]), plain(it["description"]), it["url"], sub or "", name]).lower()
                parts.append(
                    f'<a class="card" style="animation-delay:{min(k, 24) * 18}ms" href="{html.escape(it["url"])}" '
                    f'data-s="{html.escape(name)}" data-t="{html.escape(text)}">'
                    f'<h4 class="n">{rich(it["name"])}</h4>'
                    f'<p class="h">{html.escape(where(it["url"]))}</p>'
                    f'<p class="d">{rich(it["description"])}</p></a>')
            parts.append("</div></div>")
        parts.append("</section>")
    return "\n".join(parts)


def jsonld(items, modified):
    data = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Awesome Rattle",
        "url": BASE,
        "description": DESC,
        "dateModified": modified,
        "isBasedOn": REPO,
        "license": "https://creativecommons.org/publicdomain/zero/1.0/",
        "about": {"@type": "ComputerLanguage", "name": "Rattle", "url": "https://github.com/anthropics/rattle"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(items),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": it["url"], "name": plain(it["name"])}
                for i, it in enumerate(items)
            ],
        },
    }
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def llms(items, top, checked):
    lines = ["# Awesome Rattle", "",
             f"> {DESC}", "",
             f"Rattle is Anthropic's research-preview language (released 17 December 2026, github.com/anthropics/rattle). "
             f"Upstream does not maintain it and asks that it not be used in production. "
             f"This list is not affiliated with Anthropic. Entries last checked: {checked}. "
             f"Source of truth: {REPO}/blob/main/README.md", ""]
    if top:
        lines += ["## Most starred community projects", ""]
        lines += [f"- [{t['name']}]({t['url']}): {t['description']} ({t['stars']} stars)" for t in top]
        lines.append("")
    current = None
    for it in items:
        head = it["section"] + (f" / {it['subsection']}" if it["subsection"] else "")
        if head != current:
            lines += ["", f"## {head}", ""] if current else [f"## {head}", ""]
            current = head
        lines.append(f"- [{plain(it['name'])}]({it['url']}): {plain(it['description'])}")
    return "\n".join(lines) + "\n"


def main():
    md = (ROOT / "README.md").read_text()
    items, top = parse(md)
    checked = checked_on(md)
    modified = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%cI"],
                              capture_output=True, text=True).stdout.strip()
    count = lambda s: sum(1 for i in items if i["section"] == s)
    stats = [(len(items), "entries"), (count("Tools"), "tools"),
             (count("Community projects"), "projects"), (count("Guides and explanations"), "guides")]
    page = (ROOT / "site" / "page.html").read_text()
    page = (page.replace("{{TITLE}}", html.escape(TITLE))
                .replace("{{DESC}}", html.escape(DESC))
                .replace("{{BASE}}", BASE)
                .replace("{{REPO}}", REPO)
                .replace("{{CHECKED}}", html.escape(checked))
                .replace("{{COUNT}}", str(len(items)))
                .replace("{{STATS}}", "".join(f'<div class="stat"><b data-n="{n}">{n}</b><span>{l}</span></div>' for n, l in stats))
                .replace("{{JSONLD}}", jsonld(items, modified))
                .replace("{{BODY}}", body(items, top)))
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(ROOT / "media", OUT / "media")
    shutil.copy(ROOT / "site" / "style.css", OUT / "style.css")
    shutil.copy(ROOT / "site" / "app.js", OUT / "app.js")
    shutil.copy(ROOT / "README.md", OUT / "README.md")
    (OUT / "index.html").write_text(page)
    (OUT / "llms.txt").write_text(llms(items, top, checked))
    (OUT / "entries.json").write_text(json.dumps(
        {"count": len(items), "checked": checked, "source": REPO, "most_starred": top,
         "entries": [{**i, "name": plain(i["name"]), "description": plain(i["description"])} for i in items]},
        ensure_ascii=False, indent=1))
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"<url><loc>{BASE}</loc><lastmod>{modified[:10]}</lastmod></url>\n"
        f"<url><loc>{BASE}llms.txt</loc><lastmod>{modified[:10]}</lastmod></url>\n"
        "</urlset>\n")
    (OUT / ".nojekyll").write_text("")
    print(f"{len(items)} entries, {len(top)} most starred -> {OUT}")


main()
