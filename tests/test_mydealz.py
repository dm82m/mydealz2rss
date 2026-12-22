import html
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import mydealz


def html_for(*threads):
    components = []
    for thread in threads:
        data = json.dumps({"props": {"thread": thread}}, ensure_ascii=False)
        components.append(f'<article data-vue3="{html.escape(data, quote=True)}"></article>')
    return "<!doctype html><html><body>" + "".join(components) + "</body></html>"


class FeedTest(unittest.TestCase):
    def test_extracts_thread_and_builds_valid_rss(self):
        page = html_for({
            "title": "Angebot & Test", "threadId": 1234,
            "titleSlug": "angebot-test", "type": "Deal",
            "publishedAt": 1735689600, "price": 19.99,
            "nextBestPrice": 29.99, "temperature": 135,
            "merchant": {"merchantName": "Shop & Co"},
            "user": {"username": "Autor"},
            "listCardDescription": "Ein tolles Produkt",
            "mainImage": {"path": "threads/raw/x", "name": "123", "ext": "jpg"},
        })
        deals = mydealz.parse_deals(page)
        self.assertEqual(len(deals), 1)
        rss = ET.fromstring(mydealz.build_rss(deals))
        item = rss.find("./channel/item")
        self.assertIsNotNone(item)
        self.assertEqual(item.findtext("title"), "Angebot & Test")
        self.assertEqual(item.findtext("link"), "https://www.mydealz.de/deals/angebot-test-1234")
        self.assertEqual(item.findtext("guid"), item.findtext("link"))
        self.assertIn("Shop &amp; Co", item.findtext("description"))
        self.assertEqual(item.find("enclosure").get("url"), "https://static.mydealz.de/threads/raw/x/123.jpg")
        self.assertTrue(item.findtext("pubDate").endswith("GMT"))

    def test_png_image_has_matching_enclosure_type(self):
        page = html_for({
            "title": "PNG", "threadId": 1, "titleSlug": "png", "type": "Deal",
            "publishedAt": 1735689600,
            "mainImage": {"path": "threads/raw/x", "name": "one", "ext": "png"},
        })
        rss = ET.fromstring(mydealz.build_rss(mydealz.parse_deals(page)))
        self.assertEqual(rss.find("./channel/item/enclosure").get("type"), "image/png")

    def test_empty_source_keeps_previous_feed(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "mydealz.xml"
            output.write_text("previous feed", encoding="utf-8")
            with patch.object(mydealz, "fetch_page", return_value="<html>no deals</html>"):
                self.assertEqual(mydealz.main(["--output", str(output)]), 1)
            self.assertEqual(output.read_text(encoding="utf-8"), "previous feed")

    def test_voucher_invalid_data_and_duplicates(self):
        thread = {"title": "Gutschein", "threadId": 2, "titleSlug": "gutschein",
                  "type": "Voucher", "publishedAt": 1735689600}
        deals = mydealz.parse_deals(html_for(thread, thread, {"title": "broken"}))
        self.assertEqual(len(deals), 1)
        self.assertEqual(deals[0]["link"], "https://www.mydealz.de/gutscheine/gutschein-2")
        self.assertEqual(deals[0]["image"], "")

    def test_description_escapes_untrusted_html(self):
        thread = {"title": "Example", "threadId": 3, "titleSlug": "x", "type": "Deal",
                  "publishedAt": 1735689600, "listCardDescription": '<script>alert(1)</script>'}
        root = ET.fromstring(mydealz.build_rss(mydealz.parse_deals(html_for(thread))))
        description = root.findtext("./channel/item/description")
        self.assertIn("&lt;script&gt;", description)
        self.assertNotIn("<script>", description)


if __name__ == "__main__":
    unittest.main()
