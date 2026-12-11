#!/usr/bin/env python3
"""Cari + unduh FOTO ASLI berlisensi bebas dari Wikimedia Commons, lengkap dengan kredit.

  python3 fetch_photos.py "Kylian Mbappé" mbappe --n 5
  -> assets/photos/mbappe/01.jpg ... + assets/photos/mbappe/credits.json

Hanya lisensi yang boleh dipakai ulang: CC0, Public domain, CC BY, CC BY-SA.
(CC BY/BY-SA wajib mencantumkan kredit -> credits.json dipakai render utk caption.)
"""
import argparse, html, json, re, sys, time
from pathlib import Path

import requests

UA = {"User-Agent": "BolaShortsBot/0.1 (personal football short-video project)"}
API = "https://commons.wikimedia.org/w/api.php"
OK_LIC = re.compile(r"^(CC0|Public domain|PD|CC BY(?:-SA)? [\d.]+|CC BY(?:-SA)?$)", re.I)
ROOT = Path(__file__).parent / "assets/photos"


def api(params, tries=5):
    for i in range(tries):
        r = requests.get(API, params={**params, "format": "json"}, headers=UA, timeout=30)
        if r.status_code == 200:
            return r.json()
        wait = 4 * (i + 1)
        print(f"  API {r.status_code}, tunggu {wait}s", file=sys.stderr)
        time.sleep(wait)
    sys.exit("Wikimedia API menolak terus (rate limit). Coba lagi nanti.")


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def search(query, n):
    d = api({"action": "query", "generator": "search", "gsrsearch": f"{query} filetype:bitmap",
             "gsrnamespace": 6, "gsrlimit": 40, "prop": "imageinfo",
             "iiprop": "url|size|extmetadata", "iiurlwidth": 1800})
    out = []
    for p in (d.get("query", {}).get("pages", {}) or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = strip(md.get("LicenseShortName", {}).get("value"))
        if not lic or not OK_LIC.match(lic):
            continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if h < 1100 or w < 700:        # terlalu kecil utk full-frame 1080x1920
            continue
        out.append({
            "title": p["title"].replace("File:", ""), "license": lic,
            "artist": strip(md.get("Artist", {}).get("value"))[:80],
            "page": ii.get("descriptionurl"), "thumb": ii.get("thumburl") or ii.get("url"),
            "w": w, "h": h, "index": p.get("index", 99),
            "desc": strip(md.get("ImageDescription", {}).get("value"))[:160],
            "date": strip(md.get("DateTimeOriginal", {}).get("value"))[:30],
        })
    out.sort(key=lambda x: (x["index"], -x["h"]))
    return out[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query"); ap.add_argument("name"); ap.add_argument("--n", type=int, default=5)
    a = ap.parse_args()
    dest = ROOT / a.name; dest.mkdir(parents=True, exist_ok=True)
    hits = search(a.query, a.n)
    credits = []
    for i, h in enumerate(hits, 1):
        time.sleep(1.2)
        r = requests.get(h["thumb"], headers=UA, timeout=60)
        if r.status_code != 200:
            print(f"  skip {h['title']} (HTTP {r.status_code})"); continue
        f = dest / f"{i:02d}.jpg"; f.write_bytes(r.content)
        h["file"] = f.name; credits.append(h)
        print(f"{f.name}  {h['w']}x{h['h']}  {h['license']:<12} {h['title'][:60]}  [{h['artist'][:25]}]")
    (dest / "credits.json").write_text(json.dumps(credits, ensure_ascii=False, indent=1))
    print(f"{len(credits)} foto -> {dest}")


if __name__ == "__main__":
    main()
