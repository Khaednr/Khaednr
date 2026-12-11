#!/usr/bin/env python3
"""VO buatan sendiri (mis. Google AI Studio) + naskah episode -> out/<id>/words.json (+ voice.mp3).

  python3 align_voice.py episodes/<id>.v2.json /path/vo.(mp3|wav|m4a)
  python3 align_voice.py episodes/<id>.v2.json vo.mp3 --check out/<id>/words.json   # ukur akurasi vs ground truth

Tanpa model/jaringan: naskah sudah diketahui, jadi yang dicari cuma TIMING.
1. Energi suara (RMS 10 ms) -> segmen bicara & jeda nyata.
2. Naskah dipecah di tanda baca (. , ? ! ;) -> tiap potongan "dipaku" ke jeda terdekat.
3. Kata dalam satu potongan dibagi sesuai bobot panjang huruf di dalam waktu bicara aktif.
Akurasi umumnya +-0.1-0.15 dtk; cukup untuk subtitle per-kata & cut scene. Kalau mau presisi
karaoke penuh, transkripsikan VO dengan ElevenLabs Scribe (creative_transcribe_audio) dan simpan
sebagai words.json berformat [{"text","start","end"}] -- build_props.py menerimanya sama saja.
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parent
SR = 16000
HOP = 160  # 10 ms


def load_mono(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def speech_mask(x):
    n = len(x) // HOP
    rms = np.sqrt((x[: n * HOP].reshape(n, HOP) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(rms)
    hi = np.percentile(db, 95)
    thr = max(hi - 32, np.percentile(db, 10) + 6)
    m = db > thr
    # tutup lubang kecil (<=90 ms), buang bunyi pendek (<50 ms)
    def runs(mask, val):
        out, i = [], 0
        while i < len(mask):
            if mask[i] == val:
                j = i
                while j < len(mask) and mask[j] == val:
                    j += 1
                out.append((i, j)); i = j
            else:
                i += 1
        return out
    for a, b in runs(m, False):
        if b - a <= 9 and a > 0 and b < len(m):
            m[a:b] = True
    for a, b in runs(m, True):
        if b - a < 5:
            m[a:b] = False
    return m, runs


def tokenize(script):
    return [w for w in script.split() if re.search(r"\w", w)]


def weight(w):
    """Bobot durasi ucap. Angka dibaca panjang ("88" = "delapan puluh delapan"), jadi ~8 huruf per digit."""
    core = re.sub(r"\W", "", w)
    digits = sum(c.isdigit() for c in core)
    return max(len(core) - digits, 0) + 8 * digits + 1.0 if core else 1.0


def align(words, mask, runs):
    segs = runs(mask, True)
    if not segs:
        sys.exit("Tidak ada suara terdeteksi di file VO.")
    t0, t1 = segs[0][0], segs[-1][1]
    # jeda internal >= 120 ms sebagai kandidat batas potongan
    gaps = [(a, b) for a, b in runs(mask, False) if a > t0 and b < t1 and b - a >= 12]
    # peta waktu-aktif (tanpa jeda panjang) <-> waktu nyata
    wt = np.array([weight(w) for w in words])
    cum = np.concatenate([[0], np.cumsum(wt)])
    active = np.where(mask[t0:t1])[0] + t0  # frame berbicara
    if len(active) < len(words):
        active = np.arange(t0, t1)
    def pos_of(frac):  # frame nyata pada fraksi tertentu dari waktu bicara
        return int(active[min(int(frac * len(active)), len(active) - 1)])
    # indeks kata yang diakhiri tanda baca -> batas potongan
    cuts = [i + 1 for i, w in enumerate(words[:-1]) if re.search(r"[.,?!;:]$", w)]
    bounds = {0: t0, len(words): t1}
    last, a_idx, a_fr = t0, 0, t0  # jangkar: kata & frame terakhir yang sudah terpaku
    for ci in cuts:
        # taksiran relatif ke jangkar terakhir -> drift (mis. angka dibaca panjang) tidak menumpuk
        remain = active[active >= a_fr]
        frac = (cum[ci] - cum[a_idx]) / max(cum[-1] - cum[a_idx], 1e-9)
        guess = int(remain[min(int(frac * len(remain)), len(remain) - 1)])
        cand = [g for g in gaps if g[0] > last and abs((g[0] + g[1]) / 2 - guess) <= 100]  # +-1 dtk
        if cand:
            g = min(cand, key=lambda g: abs((g[0] + g[1]) / 2 - guess) - 0.6 * (g[1] - g[0]))
            bounds[ci] = (g[0] + g[1]) // 2; last = g[1]; a_idx, a_fr = ci, g[1]
    keys = sorted(bounds)
    out = []
    for a, b in zip(keys[:-1], keys[1:]):
        fa, fb = bounds[a], bounds[b]
        # rentang bicara dalam potongan (buang jeda tepi)
        idx = np.where(mask[fa:fb])[0]
        s = fa + (idx[0] if len(idx) else 0); e = fa + (idx[-1] + 1 if len(idx) else fb - fa)
        w = wt[a:b]; c = np.concatenate([[0], np.cumsum(w)]) / w.sum()
        for k in range(b - a):
            out.append({"text": words[a + k], "start": round((s + c[k] * (e - s)) * HOP / SR, 2),
                        "end": round((s + c[k + 1] * (e - s)) * HOP / SR - 0.04, 2)})
    return out


def check(est, truth):
    d = np.array([abs(a["start"] - b["start"]) for a, b in zip(est, truth)])
    print(f"cek vs ground truth: rata-rata {d.mean():.3f}s | p90 {np.percentile(d, 90):.3f}s | maks {d.max():.3f}s")


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    ep = json.loads(Path(a[0]).read_text()); vo = Path(a[1])
    words = tokenize(" ".join(s["text"] for s in ep["scenes"]))
    mask, runs = speech_mask(load_mono(vo))
    est = align(words, mask, runs)
    work = ROOT / "out" / ep["id"]; work.mkdir(parents=True, exist_ok=True)
    if "--check" in a:
        check(est, json.loads(Path(a[a.index("--check") + 1]).read_text())); return
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vo), "-ar", "44100", "-b:a", "192k", str(work / "voice.mp3")], check=True)
    (work / "words.json").write_text(json.dumps(est, ensure_ascii=False))
    print(f"OK: {len(est)} kata, VO {est[-1]['end']:.1f}s -> {work}/words.json. Lanjut: ./render.sh {a[0]}")


if __name__ == "__main__":
    main()
