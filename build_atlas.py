"""Generate Eryndor Atlas from references/*.md and images/*.

Run: python build_atlas.py
Watch source changes: python build_atlas.py --watch
"""
from dataclasses import dataclass
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote
import argparse
import json
import re
import shutil
import time

from atlas_markdown import render, inline

ROOT = Path(__file__).resolve().parent
REFERENCES = ROOT / "references"
IMAGES = ROOT / "images"
OUTPUT = ROOT / "output"
TEMPLATES = ROOT / "templates"


def html(value):
    return escape(str(value), quote=True)


def template(name, **values):
    return Template((TEMPLATES / f"{name}.html").read_text(encoding="utf-8-sig")).substitute(values)


@dataclass
class Page:
    id: str
    category: str
    title: str
    text: str
    body: str
    headings: list

    @property
    def url(self):
        return self.id + ".html"

    @property
    def short_id(self):
        return self.id.split("-",1)[-1]

    @property
    def capital(self):
        match = re.search(r"^\*\*Capital:\*\*\s*(.+?)\s*$", self.text, re.M)
        return match[1] if match else ""


def read_pages():
    pages = []
    for path in sorted(REFERENCES.glob("*.md")):
        text = path.read_text(encoding="utf-8-sig")
        match = re.match(r"\s*#\s+([^\n]+)", text)
        title = match[1].strip() if match else path.stem.replace("-", " ").title()
        body, headings = render(text[match.end():] if match else text)
        pages.append(Page(path.stem, path.stem.split("-",1)[0], title, text, body, headings))
    return pages


