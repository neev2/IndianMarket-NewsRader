import hashlib
import re
import sys
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import feedparser
import requests
from bs4 import BeautifulSoup
from sources import RSS_SOURCES, NOISE_PATTERNS, CATALYST_SIGNALS

IST = timezone(timedelta(hours=5, minutes=30))
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
}


def clean_html(raw: str) -> str:
    if not raw:
        return ""
    text = BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()


def parse_timestamp(entry) -> datetime:
    for field in ("published", "updated", "pubDate"):
        val = entry.get(field)
        if val:
            try:
                dt = parsedate_to_datetime(val)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.astimezone(IST)
            except Exception:
                pass
    if entry.get("published_parsed"):
        try:
            t = entry.published_parsed
            return datetime(*t[:6], tzinfo=timezone.utc).astimezone(IST)
        except Exception:
            pass
    return datetime.now(IST)


def normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def is_noise(title: str, summary: str) -> bool:
    blob = f"{title} {summary}".lower()
    return any(pat in blob for pat in NOISE_PATTERNS)


def signal_score(title: str, summary: str, weight: float) -> float:
    blob = f"{title} {summary}".lower()
    hits = sum(1 for kw in CATALYST_SIGNALS if kw in blob)
    return round((hits + 1) * weight, 2)


def fetch_latest_news(max_age_hours: int = 72, max_items: int = 35) -> list[dict]:
    cutoff = datetime.now(IST) - timedelta(hours=max_age_hours)
    seen_hashes = set()
    seen_titles = []
    collected = []

    for src in RSS_SOURCES:
        try:
            resp = requests.get(src["url"], headers=HEADERS, timeout=15)
            resp.raise_for_status()
            feed = feedparser.parse(resp.content)
        except Exception as e:
            print(f"[WARN] Failed to fetch {src['name']}: {e}")
            continue

        for entry in feed.entries[:25]:
            title = clean_html(entry.get("title", ""))
            link = (entry.get("link") or "").strip()
            summary = clean_html(entry.get("summary") or entry.get("description") or "")

            if not title or not link or len(title) < 20:
                continue
            if is_noise(title, summary):
                continue

            pub_dt = parse_timestamp(entry)
            if pub_dt < cutoff:
                continue

            item_id = hashlib.sha256(link.encode("utf-8")).hexdigest()[:12]
            if item_id in seen_hashes:
                continue

            norm = normalize_title(title)
            words = set(norm.split())
            if any(
                len(words & prev) / max(len(words | prev), 1) > 0.65
                for prev in seen_titles
            ):
                continue

            seen_hashes.add(item_id)
            seen_titles.append(words)

            score = signal_score(title, summary, src["weight"])
            collected.append({
                "id": item_id,
                "title": title,
                "summary": summary[:600],
                "url": link,
                "source": src["name"],
                "reliability": src["reliability"],
                "default_category": src["default_category"],
                "published_at": pub_dt.isoformat(),
                "published_ist": pub_dt.strftime("%d %b %Y, %I:%M %p IST"),
                "pre_score": score,
            })

    collected.sort(key=lambda x: (x["pre_score"], x["published_at"]), reverse=True)
    return collected[:max_items]
