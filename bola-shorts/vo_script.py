#!/usr/bin/env python3
"""Cetak naskah VO siap-tempel ke Google AI Studio (angka dieja ke kata Indonesia).

  python3 vo_script.py episodes/<id>.v2.json
Teks di episode JSON tetap pakai angka (untuk subtitle); VO dibaca versi eja.
"""
import json, re, sys

S = ["nol", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan", "sepuluh", "sebelas"]


def terbilang(n):
    if n < 12: return S[n]
    if n < 20: return terbilang(n - 10) + " belas"
    if n < 100: return terbilang(n // 10) + " puluh" + (" " + terbilang(n % 10) if n % 10 else "")
    if n < 200: return "seratus" + (" " + terbilang(n - 100) if n > 100 else "")
    if n < 1000: return terbilang(n // 100) + " ratus" + (" " + terbilang(n % 100) if n % 100 else "")
    if n < 2000: return "seribu" + (" " + terbilang(n - 1000) if n > 1000 else "")
    if n < 10**6: return terbilang(n // 1000) + " ribu" + (" " + terbilang(n % 1000) if n % 1000 else "")
    return str(n)


def spell(t):
    t = re.sub(r"(\d+)-(\d+)", lambda m: f"{terbilang(int(m[1]))} {terbilang(int(m[2]))}", t)  # skor 4-2
    t = re.sub(r"ke-(\d+)", lambda m: "ke" + terbilang(int(m[1])), t)
    return re.sub(r"\d+", lambda m: terbilang(int(m[0])), t)


ep = json.load(open(sys.argv[1]))
print(" ".join(spell(s["text"]) for s in ep["scenes"]))
