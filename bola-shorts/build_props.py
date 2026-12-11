#!/usr/bin/env python3
"""episode(v2).json + out/<id>/{voice.mp3,words.json} -> remotion/props.json + aset di remotion/public.

  python3 build_props.py episodes/2026-12-10-mbappe.v2.json
Lalu: cd remotion && npx remotion render src/Root.tsx Main ../out/<id>/<id>.mp4 --props=props.json
(render.sh membungkus semuanya.)
"""
import json, re, shutil, subprocess, sys, wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parent
PUB = ROOT / "remotion/public"


def duration(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(p)],
                                capture_output=True, text=True, check=True).stdout)


def credit_for(src):
    """Kredit otomatis: foto Wikimedia (credits.json per folder) atau klip Pexels."""
    parts = Path(src).parts
    if parts[0] == "photos":
        cj = ROOT / "assets/photos" / parts[1] / "credits.json"
        if cj.exists():
            for c in json.loads(cj.read_text()):
                if c["file"] == parts[2]:
                    who = c["artist"] or "Wikimedia Commons"
                    return f"Foto: {who} / Wikimedia Commons ({c['license']})"
    if parts[0] == "broll":
        cj = ROOT / "assets/broll/credits.json"
        c = json.loads(cj.read_text()).get(Path(src).stem)
        if c:
            return f"Video: {c['by']} / Pexels"
    return None


def prep_media(m):
    src = m["src"]
    dst = PUB / src
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists() or dst.stat().st_size != (ROOT / "assets" / src).stat().st_size:
        shutil.copy2(ROOT / "assets" / src, dst)
    m.setdefault("credit", credit_for(src))
    return m


def build_sfx(scenes, total, path, sr=44100):
    """Whoosh+pop di tiap cut; 'boom' bass di scene bertanda boom."""
    buf = np.zeros(int((total + 1) * sr), np.float32)
    rng = np.random.default_rng(7)
    for s in scenes[1:]:
        c = s["start"]; n = int(0.28 * sr); tt = np.linspace(0, 0.28, n)
        noise = np.convolve(rng.standard_normal(n), np.ones(28) / 28, "same")
        whoosh = noise * np.exp(-tt * 14) * 0.9
        pop = np.sin(2 * np.pi * (520 - 1500 * tt) * tt) * np.exp(-tt * 26)
        x = (whoosh * 0.5 + pop * 0.9).astype(np.float32) * 0.5
        if s.get("boom"):
            nb = int(0.5 * sr); tb = np.linspace(0, 0.5, nb)
            x2 = np.zeros(nb, np.float32); x2[:n] += x
            x = x2 + (np.sin(2 * np.pi * (95 - 120 * tb) * tb) * np.exp(-tb * 7) * 0.95).astype(np.float32)
        i = max(0, int((c - 0.04) * sr)); buf[i:i + len(x)] += x[: len(buf) - i]
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(buf, -1, 1) * 30000).astype("<i2").tobytes())


def main():
    ep_path = Path(sys.argv[1]); ep = json.loads(ep_path.read_text()); eid = ep["id"]
    work = ROOT / "out" / eid
    voice = work / "voice.mp3"; words = json.loads((work / "words.json").read_text())
    total = duration(voice) + 0.4
    counts = [len(sc["text"].split()) for sc in ep["scenes"]]
    if sum(counts) != len(words):
        sys.exit(f"jumlah kata naskah ({sum(counts)}) != words.json ({len(words)}) -> samakan teks dengan VO")

    PUB.mkdir(parents=True, exist_ok=True)
    (PUB / "fonts").mkdir(exist_ok=True); shutil.copy2(ROOT / "assets/fonts/Anton-Regular.ttf", PUB / "fonts/Anton-Regular.ttf")
    rng = np.random.default_rng(3)
    from PIL import Image
    Image.fromarray(rng.integers(0, 256, (512, 512), dtype=np.uint8), "L").convert("RGBA").save(PUB / "grain.png")

    scenes, chunks, i = [], [], 0
    firsts, lasts = [], []
    for c in counts:
        seg = words[i:i + c]; i += c; firsts.append(seg[0]["start"]); lasts.append(seg[-1]["end"])
    cuts = [(lasts[k] + firsts[k + 1]) / 2 for k in range(len(counts) - 1)]
    bounds = [0.0] + cuts + [total]

    i = 0
    for k, sc in enumerate(ep["scenes"]):
        seg = words[i:i + counts[k]]; i += counts[k]
        hl = {re.sub(r"\W", "", h).lower() for h in sc.get("hl", [])}
        ws = [{"text": re.sub(r"[.,!?]+$", "", w["text"]), "start": w["start"], "end": w["end"],
               "hl": re.sub(r"\W", "", w["text"]).lower() in hl} for w in seg]
        cur = []
        for j, w in enumerate(seg):
            cur.append(ws[j])
            if len(cur) == 3 or re.search(r"[,.!?]$", w["text"]) or j == len(seg) - 1:
                chunks.append({"start": cur[0]["start"], "end": cur[-1]["end"], "words": cur}); cur = []
        bg = json.loads(json.dumps(sc["bg"]))
        if bg["type"] == "panels":
            bg["panels"] = [prep_media(p) for p in bg["panels"]]
        else:
            prep_media(bg)
        scenes.append({"start": bounds[k], "end": bounds[k + 1], "bg": bg, "stat": sc.get("stat"),
                       "sticker": sc.get("sticker"), "boom": sc.get("boom", False)})

    edir = PUB / "ep" / eid; edir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(voice, edir / "voice.mp3")
    build_sfx(scenes, total, edir / "sfx.wav")
    bgm = None
    if (ROOT / "assets/bgm.mp3").exists():
        shutil.copy2(ROOT / "assets/bgm.mp3", edir / "bgm.mp3"); bgm = f"ep/{eid}/bgm.mp3"
    props = {"durationSec": total, "brand": ep.get("brand", ""), "voice": f"ep/{eid}/voice.mp3",
             "sfx": f"ep/{eid}/sfx.wav", "bgm": bgm, "scenes": scenes, "chunks": chunks}
    (ROOT / "remotion/props.json").write_text(json.dumps(props, ensure_ascii=False))
    print(f"props OK: {len(scenes)} scene, {len(chunks)} chunk subtitle, {total:.1f}s")


if __name__ == "__main__":
    main()
