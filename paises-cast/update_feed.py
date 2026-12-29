#!/usr/bin/env python3
"""Mirror the Países Cast RSS feed and add the owner/contact emails Amazon requires."""
import re
import unicodedata
import urllib.request
from email.utils import parsedate_to_datetime
from pathlib import Path
import xml.etree.ElementTree as ET

SOURCE_FEED = "https://muse.ai/podcasts/feed/1464241936778473/e21a5f05-c634-4cc0-b731-4fd9db2c2503"
SELF_FEED = "https://raw.githubusercontent.com/danipaises/danipaises/main/paises-cast/feed.xml"
COVER_URL = "https://raw.githubusercontent.com/danipaises/danipaises/main/paises-cast/logos/paises-cast-principal.jpg"
CAPAS_BASE = "https://raw.githubusercontent.com/danipaises/danipaises/main/paises-cast/capas"
THEMES = ["videogames", "tecnologia", "historia-geografia-geopolitica"]
PRIMARY_EMAIL = "dvpgames77@gmail.com"
SECOND_EMAIL = "cerpfn@yahoo.com.br"
THIRD_EMAIL = "danipaisestoreweb@gmail.com"
AUTHOR = "Dani Países"

ITUNES = "http://www.itunes.com/dtds/podcast-1.0.dtd"
ATOM = "http://www.w3.org/2005/Atom"
PODCAST = "https://podcastindex.org/namespace/1.0"
ET.register_namespace("itunes", ITUNES)
ET.register_namespace("atom", ATOM)
ET.register_namespace("podcast", PODCAST)


def q(ns, tag):
    return f"{{{ns}}}{tag}"


def remove_all(channel, tag):
    for el in channel.findall(tag):
        channel.remove(el)


def add(channel, tag, text=None, attrib=None):
    el = ET.SubElement(channel, tag, attrib or {})
    if text is not None:
        el.text = text
    return el


