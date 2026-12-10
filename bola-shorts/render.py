#!/usr/bin/env python3
"""episode.json + voice.mp3 -> video 9:16 siap upload (subtitle karaoke, Ken Burns, stiker, SFX).

  python3 render.py episodes/2026-12-10-mbappe.json
  python3 render.py episodes/2026-12-10-mbappe.json --frames   # + ekstrak frame utk QA visual

Tiap scene = satu kalimat naratif (VO dibuat per skrip, jeda antar-kalimat dipakai untuk
memotong scene). Visual scene: {"image": "path"} | {"card": {...}} (lihat make_card).
"""
import argparse, json, re, subprocess, sys, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).parent
FONT = ROOT / "assets/fonts/Anton-Regular.ttf"
YELLOW_HEX, YELLOW_ASS = "#FFE600", "&H0000E6FF&"   # ASS = BGR


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"GAGAL: {' '.join(map(str, cmd))[:300]}\n{r.stderr[-1500:]}")
    return r


def duration(p):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=nw=1:nk=1", str(p)]).stdout)


def font(size):
    return ImageFont.truetype(str(FONT), size)


# ---------- timing: potong scene dari jeda antar-kalimat di VO ----------
def find_gaps(voice, total):
    r = subprocess.run(["ffmpeg", "-i", str(voice), "-af", "silencedetect=n=-32dB:d=0.10",
                        "-f", "null", "-"], capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    gaps = [(s, e) for s, e in zip(starts, ends) if s > 0.15 and e < total - 0.05]
    return gaps


def plan_from_words(words, scenes, total):
    """Pakai timestamp per-kata dari ElevenLabs. Mengembalikan (spans, word_times) atau None."""
    counts = [len(sc["text"].split()) for sc in scenes]
    if sum(counts) != len(words):
        return None
    i, wt, firsts, lasts = 0, [], [], []
    for c in counts:
        seg = words[i:i + c]; i += c
        wt.append([(w["start"], w["end"]) for w in seg]); firsts.append(seg[0]["start"]); lasts.append(seg[-1]["end"])
    cuts = [(lasts[k] + firsts[k + 1]) / 2 for k in range(len(scenes) - 1)]
    bounds = [0.0] + cuts + [total]
    return [(bounds[k], bounds[k + 1]) for k in range(len(scenes))], wt


def plan_timing(voice, scenes, total):
    n = len(scenes)
    gaps = find_gaps(voice, total)
    if len(gaps) >= n - 1:
        gaps = sorted(sorted(gaps, key=lambda g: g[1] - g[0], reverse=True)[: n - 1])
        mode = "jeda-VO"
        cuts = [(s + e) / 2 for s, e in gaps]
        speech = [(0.0 if i == 0 else gaps[i - 1][1], total if i == n - 1 else gaps[i][0]) for i in range(n)]
    else:  # fallback: proporsional jumlah karakter
        mode = "proporsional (jeda VO kurang jelas)"
        w = np.array([len(s["text"]) for s in scenes], float)
        edges = np.cumsum(w) / w.sum() * total
        cuts = list(edges[:-1])
        speech = [((0 if i == 0 else edges[i - 1]), edges[i]) for i in range(n)]
    bounds = [0.0] + cuts + [total]
    return [(bounds[i], bounds[i + 1]) for i in range(n)], speech, mode


# ---------- subtitle karaoke (ASS) ----------
def ass_time(t):
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def build_ass(scenes, spans, speech, path, word_times=None):
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Anton,104,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,2,0,1,9,2,2,70,70,470,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for si, (sc, (vs, ve), (ss, se)) in enumerate(zip(scenes, spans, speech)):
        words = sc["text"].split()
        hl = {re.sub(r"\W", "", h).lower() for h in sc.get("hl", [])}
        wts = np.array([len(re.sub(r"\W", "", w)) + 2 for w in words], float)
        if word_times:
            edges = np.array([t[0] for t in word_times[si]] + [word_times[si][-1][1]])
        else:
            edges = ss + np.concatenate([[0], np.cumsum(wts)]) / wts.sum() * (se - ss)
        # chunk <=3 kata, putus di tanda baca
        chunks, cur = [], []
        for i, w in enumerate(words):
            cur.append(i)
            if len(cur) == 3 or re.search(r"[,.!?]$", w):
                chunks.append(cur); cur = []
        if cur:
            chunks.append(cur)
        for ch in chunks:
            for k in ch:
                t0 = edges[k] if k != 0 else vs
                t1 = edges[k + 1] if k != len(words) - 1 else ve
                parts = []
                for j in ch:
                    word = re.sub(r"[.,!?]+$", "", words[j]).upper()
                    key = re.sub(r"\W", "", words[j]).lower() in hl
                    col = YELLOW_ASS if key else "&H00FFFFFF&"
                    pop = r"\fscx118\fscy118" if j == k else r"\fscx100\fscy100"
                    parts.append(f"{{\\c{col}{pop}}}{word}")
                ev.append(f"Dialogue: 0,{ass_time(t0)},{ass_time(max(t1, t0 + 0.05))},Main,,0,0,0,,{' '.join(parts)}")
    Path(path).write_text(hdr + "\n".join(ev) + "\n", encoding="utf-8")


# ---------- visual: kartu data, stiker, badge ----------
def grad_bg(top=(10, 18, 48), bot=(0, 0, 0)):
    a = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(top) * (1 - a) + np.array(bot) * a).astype("uint8")
    img = Image.fromarray(np.repeat(arr, W, axis=1), "RGB")
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(-H, W, 140):  # garis diagonal tipis ala poster
        d.line([(x, H), (x + H, 0)], fill=(255, 255, 255, 10), width=34)
    return img


