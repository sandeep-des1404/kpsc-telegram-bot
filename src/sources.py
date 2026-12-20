"""News sources: RSS feeds, article text extraction, notable observances."""
import datetime
import json
import re
import urllib.request

import feedparser
from bs4 import BeautifulSoup

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}

FEEDS = [
    ("The Hindu - Karnataka", "https://www.thehindu.com/news/national/karnataka/feeder/default.rss"),
    ("The Hindu - National", "https://www.thehindu.com/news/national/feeder/default.rss"),
    ("The Hindu - Sci-Tech", "https://www.thehindu.com/sci-tech/feeder/default.rss"),
    ("The Hindu - Sport", "https://www.thehindu.com/sport/feeder/default.rss"),
    ("The Hindu - Opinion", "https://www.thehindu.com/opinion/feeder/default.rss"),
    ("Prajavani - Karnataka", "https://www.prajavani.net/stories.rss?section=karnataka-news&time-period=last-7-days"),
    ("Prajavani - National", "https://www.prajavani.net/stories.rss?section=india-news&time-period=last-7-days"),
    ("Prajavani - Economy", "https://www.prajavani.net/stories.rss?section=business&time-period=last-7-days"),
    ("Prajavani - Science", "https://www.prajavani.net/stories.rss?section=science&time-period=last-7-days"),
    ("Prajavani - Opinion", "https://www.prajavani.net/stories.rss?section=op-ed&time-period=last-7-days"),
    ("Indian Express - India", "https://indianexpress.com/section/india/feed/"),
    ("PIB - All Releases", "https://pib.gov.in/RssMain.aspx?ModId=6"),
]

# (month, day) -> (observance_en, observance_kn, facts for the generator)
NOTABLE_DAYS = {
    (1, 26): ("Republic Day (India)", "ಗಣತಂತ್ರ ದಿನ", "Constitution came into force 1950; first R-Day 1950; chief guest tradition"),
    (1, 30): ("Martyrs' Day", "ವೀರವನಿತಾ ದಿನ / ಸರ್ವೋದಯ ದಿನ", "Gandhi assassination 1948"),
    (3, 8): ("International Women's Day", "ಅಂತರರಾಷ್ಟ್ರೀಯ ಮಹಿಳಾ ದಿನಾಚರಣೆ", "UN observance since 1977; theme changes yearly"),
    (3, 22): ("World Water Day", "ವಿಶ್ವ ಜಲ ದಿನ", "UN since 1993"),
    (4, 14): ("Ambedkar Jayanti", "ಅಂಬೇಡ್ಕರ್ ಜಯಂತಿ", "Born 1891; Constitution architect"),
    (4, 22): ("Earth Day", "ಭೂಮಿ ದಿನ", "Since 1970"),
    (5, 1): ("International Labour Day", "ಅಂತರರಾಷ್ಟ್ರೀಯ ಕಾರ್ಮಿಕ ದಿನ", "Haymarket affair 1886"),
    (6, 5): ("World Environment Day", "ವಿಶ್ವ ಪರಿಸರ ದಿನ", "UNEP since 1973"),
    (6, 21): ("International Yoga Day", "ಅಂತರರಾಷ್ಟ್ರೀಯ ಯೋಗ ದಿನ", "UNGA resolution 2014, first celebrated 2015"),
    (7, 11): ("World Population Day", "ವಿಶ್ವ ಜನಸಂಖ್ಯಾ ದಿನ", "UNDP since 1989"),
    (8, 15): ("Independence Day", "ಸ್ವಾತಂತ್ರ್ಯ ದಿನ", "1947"),
    (8, 29): ("National Sports Day", "ರಾಷ್ಟ್ರೀಯ ಕ್ರೀಡಾ ದಿನ", "Dhyan Chand birthday 1905"),
    (9, 5): ("Teachers' Day", "ಶಿಕ್ಷಕರ ದಿನ", "S. Radhakrishnan birthday 1888"),
    (9, 8): ("International Literacy Day", "ಅಂತರರಾಷ್ಟ್ರೀಯ ಸಾಕ್ಷರತಾ ದಿನ", "UNESCO since 1967"),
    (10, 2): ("Gandhi Jayanti / Intl. Day of Non-Violence", "ಗಾಂಧಿ ಜಯಂತಿ", "1869; UN non-violence day since 2007"),
    (10, 16): ("World Food Day", "ವಿಶ್ವ ಆಹಾರ ದಿನ", "FAO founded 1945"),
    (10, 24): ("United Nations Day", "ವಿಶ್ವಸಂಸ್ಥೆ ದಿನ", "UN Charter in force 1945"),
    (10, 31): ("National Unity Day", "ರಾಷ್ಟ್ರೀಯ ಏಕತಾ ದಿನ", "Sardar Patel birthday 1875; Statue of Unity"),
    (11, 1): ("Karnataka Rajyotsava", "ಕರ್ನಾಟಕ ರಾಜ್ಯೋತ್ಸವ", "State formed 1956; renamed Karnataka 1973"),
    (11, 14): ("Children's Day", "ಮಕ್ಕಳ ದಿನ", "Nehru birthday 1889"),
    (11, 26): ("Constitution Day", "ಸಂವಿಧಾನ ದಿನ", "Constitution adopted 1949; observed since 2015"),
    (11, 25): ("Intl. Day for Elimination of Violence against Women", "ಮಹಿಳೆಯರ ಮೇಲಿನ ದೌರ್ಜನ್ಯ ನಿವಾರಣೆಗೆ ಅಂತರರಾಷ್ಟ್ರೀಯ ದಿನ", "UNGA 1999; Mirabal sisters assassination 1960, Dominican Republic; 16 Days of Activism begins"),
    (12, 10): ("Human Rights Day", "ಮಾನವ ಹಕ್ಕುಗಳ ದಿನ", "UDHR adopted 1948"),
    (12, 14): ("National Energy Conservation Day", "ರಾಷ್ಟ್ರೀಯ ಶಕ್ತಿ ಸಂರಕ್ಷಣಾ ದಿನ", "BEE since 1991"),
}


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=timeout).read()


