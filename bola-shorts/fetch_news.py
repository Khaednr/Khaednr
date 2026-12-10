#!/usr/bin/env python3
"""Kumpulkan berita bola terbaru dari RSS -> out/news.json.

Pakai:
  python3 fetch_news.py                 # ambil semua feed, filter bola, 36 jam terakhir
  python3 fetch_news.py --hours 24 --full 6   # + ambil teks artikel utk 6 teratas

Tidak ada API key. Hanya RSS publik + teks artikel utk bahan fakta (tidak di-repost).
"""
import argparse, json, re, sys, time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import feedparser, requests

UA = {"User-Agent": "BolaShortsBot/0.1 (personal football short-video project)"}
OUT = Path(__file__).parent / "out"

# Feed yang sudah dites jalan. Tambah di sini kalau nemu feed baru.
FEEDS = {
    "CNN Indonesia": "https://www.cnnindonesia.com/olahraga/rss",
    "Antara": "https://www.antaranews.com/rss/olahraga.xml",
    "Detik Sepakbola": "https://sport-www.detik.com/sepakbola/rss",
    "Kompas Bola": "https://bola.kompas.com/rss",
    "Suara Bola": "https://www.suara.com/rss/bola",
    "Tribun Bola": "https://www.tribunnews.com/rss/bola",
    "Republika Bola": "https://rss.republika.co.id/rss/olahraga/sepakbola",
}

FOOTBALL = re.compile(
    r"\b(sepak ?bola|liga|gol|timnas|pssi|persib|persija|persebaya|persita|arema|"
    r"real madrid|barcelona|barca|arsenal|chelsea|liverpool|man(chester)? (city|united)|"
    r"mu\b|city\b|spurs|tottenham|inter|milan|juventus|napoli|bayern|dortmund|psg|"
    r"ucl|champions|piala dunia|world cup|premier|serie a|la liga|bundesliga|"
    r"transfer|pelatih|striker|kiper|var\b|messi|ronaldo|haaland|mbapp|vinicius|salah|"
    r"neymar|yamal|bellingham|super league|asean club|u-23|u-20)",
    re.I,
)
# Buang yang bukan bola walau kena kata kunci umum
NOT_FOOTBALL = re.compile(r"\b(nba|basket|bulutangkis|bwf|voli|badminton|tinju|moto ?gp|f1|tenis|ibl)\b", re.I)


def parse_dt(entry):
    for k in ("published", "updated"):
        v = entry.get(k)
        if v:
            try:
                d = parsedate_to_datetime(v)
                return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
            except Exception:
                pass
    return None


def clean(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).strip()


def fetch_feed(name, url):
    try:
        r = requests.get(url, headers=UA, timeout=20)
        if r.status_code != 200:
            return [], f"{name}: HTTP {r.status_code}"
        d = feedparser.parse(r.content)
        return d.entries, None
    except Exception as e:  # jaringan bisa putus; jangan matikan seluruh run
        return [], f"{name}: {type(e).__name__}"


def article_text(url, limit=3500):
    """Teks artikel mentah utk verifikasi fakta (paragraf <p> saja)."""
    try:
        r = requests.get(url, headers=UA, timeout=25)
        html = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", r.text, flags=re.S | re.I)
        # hanya <p> sungguhan (bukan <picture>, <path>, <param>, dst.)
        paras = re.findall(r"<p(?:\s[^>]*)?>(.*?)</p>", html, flags=re.S | re.I)
        paras = [clean(p) for p in paras]
        # buang baris navigasi/iklan pendek; artikel asli berupa kalimat panjang
        paras = [p for p in paras if len(p) > 60 and "Baca juga" not in p[:12]]
        return " ".join(paras)[:limit]
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=int, default=36)
    ap.add_argument("--full", type=int, default=0, help="ambil teks artikel utk N teratas")
    a = ap.parse_args()

    cutoff = datetime.now(timezone.utc) - timedelta(hours=a.hours)
    items, errors, seen = [], [], set()
    for name, url in FEEDS.items():
        entries, err = fetch_feed(name, url)
        if err:
            errors.append(err)
            continue
        for e in entries:
            dt = parse_dt(e)
            title = clean(e.get("title"))
            if not dt or dt < cutoff or not title:
                continue
            blob = f"{title} {clean(e.get('summary'))}"
            if not FOOTBALL.search(blob) or NOT_FOOTBALL.search(title):
                continue
            key = re.sub(r"\W+", "", title.lower())[:60]
            if key in seen:
                continue
            seen.add(key)
            items.append({
                "source": name,
                "title": title,
                "link": e.get("link"),
                "published": dt.astimezone(timezone.utc).isoformat(),
                "summary": clean(e.get("summary"))[:400],
            })
    items.sort(key=lambda x: x["published"], reverse=True)
    for it in items[: a.full]:
        it["text"] = article_text(it["link"])
        time.sleep(1)

    OUT.mkdir(exist_ok=True)
    (OUT / "news.json").write_text(json.dumps(
        {"generated": datetime.now(timezone.utc).isoformat(), "errors": errors, "items": items},
        ensure_ascii=False, indent=2))
    print(f"{len(items)} berita bola ({a.hours} jam terakhir) -> out/news.json")
    for e in errors:
        print("  ! feed gagal:", e, file=sys.stderr)
    for it in items[:15]:
        print(f"- [{it['source']}] {it['title']}")


if __name__ == "__main__":
    main()