def main():
    req = urllib.request.Request(SOURCE_FEED, headers={"User-Agent": "PaisesCastFeedMirror/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    root = ET.fromstring(data)
    channel = root.find("channel")
    if channel is None:
        raise SystemExit("Source feed has no channel")

    # Channel identity
    for tag, text in [
        ("title", "Países Cast"),
        ("link", "https://github.com/danipaises/danipaises/tree/main/paises-cast"),
        ("language", "pt-br"),
        ("copyright", "Dani Países"),
        ("managingEditor", f"{SECOND_EMAIL} ({AUTHOR})"),
        ("webMaster", f"{THIRD_EMAIL} ({AUTHOR})"),
    ]:
        remove_all(channel, tag)
        add(channel, tag, text)

    desc = channel.find("description")
    base_desc = (
        "Paísio e Paísia, a dupla favorita do Dani Países, conversam revezando "
        "videogames, tecnologia e história, geografia e geopolítica, com um episódio mais longo na segunda-feira "
        "juntando tudo o que passou e o que aconteceu na última semana."
    )
    contacts = f" Contatos: {PRIMARY_EMAIL}, {SECOND_EMAIL}, {THIRD_EMAIL}."
    if desc is None:
        desc = add(channel, "description")
    desc.text = base_desc + contacts

    # Standard RSS image
    remove_all(channel, "image")
    image = add(channel, "image")
    add(image, "url", COVER_URL)
    add(image, "title", "Países Cast")
    add(image, "link", "https://github.com/danipaises/danipaises/tree/main/paises-cast")

    # Atom self link
    for el in channel.findall(q(ATOM, "link")):
        if el.get("rel") == "self":
            channel.remove(el)
    add(channel, q(ATOM, "link"), attrib={
        "href": SELF_FEED,
        "rel": "self",
        "type": "application/rss+xml",
    })

    # iTunes tags. Amazon reads the single itunes:email for ownership
    # confirmation, so the primary email goes there; the other two contacts
    # are in managingEditor/webMaster above and in the description.
    for tag in ["author", "owner", "email", "image", "category", "explicit", "type", "summary"]:
        remove_all(channel, q(ITUNES, tag))
    add(channel, q(ITUNES, "author"), AUTHOR)
    owner = add(channel, q(ITUNES, "owner"))
    add(owner, q(ITUNES, "name"), AUTHOR)
    add(owner, q(ITUNES, "email"), PRIMARY_EMAIL)
    add(channel, q(ITUNES, "email"), PRIMARY_EMAIL)
    add(channel, q(ITUNES, "image"), attrib={"href": COVER_URL})
    add(channel, q(ITUNES, "summary"), base_desc + contacts)
    add(channel, q(ITUNES, "explicit"), "false")
    add(channel, q(ITUNES, "type"), "episodic")
    cat = add(channel, q(ITUNES, "category"), attrib={"text": "Leisure"})
    add(cat, q(ITUNES, "category"), attrib={"text": "Video Games"})
    add(channel, q(ITUNES, "category"), attrib={"text": "Technology"})

    # Episode covers: theme logo + big number, numbered separately per theme.
    def norm(text):
        return unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()

    def theme_of(item):
        title = norm(item.findtext("title"))
        desc = norm(item.findtext("description"))
        m = re.search(r"tema:\s*([a-z -]+)", desc)
        declared = m.group(1).strip() if m else ""
        for key, theme in [("historia", THEMES[2]), ("geografia", THEMES[2]), ("geopolitica", THEMES[2]),
                           ("tecnologia", THEMES[1]), ("videogame", THEMES[0])]:
            if key in declared:
                return theme
        if "episodio zero" in declared or "episódio zero" in declared:
            return "principal-0"
        if "resumo" in declared or "segunda" in declared:
            return None
        for key, theme in [("historia", THEMES[2]), ("geografia", THEMES[2]), ("geopolitica", THEMES[2]),
                           ("tecnologia", THEMES[1]), ("videogame", THEMES[0])]:
            if key in title:
                return theme
        return THEMES[0]

    def make_cover(theme, number):
        out = Path("paises-cast/capas") / f"paises-cast-{theme}-{number}.jpg"
        if out.exists():
            return
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            return
        src = Path("paises-cast/logos") / f"paises-cast-{theme}.jpg"
        if not src.exists():
            return
        im = Image.open(src).convert("RGB").resize((3000, 3000), Image.LANCZOS)
        draw = ImageDraw.Draw(im)
        label = str(number)
        r = 255 if len(label) < 3 else 310
        cx, cy = 3000 - r - 90, r + 90
        draw.ellipse((cx-r-28, cy-r-28, cx+r+28, cy+r+28), fill="white")
        draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill=(3, 24, 64), outline=(255, 204, 0), width=28)
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        size = 400 if len(label) == 1 else 330 if len(label) == 2 else 270
        try:
            font = ImageFont.truetype(font_path, size)
        except OSError:
            font = ImageFont.load_default()
        draw.text((cx, cy), label, font=font, fill=(255, 204, 0), anchor="mm",
                  stroke_width=8, stroke_fill=(3, 24, 64))
        out.parent.mkdir(parents=True, exist_ok=True)
        im.save(out, quality=94)

    items = channel.findall("item")
    def pub_key(item):
        try:
            return parsedate_to_datetime(item.findtext("pubDate"))
        except Exception:
            return parsedate_to_datetime("Thu, 01 Jan 1970 00:00:00 GMT")
    counts = {t: 0 for t in THEMES}
    for item in sorted(items, key=pub_key):
        theme = theme_of(item)
        if theme == "principal-0":
            make_cover("principal", 0)
            cover = f"{CAPAS_BASE}/paises-cast-principal-0.jpg"
        elif theme is None:
            cover = COVER_URL
        else:
            counts[theme] += 1
            make_cover(theme, counts[theme])
            cover = f"{CAPAS_BASE}/paises-cast-{theme}-{counts[theme]}.jpg"
        for el in item.findall(q(ITUNES, "image")):
            item.remove(el)
        add(item, q(ITUNES, "image"), attrib={"href": cover})

    for item in items:
        if item.find(q(ITUNES, "explicit")) is None:
            add(item, q(ITUNES, "explicit"), "false")
        if item.find(q(ITUNES, "episodeType")) is None:
            add(item, q(ITUNES, "episodeType"), "full")

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write("paises-cast/feed.xml", encoding="UTF-8", xml_declaration=True)


if __name__ == "__main__":
    main()

# Manual mirror refresh trigger: 2026-12-09 tecnologia 1 published early.
# 2026-12-12: dispara atualizacao do espelho (videogames 2) apos atraso do agendamento.
# Atualizacao do espelho disparada em 2026-12-12 apos publicar tecnologia 2
# Atualizacao do espelho em 2026-12-13 historia 2
# Atualizacao do espelho disparada em 2026-12-14 apos o resumo de segunda-feira.
# Atualizacao do espelho disparada em 2026-12-17 apos publicar historia 3.
# Atualizacao do espelho disparada em 2026-12-18 apos publicar videogames 4.
# Atualizacao do espelho disparada em 2026-12-19 (tecnologia 4)
# Atualizacao do espelho em 2026-12-20 (historia 4)
# 2026-12-21: dispara atualizacao do espelho (resumo de segunda-feira).
# Dispara atualizacao do espelho: 2026-12-22 videogames 5
# Dispara atualizacao do espelho: tecnologia 5 em 2026-12-23
# Atualizacao do espelho: historia 5 em 2026-12-24
# Dispara atualizacao do espelho: 2026-12-25 videogames 6
# Dispara atualizacao do espelho: tecnologia 6 em 2026-12-26
# Disparo do espelho em 2026-12-27 (historia 6)
# Atualizacao do espelho: 2026-12-28 resumo de segunda-feira
# Atualizacao do espelho disparada em 2026-12-29 (videogames 7)
