import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

PHONES_FILE = "phones.json"

# Все 9 брендов, за которыми следит скрипт
BRANDS = [
    ("Apple", ["iphone", "apple"]),
    ("Samsung", ["samsung", "galaxy"]),
    ("Google", ["pixel", "google pixel"]),
    ("Sony", ["xperia", "sony"]),
    ("Poco", ["poco"]),
    ("Redmi", ["redmi"]),
    ("Xiaomi", ["xiaomi"]),
    ("Oppo", ["oppo", "find x", "reno"]),
    ("Vivo", ["vivo", "iqoo"]),
]

# RSS-ленты, где мгновенно выходят все мировые анонсы смартфонов
FEEDS = [
    {"name": "3DNews", "url": "https://3dnews.ru/news/rss/"},
    {"name": "Rozetked", "url": "https://rozetked.me/rss"},
    {"name": "Habr", "url": "https://habr.com/ru/rss/news/?fl=ru"},
]

PHONE_KEYWORDS = [
    "смартфон", "iphone", "galaxy", "pixel", "xperia",
    "redmi", "poco", "xiaomi", "oppo", "vivo", "представ", "анонс", "выш", "релиз"
]

def clean_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def detect_brand(title: str):
    low = title.lower()
    for brand_name, keys in BRANDS:
        for k in keys:
            if k in low:
                return brand_name
    return None

def is_phone_news(title: str, summary: str) -> bool:
    blob = f"{title} {summary}".lower()
    return any(k in blob for k in PHONE_KEYWORDS)

def load_existing():
    try:
        with open(PHONES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def fetch_new_phones():
    existing = load_existing()
    existing_urls = {p.get("url") for p in existing}
    new_items = []

    for feed in FEEDS:
        try:
            req = urllib.request.Request(feed["url"], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            for item in root.findall(".//item")[:20]:
                title = clean_html(item.findtext("title", ""))
                link = item.findtext("link", "").strip()
                summary = clean_html(item.findtext("description", ""))

                if not link or link in existing_urls:
                    continue

                brand = detect_brand(title)
                if not brand or not is_phone_news(title, summary):
                    continue

                new_items.append({
                    "brand": brand,
                    "series": "Новинка 2026",
                    "model": title[:70] + ("…" if len(title) > 70 else ""),
                    "price": "Скоро в продаже",
                    "memory": "Уточняется по анонсу",
                    "cameras": "Подробности в статье",
                    "weight": "—",
                    "colors": "Зависит от региона",
                    "colorDots": ["#202124", "#e8eaed", "#a8c7fa"],
                    "image": f"https://placehold.co/600x400/1e1f20/a8c7fa?text={brand}+New",
                    "url": link
                })
                existing_urls.add(link)
        except Exception as e:
            print(f"Ошибка при чтении {feed['name']}: {e}")

    # Добавляем свежие карточки в начало списка и ограничиваем до 30 штук
    combined = (new_items + existing)[:30]
    with open(PHONES_FILE, "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)
    print(f"Готово! Найдено новинок: {len(new_items)}. Всего в каталоге: {len(combined)}")

if __name__ == "__main__":
    fetch_new_phones()