def copy_if_changed(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() or source.stat().st_mtime_ns != dest.stat().st_mtime_ns or source.stat().st_size != dest.stat().st_size:
        shutil.copy2(source, dest)


def write_if_changed(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_bytes() != text.encode("utf-8"):
        path.write_bytes(text.encode("utf-8"))


def image_url(filename):
    return "images/" + quote(filename)


def label(filename):
    return Path(filename).stem.replace("map-", "").replace("character-", "").replace("-", " ").title()


def image(filename, alt, cls=""):
    return f'<img src="{html(image_url(filename))}" alt="{html(alt)}" class="{cls}" loading="lazy">'


def linked_map(filename):
    return f'<a class="hero-map" href="{html(image_url(filename))}" target="_blank" rel="noopener">{image(filename, "Map of " + label(filename))}<div class="map-footer"><strong>Map of {html(label(filename))}</strong><span>Open full size ↗</span></div></a>'


def build():
    config = json.loads((ROOT / "atlas.json").read_text(encoding="utf-8-sig"))
    pages = read_pages()
    lookup = {p.id:p for p in pages}
    categories = dict(config["categories"])
    for p in pages:
        categories.setdefault(p.category,p.category.title())
    images = {p.name for p in IMAGES.iterdir() if p.is_file() and p.suffix.lower() in {".png",".jpg",".jpeg",".webp",".gif",".svg"}}
    def find_image(stem):
        return next((f for f in sorted(images) if Path(f).stem == stem), None)

    def category_url(key):
        return f"category-{key}.html"

    def page_images(p):
        explicit = config.get("image_aliases", {}).get(p.id, [])
        default = []
        if p.category == "nation":
            default = [find_image("emblem-" + p.short_id)]
        elif p.category == "character":
            default = [find_image(p.id)]
        return list(dict.fromkeys(f for f in explicit+default if f in images))

    def nav_link(url, text, active, sub=False):
        cls = "nav-link" + (" nav-sub" if sub else "") + (" active" if url == active else "")
        current = ' aria-current="page"' if url == active else ""
        return f'<a href="{html(url)}" class="{cls}"{current}>{html(text)}</a>'

    def navigation(active):
        parts = [nav_link("index.html","Atlas home",active)]
        if "world-eryndor" in lookup:
            parts.append(nav_link("world-eryndor.html","World overview",active))
        parts.append(nav_link("maps.html","Maps",active))
        for key, name in categories.items():
            group = [p for p in pages if p.category == key]
            if key == "world" or not group:
                continue
            parts.append(f'<div class="nav-label">{html(name)}</div>')
            if key == "nation":
                for p in group:
                    parts.append(nav_link(p.url,p.title,active,True))
            else:
                parts.append(nav_link(category_url(key),"All " + name.lower(),active))
                if key != "character":
                    for p in group:
                        parts.append(nav_link(p.url,p.title,active,True))
        return "\n".join(parts)

    def save(url, title, content):
        write_if_changed(OUTPUT / url, template("base", site_title=html(config["title"]), page_title=html(title), navigation=navigation(url),content=content))

    def card(p, nation=False):
        imgs = page_images(p)
        visual = image(imgs[0], p.title) if imgs else ""
        description = f"<small>{html(p.capital)}</small>" if nation and p.capital else ""
        return f'<a class="{"nation-card" if nation else "reference-card"}" href="{p.url}">{visual}<div><strong>{html(p.title)}</strong>{description}</div></a>'

    nations = [p for p in pages if p.category=="nation"]
    index_cards = []
    for key,name in categories.items():
        count = sum(p.category==key for p in pages)
        if count and key != "nation":
            index_cards.append(f'<a class="index-card" href="{category_url(key)}"><strong>{html(name)}</strong><span>{count} {"article" if count==1 else "articles"}</span></a>')
    maps = sorted(f for f in images if f.startswith("map-"))
    index_cards.append(f'<a class="index-card" href="maps.html"><strong>Maps</strong><span>{len(maps)} maps</span></a>')
    hero = linked_map("map-eryndor.png") if "map-eryndor.png" in images else ""
    save("index.html", "Home", template("home", hero=hero,nation_count=len(nations), nations="".join(card(p,True) for p in nations), article_count=len(pages),indexes="".join(index_cards)))

    for key,name in categories.items():
        group = [p for p in pages if p.category==key]
        save(category_url(key),name,template("index",title=html(name),grid_class="nation-grid" if key=="nation" else "reference-grid",cards="".join(card(p,key=="nation") for p in group)))

    map_cards = "".join(f'<a class="map-card" href="{html(image_url(f))}" target="_blank" rel="noopener">{image(f,"Map of "+label(f))}<strong>{html(label(f))} ↗</strong></a>' for f in maps)
    save("maps.html","Maps",template("index",title="Maps",grid_class="map-grid",cards=map_cards))

    for p in pages:
        imgs = page_images(p)
        emblem = image(imgs[0], p.title + " heraldry", "emblem") if p.category=="nation" and imgs else ""
        portrait = ""
        if p.category=="character" and imgs:
            portrait = f'<figure class="portrait"><a href="{html(image_url(imgs[0]))}" target="_blank" rel="noopener">{image(imgs[0],p.title)}</a><figcaption>{html(p.title)}</figcaption></figure>'
        gallery_images = imgs[1:] if p.category=="character" or p.category=="nation" else imgs
        gallery = ""
        if gallery_images:
            gallery = '<section class="gallery"><h2>Illustrations</h2><div class="gallery-grid">' + "".join(f'<a href="{html(image_url(f))}" target="_blank" rel="noopener">{image(f,label(f))}</a>' for f in gallery_images) + "</div></section>"
        map_files = config.get("map_groups",{}).get(p.id,[])
        if not map_files and p.category in ("world","nation"):
            map_files = [find_image("map-"+p.short_id)]
        map_files = [f for f in map_files if f in images]
        map_html = ""
        if map_files:
            map_html = '<div class="map-set">' + linked_map(map_files[0])
            if len(map_files)>1:
                map_html += '<div class="mini-maps">' + "".join(f'<a href="{html(image_url(f))}" target="_blank" rel="noopener">{image(f,"Map of "+label(f))}<span>{html(label(f))} ↗</span></a>' for f in map_files[1:]) + "</div>"
            map_html += "</div>"
        related_ids = list(config.get("related",{}).get(p.id,[]))
        if p.category in ("nation","military","history","religion"):
            related_ids += [other.id for other in pages if other.id!=p.id and other.short_id==p.short_id and other.category in ("nation","military","history","religion")]
        related_ids += [key for key,values in config.get("related",{}).items() if p.id in values]
        related_links = []
        for id_ in dict.fromkeys(related_ids):
            if id_ in lookup and id_ != p.id:
                other=lookup[id_]
                related_links.append(f'<a href="{other.url}">{html(other.title)}</a>')
        related = '<nav class="related" aria-label="Related articles">'+"".join(related_links)+"</nav>" if related_links else ""
        toc = ""
        if p.headings:
            toc = '<nav class="toc" aria-label="Contents"><h2>On this page</h2>'+"".join(f'<a class="depth-{level}" href="#{anchor}">{inline(title)}</a>' for level,title,anchor in p.headings if level <= 3)+"</nav>"
        save(p.url,p.title,template("article",title=html(p.title),category=html(categories[p.category]),category_url=category_url(p.category),emblem=emblem, related=related,maps=map_html,body=p.body,portrait=portrait,toc=toc,gallery=gallery))

    for file in (ROOT / "assets").iterdir():
        if file.is_file():
            copy_if_changed(file,OUTPUT/"assets"/file.name)
    for f in sorted(images):
        copy_if_changed(IMAGES/f,OUTPUT/"images"/f)
    search_index = [{"title":p.title,"url":p.url,"category":categories[p.category],"text":p.text} for p in pages]
    write_if_changed(OUTPUT/"assets"/"search-index.js","window.ATLAS_INDEX = "+json.dumps(search_index,ensure_ascii=True)+";\n")
    print(f"Built {len(pages)} articles, {len(nations)} nations and {len(maps)} maps in {OUTPUT}")


def signature():
    files = [ROOT / "atlas.json", ROOT / "build_atlas.py", ROOT / "atlas_markdown.py"]
    for folder in (REFERENCES, IMAGES, TEMPLATES, ROOT / "assets"):
        files.extend(p for p in folder.iterdir() if p.is_file())
    return [(str(p),p.stat().st_mtime_ns,p.stat().st_size) for p in sorted(files)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watch",action="store_true",help="Rebuild when sources change")
    args = parser.parse_args()
    build()
    if args.watch:
        previous = signature()
        print("Watching sources. Press Ctrl+C to stop.")
        try:
            while True:
                time.sleep(1)
                current = signature()
                if current != previous:
                    try:
                        build()
                    except Exception as error:
                        print("Build failed:",error)
                    previous = current
        except KeyboardInterrupt:
            pass
