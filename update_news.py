import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

RSS_URL = "https://www.theverge.com/rss/index.xml"
OUTPUT_FILE = "news.json"

STYLES = [
    {"chip": "ИИ & Индустрия", "chipClass": "chip-blue", "emoji": "🤖", "bg": "var(--blue-container)", "color": "var(--blue)"},
    {"chip": "Технологии", "chipClass": "chip-lavender", "emoji": "⚡", "bg": "var(--lavender-container)", "color": "var(--lavender)"},
    {"chip": "Гаджеты", "chipClass": "chip-peach", "emoji": "📱", "bg": "var(--peach-container)", "color": "var(--peach)"},
]


def clean_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:220] + ("..." if len(text) > 220 else "")


def fetch_news():
    req = urllib.request.Request(RSS_URL, headers={"User-Agent": "JORa-NewsBot/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entries = root.findall("atom:entry", ns)

    items = []
    for i, entry in enumerate(entries[:3]):
        title_el = entry.find("atom:title", ns)
        link_el = entry.find("atom:link", ns)
        summary_el = entry.find("atom:content", ns) or entry.find("atom:summary", ns)

        title = clean_html(title_el.text if title_el is not None else "Без заголовка")
        link = link_el.attrib.get("href", "https://www.theverge.com") if link_el is not None else "https://www.theverge.com"
        summary = clean_html(summary_el.text if summary_el is not None else "")
        style = STYLES[i % len(STYLES)]

        items.append({
            "id": f"news{i+1}",
            "title": title,
            "summary": summary or "Свежий материал с The Verge. Нажми «Читать источник», чтобы открыть полную статью.",
            "link": link,
            "source": "The Verge",
            "chip": style["chip"],
            "chipClass": style["chipClass"],
            "emoji": style["emoji"],
            "bg": style["bg"],
            "color": style["color"],
        })

    data = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "items": items,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    fetch_news()