def fetch_candidates(seen_urls, max_age_hours=36, limit_per_feed=8):
    """Return fresh articles not in seen_urls."""
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=max_age_hours)
    out = []
    for name, url in FEEDS:
        try:
            feed = feedparser.parse(_get(url))
        except Exception as e:
            print(f"[sources] feed failed {name}: {e}")
            continue
        for e in feed.entries[:limit_per_feed]:
            link = e.get("link", "")
            if not link or link in seen_urls:
                continue
            ts = None
            for k in ("published_parsed", "updated_parsed"):
                if e.get(k):
                    ts = datetime.datetime(*e[k][:6], tzinfo=datetime.timezone.utc)
                    break
            if ts and ts < cutoff:
                continue
            img = ""
            for key in ("media_content", "enclosures", "media_thumbnail"):
                items = e.get(key) or []
                if items and items[0].get("url"):
                    img = items[0]["url"]
                    break
            out.append({
                "title": re.sub(r"\s+", " ", e.get("title", "")).strip(),
                "url": link,
                "source": name,
                "summary": re.sub(r"<[^>]+>", "", e.get("summary", ""))[:800],
                "published": ts.isoformat() if ts else "",
                "image": img,
            })
    return out


def extract_article_text(url, max_chars=6000):
    try:
        soup = BeautifulSoup(_get(url), "html.parser")
        paras = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
        text = "\n".join(p for p in paras if len(p) > 60)
        return text[:max_chars]
    except Exception as e:
        print(f"[sources] article fetch failed {url}: {e}")
        return ""


def og_image(url):
    try:
        soup = BeautifulSoup(_get(url), "html.parser")
        tag = soup.find("meta", property="og:image")
        return tag["content"] if tag and tag.get("content") else None
    except Exception:
        return None


def today_observance():
    t = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
    return NOTABLE_DAYS.get((t.month, t.day))
