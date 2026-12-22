#!/usr/bin/env python3
"""Create an RSS feed from the publicly available mydealz homepage."""

import argparse
import html
import json
import mimetypes
import os
import sys
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime
from html.parser import HTMLParser
from pathlib import Path

SOURCE = "https://www.mydealz.de/"


class ThreadParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.threads = []

    def handle_starttag(self, tag, attrs):
        value = dict(attrs).get("data-vue3")
        if not value:
            return
        try:
            data = json.loads(value)
        except (ValueError, TypeError):
            return
        props = data.get("props") if isinstance(data, dict) else None
        thread = props.get("thread") if isinstance(props, dict) else None
        if isinstance(thread, dict):
            self.threads.append(thread)


def clean(value):
    """Return text with XML 1.0-invalid control characters removed."""
    value = str(value)
    return "".join(c for c in value if c in "\t\n\r" or 0x20 <= ord(c) <= 0xD7FF or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF)


def parse_deals(page):
    parser = ThreadParser()
    parser.feed(page)
    deals = []
    seen = set()
    categories = {"Deal": "deals", "Voucher": "gutscheine"}
    for thread in parser.threads:
        category = categories.get(thread.get("type"))
        title = str(thread.get("title") or "").strip()
        slug = str(thread.get("titleSlug") or "").strip()
        thread_id = str(thread.get("threadId") or "").strip()
        if not category or not title or not slug or not thread_id or thread_id in seen:
            continue
        try:
            published = datetime.fromtimestamp(float(thread["publishedAt"]), tz=timezone.utc)
        except (KeyError, ValueError, TypeError, OSError, OverflowError):
            continue
        seen.add(thread_id)
        price = thread.get("price")
        old_price = thread.get("nextBestPrice")
        price = price if price is not None else "k.A."
        old_price = old_price if old_price is not None else "k.A."
        percentage = "k.A."
        try:
            p, old = float(str(price).replace(",", ".")), float(str(old_price).replace(",", "."))
            if p > 0 and old > 0:
                percentage = str(round((old - p) / old * 100))
        except (ValueError, TypeError, OverflowError):
            pass
        temperature = thread.get("temperature")
        if isinstance(temperature, (int, float)) and not isinstance(temperature, bool):
            try:
                temperature = round(temperature)
            except (ValueError, OverflowError):
                temperature = "k.A."
        else:
            temperature = "k.A."
        image = thread.get("mainImage")
        image = image if isinstance(image, dict) else {}
        image_url = ""
        if image.get("path") and image.get("name") and image.get("ext"):
            image_url = f"https://static.mydealz.de/{image['path']}/{image['name']}.{image['ext']}"
        merchant = thread.get("merchant")
        user = thread.get("user")
        merchant = merchant.get("merchantName") if isinstance(merchant, dict) else None
        user = user.get("username") if isinstance(user, dict) else None
        esc = lambda value: html.escape(clean(value), quote=True)
        summary = f'<img src="{esc(image_url)}" width="300"><br>' if image_url else ""
        summary += (
            f"<strong>Temperatur:</strong> {esc(temperature)}°<br>"
            f"<strong>Preis:</strong> {esc(price)}€ | <s>{esc(old_price)}€</s> | -{esc(percentage)}%<br>"
            f"<strong>Händler:</strong> {esc(merchant or 'k.A.')} | <strong>Autor:</strong> {esc(user or 'k.A.')}<br><br>"
            f"<strong>Beschreibung:</strong> {esc(thread.get('listCardDescription') or '')}<br>"
        )
        deals.append({
            "title": clean(title),
            "link": f"https://www.mydealz.de/{category}/{slug}-{thread_id}",
            "summary": summary, "published": published, "image": image_url,
        })
    return deals


def build_rss(deals):
    root = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(root, "channel")
    for name, value in (("title", "mydealz2rss"), ("link", SOURCE),
                        ("description", "Enthält alle Deals der mydealz.de Startseite."),
                        ("language", "de"), ("lastBuildDate", format_datetime(datetime.now(timezone.utc), usegmt=True))):
        ET.SubElement(channel, name).text = value
    for deal in deals:
        item = ET.SubElement(channel, "item")
        for name, value in (("title", deal["title"]), ("link", deal["link"]),
                            ("description", deal["summary"])):
            ET.SubElement(item, name).text = clean(value)
        ET.SubElement(item, "guid", {"isPermaLink": "true"}).text = clean(deal["link"])
        ET.SubElement(item, "pubDate").text = format_datetime(deal["published"], usegmt=True)
        if deal["image"]:
            image_type = mimetypes.guess_type(deal["image"])[0] or "image/jpeg"
            ET.SubElement(item, "enclosure", {"url": clean(deal["image"]), "length": "0", "type": image_type})
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def fetch_page():
    request = urllib.request.Request(SOURCE, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("site/mydealz.xml"))
    args = parser.parse_args(argv)
    try:
        deals = parse_deals(fetch_page())
        if not deals:
            raise ValueError("Keine gültigen Deals gefunden; bisheriger Feed bleibt unverändert.")
        rss = build_rss(deals)
        ET.fromstring(rss)  # Reject invalid XML before touching the destination.
        args.output.parent.mkdir(parents=True, exist_ok=True)
        name = None
        try:
            with tempfile.NamedTemporaryFile(dir=args.output.parent, delete=False) as tmp:
                name = tmp.name
                tmp.write(rss)
            os.replace(name, args.output)
            name = None
        finally:
            if name is not None:
                os.unlink(name)
        print(f"{len(deals)} Deals geschrieben: {args.output}")
        return 0
    except (OSError, ValueError, urllib.error.URLError, ET.ParseError) as exc:
        print(f"Feed-Erstellung fehlgeschlagen: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