def center(d, xy, text, size, fill, stroke=0, maxw=940):
    while font(size).getlength(text) > maxw and size > 28:   # auto-fit biar nggak kepotong
        size -= 4
    d.text(xy, text, font=font(size), fill=fill, anchor="mm", stroke_width=stroke, stroke_fill="black")


def make_card(c, out):
    """Zona aman: konten di y<1200; subtitle menempati y~1250-1450."""
    img = grad_bg(); d = ImageDraw.Draw(img)
    if c.get("tag"):
        center(d, (W // 2, 400), c["tag"].upper(), 62, "#FFFFFF")
    if c["kind"] == "stat":
        center(d, (W // 2, 730), str(c["big"]), c.get("size", 520), YELLOW_HEX, stroke=14)
        center(d, (W // 2, 1040), c["sub"].upper(), 108, "#FFFFFF", stroke=6)
    elif c["kind"] == "score":
        center(d, (W // 2, 580), c["home"].upper(), 92, "#FFFFFF", stroke=5)
        center(d, (W // 2, 830), f"{c['hs']} - {c['as']}", 360, YELLOW_HEX, stroke=12)
        center(d, (W // 2, 1080), c["away"].upper(), 92, "#FFFFFF", stroke=5)
    if c.get("note"):
        center(d, (W // 2, 1160), c["note"].upper(), 54, "#9FB4FF")
    img.save(out)


def make_sticker(s, out):
    text = s["text"].upper()
    f = font(s.get("size", 92))
    l, t, r, b = f.getbbox(text)
    pad = 38
    w, h = r - l + pad * 2, b - t + pad * 2
    im = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12 + 10, 12 + 10, w + 10, h + 10], 26, fill=(0, 0, 0, 255))        # bayangan keras
    d.rounded_rectangle([12, 12, w, h], 26, fill=s.get("color", YELLOW_HEX), outline="black", width=8)
    d.text((12 + w / 2 - 6, 12 + h / 2 - 6), text, font=f, fill="black", anchor="mm")
    im = im.rotate(s.get("rot", -6), expand=True, resample=Image.BICUBIC)
    im.save(out)
    return im.size


def make_badge(text, out):
    f = font(40)
    l, t, r, b = f.getbbox(text)
    im = Image.new("RGBA", (r - l + 56, b - t + 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], 22, fill=(0, 0, 0, 170))
    d.text((im.width / 2, im.height / 2), text, font=f, fill=YELLOW_HEX, anchor="mm")
    im.save(out)


# ---------- klip per scene (Ken Burns + blur bg) ----------
def scene_clip(img, dur, idx, out):
    iw, ih = Image.open(img).size
    cover = ih / iw >= 1.55
    fw = int(max(W, H * iw / ih)) if cover else W
    z = "(1+0.12*t/%f)" % dur if idx % 2 == 0 else "(1.12-0.12*t/%f)" % dur
    fc = (f"[0:v]split[a][b];"
          f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=38:4,eq=brightness=-0.18[bg];"
          f"[b]scale=w='trunc({fw}*{z}/2)*2':h=-2:eval=frame[fg];"
          f"[bg][fg]overlay=x='(W-w)/2':y='(H-h)/2':eval=frame,format=yuv420p[v]")
    sh(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(img),
        "-filter_complex", fc, "-map", "[v]", "-r", str(FPS), "-c:v", "libx264",
        "-preset", "veryfast", "-crf", "19", str(out)])


# ---------- SFX ----------
def build_sfx(cuts, total, path, sr=44100):
    buf = np.zeros(int((total + 1) * sr), np.float32)
    rng = np.random.default_rng(7)
    for c in cuts:
        n = int(0.22 * sr)
        env = np.exp(-np.linspace(0, 7, n))
        noise = rng.standard_normal(n)
        noise = np.convolve(noise, np.ones(24) / 24, "same")          # lowpass kasar = whoosh
        tt = np.linspace(0, 0.22, n)
        pop = np.sin(2 * np.pi * (520 - 1500 * tt) * tt) * np.exp(-tt * 28)
        s = (0.5 * noise * env + 0.9 * pop).astype(np.float32) * 0.5
        i = max(0, int((c - 0.03) * sr)); buf[i:i + n] += s[: len(buf) - i]
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(buf, -1, 1) * 32000).astype("<i2").tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode"); ap.add_argument("--frames", action="store_true"); ap.add_argument("--force", action="store_true", help="render ulang semua scene")
    a = ap.parse_args()
    ep_path = Path(a.episode); ep = json.loads(ep_path.read_text())
    eid = ep["id"]; work = ROOT / "out" / eid; work.mkdir(parents=True, exist_ok=True)
    voice = Path(ep.get("voice") or work / "voice.mp3")
    if not voice.is_absolute():
        voice = ROOT / voice
    if not voice.exists():
        sys.exit(f"VO belum ada: {voice}")
    scenes = ep["scenes"]; total = duration(voice) + 0.35
    wfile = work / "words.json"; word_times = None
    pw = plan_from_words(json.loads(wfile.read_text()), scenes, total) if wfile.exists() else None
    if pw:
        spans, word_times = pw; speech = [(s_, e_) for s_, e_ in spans]; mode = "timestamp per-kata"
    else:
        spans, speech, mode = plan_timing(voice, scenes, total)
    print(f"{len(scenes)} scene, {total:.1f}s, timing: {mode}")

    clips = []
    for i, (sc, (s, e)) in enumerate(zip(scenes, spans)):
        v = sc["visual"]
        if "card" in v:
            img = work / f"card{i}.png"; make_card(v["card"], img)
        else:
            img = ROOT / v["image"]
            if not img.exists():
                sys.exit(f"gambar tidak ada: {img}")
            if v.get("crop") == "square":
                im = Image.open(img); iw_, ih_ = im.size
                x0 = int((iw_ - ih_) * v.get("focus", 0.5)); img2 = work / f"crop{i}.png"
                im.crop((x0, 0, x0 + ih_, ih_)).save(img2); img = img2
        clip = work / f"scene{i:02d}.mp4"
        meta = work / f"scene{i:02d}.key"; key = f"{img.name}|{img.stat().st_mtime}|{e - s:.3f}"
        if a.force or not clip.exists() or not meta.exists() or meta.read_text() != key:
            scene_clip(img, e - s, i, clip); meta.write_text(key)
        clips.append(clip)
    (work / "list.txt").write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
    base = work / "base.mp4"
    sh(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"), "-c", "copy", str(base)])

    build_ass(scenes, spans, speech, work / "subs.ass", word_times)
    build_sfx([s for s, _ in spans[1:]], total, work / "sfx.wav")

    ins = ["-i", str(base), "-i", str(voice), "-i", str(work / "sfx.wav")]
    overlays = []  # (png, x, y, t0, t1)
    badge = work / "badge.png"; make_badge(ep.get("brand", "BOLA UPDATE"), badge); overlays.append((badge, "40", "70", 0, total))
    for i, (sc, (s, e)) in enumerate(zip(scenes, spans)):
        if sc.get("sticker"):
            st = work / f"sticker{i}.png"; sw, sh_ = make_sticker(sc["sticker"], st)
            pos = sc["sticker"].get("pos", "tr")
            x = {"tl": "50", "tr": f"{W - sw - 50}", "c": f"{(W - sw) // 2}"}[pos]
            y = {"tl": "140", "tr": "140", "c": "300"}[pos]
            overlays.append((st, x, y, s + 0.05, e))
    bgm = ROOT / "assets/bgm.mp3"
    for p, *_ in overlays:
        ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total:.2f}", "-i", str(p)]
    if bgm.exists():
        ins += ["-stream_loop", "-1", "-i", str(bgm)]; bi = 3 + len(overlays)
    fc = [f"[0:v]ass=filename={work / 'subs.ass'}:fontsdir={FONT.parent}[v0]"]
    last = "v0"
    for n, (p, x, y, t0, t1) in enumerate(overlays):
        fc.append(f"[{last}][{3 + n}:v]overlay=x={x}:y={y}:enable='between(t,{t0:.2f},{t1:.2f})':format=auto[v{n + 1}]")
        last = f"v{n + 1}"
    if bgm.exists():
        fc.append(f"[1:a]volume=1.0[va];[2:a]volume=0.55[sa];[{bi}:a]volume=0.10[ba];[va][sa][ba]amix=inputs=3:normalize=0:duration=first[aout]")
    else:
        fc.append("[1:a]volume=1.0[va];[2:a]volume=0.55[sa];[va][sa]amix=inputs=2:normalize=0:duration=first[aout]")
    out = work / f"{eid}.mp4"
    sh(["ffmpeg", "-y", *ins, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "[aout]",
        "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-r", str(FPS), "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)])

    cap = ep.get("caption", ep.get("title", ""))
    tags = " ".join(ep.get("hashtags", []))
    srcs = "\n".join(f"- {s['name']}: {s['url']}" for s in ep.get("sources", []))
    (work / "caption.txt").write_text(f"{cap}\n\n{tags}\n\nSumber:\n{srcs}\n", encoding="utf-8")
    print(f"OK -> {out}  ({duration(out):.1f}s, {out.stat().st_size / 1e6:.1f} MB)")
    if a.frames:
        for n, t in enumerate(np.linspace(0.6, total - 0.8, 6)):
            sh(["ffmpeg", "-y", "-ss", f"{t:.2f}", "-i", str(out), "-frames:v", "1", "-vf", "scale=360:-1",
                str(work / f"qa{n}.png")])
        sh(["ffmpeg", "-y", "-i", str(work / "qa%d.png"), "-filter_complex", "tile=6x1", "-frames:v", "1",
            str(work / "contact.png")])
        print("frame QA ->", work)


if __name__ == "__main__":
    main()
