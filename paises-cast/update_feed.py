#!/usr/bin/env python3
"""Mirror the Países Cast RSS feed and add the owner/contact emails Amazon requires."""
import urllib.request
import xml.etree.ElementTree as ET

SOURCE_FEED = "https://muse.ai/podcasts/feed/1464241936778473/d1fc61ae-40b0-4bb0-b2c2-2dc603bd7549"
SELF_FEED = "https://raw.githubusercontent.com/danipaises/danipaises/main/paises-cast/feed.xml"
COVER_URL = "https://raw.githubusercontent.com/danipaises/danipaises/main/paises-cast/cover.jpg"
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
        "videogames e tecnologia, com um episódio mais longo na segunda-feira "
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

    # Keep items, but make sure each has an image and explicit flag.
    for item in channel.findall("item"):
        if item.find(q(ITUNES, "image")) is None:
            add(item, q(ITUNES, "image"), attrib={"href": COVER_URL})
        if item.find(q(ITUNES, "explicit")) is None:
            add(item, q(ITUNES, "explicit"), "false")
        if item.find(q(ITUNES, "episodeType")) is None:
            add(item, q(ITUNES, "episodeType"), "full")

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write("paises-cast/feed.xml", encoding="UTF-8", xml_declaration=True)


if __name__ == "__main__":
    main()
