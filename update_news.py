import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

FEEDS = [
    {"name": "3DNews", "url": "https://3dnews.ru/news/rss/", "type": "rss"},
    {"name": "Habr", "url": "https://habr.com/ru/rss/news/?fl=ru", "type": "rss"},
    {"name": "Rozetked", "url": "https://rozetked.me/rss", "type": "rss"},
]
OUTPUT_FILE = "news.json"

CATEGORY_RULES = [
    (["ai", "ии", "нейросет", "openai", "anthropic", "gemini", "llm", "nvidia", "gpt", "claude", "model"], "ai", "ИИ", "chip-blue", "🤖", "var(--blue-container)", "var(--blue)"),
    (["game", "игр", "xbox", "playstation", "nintendo", "steam", "gta", "rpg", "gaming", "warcraft", "halo"], "games", "Геймдев", "chip-lavender", "🎮", "var(--lavender-container)", "var(--lavender)"),
    (["chip", "чип", "процессор", "видеокарт", "cpu", "gpu", "intel", "amd", "apple", "silicon", "robot", "робот", "hardware", "желез", "phone", "смартфон", "планшет", "pixel", "iphone", "xiaomi"], "hardware", "Железо", "chip-peach", "🖥️", "var(--peach-container)", "var(--peach)"),
]

DEFAULT_CAT = ("tech", "Технологии", "chip-mint", "⚡", "var(--mint-container)", "var(--mint)")


def clean_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:200] + ("..." if len(text) > 200 else "")


def detect_category(title: str, summary: str):
    blob = f"{title} {summary}".lower()
    for keywords, cat_id, label, chip_class, emoji, bg, color in CATEGORY_RULES:
        if any(k in blob for k in keywords):
            return cat_id, label, chip_class, emoji, bg, color
    return DEFAULT_CAT


def parse_feed(feed):
    req = urllib.request.Request(feed["url"], headers={"User-Agent": "JORa-NewsBot/2.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    items = []

    if feed["type"] == "atom":
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        for entry in root.findall("atom:entry", ns)[:3]:
            title_el = entry.find("atom:title", ns)
            link_el = entry.find("atom:link", ns)
            summary_el = entry.find("atom:content", ns) or entry.find("atom:summary", ns)
            title = clean_html(title_el.text if title_el is not None else "Без заголовка")
            link = link_el.attrib.get("href", "") if link_el is not None else ""
            summary = clean_html(summary_el.text if summary_el is not None else "")
            items.append((title, summary, link, feed["name"]))
    else:
        for entry in root.findall("./channel/item")[:3]:
            title_el = entry.find("title")
            link_el = entry.find("link")
            desc_el = entry.find("description")
            title = clean_html(title_el.text if title_el is not None else "Без заголовка")
            link = (link_el.text or "").strip() if link_el is not None else ""
            summary = clean_html(desc_el.text if desc_el is not None else "")
            items.append((title, summary, link, feed["name"]))

    return items


def fetch_news():
    collected = []
    idx = 1
    for feed in FEEDS:
        try:
            for title, summary, link, source in parse_feed(feed):
                cat_id, chip, chip_class, emoji, bg, color = detect_category(title, summary)
                collected.append({
                    "id": f"news{idx}",
                    "category": cat_id,
                    "title": title,
                    "summary": summary or f"Свежий материал с {source}.",
                    "link": link,
                    "source": source,
                    "chip": chip,
                    "chipClass": chip_class,
                    "emoji": emoji,
                    "bg": bg,
                    "color": color,
                })
                idx += 1
        except Exception as e:
            print(f"Ошибка загрузки {feed['name']}: {e}")

    data = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "items": collected[:9],
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    fetch_news()
