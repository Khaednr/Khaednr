---
name: bola-shorts
description: Bikin video pendek bola vertikal 9:16 (TikTok/Reels/Shorts) bergaya motion-graphic dari berita bola terbaru, untuk akun @taktik.tipsi. Pakai saat user minta "buatin konten bola", "video berita bola hari ini", "episode baru", transfer/hasil laga/rekor pemain, atau menyebut bola-shorts. VO dibuat user sendiri di Google AI Studio; skill ini mencari berita, menulis naskah, mengumpulkan foto/footage legal, lalu render lewat Remotion.
---

# bola-shorts

Pipeline: berita RSS → pilih topik → naskah + storyboard (JSON) → foto CC & stok footage → **user bikin VO di Google AI Studio** → align timing → render Remotion → QA → kirim + caption.
Semua kode di `bola-shorts/` (repo root). Bahasa kerja: Indonesia santai (bro/bre ok). Hasil harus siap pakai, jangan teori panjang.

## Aturan keras
- **Jangan** scrape/unduh footage siaran pertandingan (risiko mute/strike). Visual hanya: foto Wikimedia Commons berlisensi CC (kredit otomatis), klip stok Pexels (kredit otomatis), ilustrasi AI, kartu data, atau klip yang user taruh sendiri di `assets/broll/` (bg `type:"video"`).
- **Jangan generate VO sendiri.** VO = tugas user (Google AI Studio). Jangan memanggil ElevenLabs/TTS apa pun kecuali user minta eksplisit.
- Jangan keluarkan biaya (kredit vidIQ/ElevenLabs, dsb.) tanpa tanya dulu. `vidiq_find_broll` 1 kredit/panggilan: sebut dulu.
- Fakta wajib dicek: angka kunci (skor, rekor, menit) cocokkan ≥2 sumber kalau bisa; kalau cuma 1 sumber, bilang ke user. Bedakan fakta vs perkiraan.
- Jangan buat PR/commit kecuali diminta (branch dev: `claude/nifty-pasteur-4s5dyd`). Jangan disable TLS; proxy CA di `/root/.ccr/ca-bundle.crt`.
- Visual QA wajib (lihat langkah 8) sebelum menyatakan final.

## Alur kerja

### 1. Berita & pilihan topik
```
cd bola-shorts && python3 fetch_news.py --hours 36 --full 6
```
Hanya CNN Indonesia yang andal (Antara kadang basi; Detik/Kompas/dll gagal di sandbox). Tambah sumber kedua lewat `firecrawl_search` untuk cross-check. Tawarkan **3–5 kandidat, campur jenis**: perbandingan/rekor pemain, transfer, hasil laga, bola lokal (Timnas/Liga 1), kontroversi (VAR/offside). Target 1–2 video/hari; **user yang memilih dan posting**. Jangan fokus pemain saja.

### 2. Naskah (± 40–50 dtk, 9–12 scene, 2–4 dtk/scene)
Pola yang terbukti (dari konten user): **hook kontras/angka** → fakta bertingkat → pembanding → **CTA pertanyaan biner** untuk komentar. Gaya gaul, kalimat pendek, 1 ide per scene. Simpan sebagai `episodes/<tanggal>-<slug>.v2.json`. Skema (contoh lengkap: `episodes/2026-12-10-mbappe.v2.json`):
```
{id, brand:"@taktik.tipsi", title, caption, hashtags[], sources:[{name,url}],
 scenes:[{ text,              # teks subtitle (boleh angka)
           hl:["kata kunci"], # di-highlight kuning
           bg:{type:"photo", src:"photos/<nama>/NN.jpg", focus:[x,y]}   # 0..1, titik fokus crop
              | {type:"video", src:"broll/<file>.mp4", vstart:3}
              | {type:"panels", layout:"diag"|"rows", panels:[{type:"photo",src,focus,label}]},
           stat:{big,label,tag,pos:"top|mid|low"},   # angka counting-up; pakai pos:"low" jika ada wajah di atas
           sticker:{text,rot,pos:"tl|c|..",color}, boom:true }]}      # boom = zoom+bass di cut itu
```
Total kata di semua `text` harus sama dengan kata di VO (aligner memakai naskah ini). Hindari scene tanpa visual spesifik; variasikan bg (foto / panel split / video) tiap 1–2 scene.

### 3. Visual legal
- Foto: `python3 fetch_photos.py "<query>" <nama> --n 5` → `assets/photos/<nama>/NN.jpg` + `credits.json` (hanya CC0/PD/CC BY/BY-SA; min tinggi 1100 px). Wikimedia suka 429: skrip sudah backoff; cek hasilnya **dilihat langsung** (Read gambar) sebelum dipakai — buang patung/foto buram/salah orang. Foto kecil (<900 px lebar) terlihat soft saat di-zoom.
- Footage: `vidiq_find_broll` (vertikal 1080x1920, Pexels) → simpan ke `assets/broll/<nama>.mp4`, daftarkan kredit di `assets/broll/credits.json` (`{nama:{by,page,license}}`). Aset bergenre umum (stadion, suporter) sudah ada: `night_match`, `crowd_celebrate`, `aerial_stadium`.
- Foto/footage sudah ada di `assets/` tidak di-commit (gitignore) — kalau hilang, unduh ulang.

### 4. Serahkan naskah VO ke user (BERHENTI di sini)
```
python3 vo_script.py episodes/<id>.v2.json
```
Cetak naskah dengan **angka dieja** (mis. "delapan puluh delapan") supaya terbaca benar oleh TTS. Kirim ke user dalam blok kode + saran gaya untuk AI Studio, kira-kira:
> Bacakan dalam Bahasa Indonesia gaul, energik ala kreator konten bola TikTok, tempo cepat, tegas di angka dan nama, jeda singkat di tiap tanda baca. Jangan tambah/kurangi kata.

Minta user kirim file audio (mp3/wav/m4a) dan taruh di path yang bisa dibaca (mis. `bola-shorts/vo/<id>.mp3`). Jangan lanjut sebelum audio ada. Kalau user mengubah kata di VO, naskah JSON harus disamakan.

### 5. Align timing
```
python3 align_voice.py episodes/<id>.v2.json <file-vo> 
```
Menulis `out/<id>/voice.mp3` + `words.json` dari energi suara + jeda nyata (tanpa model/jaringan). Akurasi terukur terhadap ground truth ElevenLabs: rata-rata ±0,14 dtk, p90 ±0,32 dtk, maks ±0,9 dtk. Kalau subtitle terasa meleset di bagian tertentu, atau VO ada jeda/napas panjang yang tak sesuai tanda baca: transkripsi dengan `creative_transcribe_audio` (ElevenLabs Scribe; tanya biaya dulu) dan simpan sebagai `out/<id>/words.json` berformat `[{"text","start","end"}]` — `build_props.py` menerima keduanya. Tambahkan koma/titik di naskah JSON di tempat VO benar-benar berjeda agar snapping lebih akurat.

### 6. Render
```
./render.sh episodes/<id>.v2.json        # ± 3 menit, 1080x1920@30, output out/<id>/<id>.mp4
```
Jalankan di background bila perlu (`> /tmp/render.log`). Musik latar opsional: taruh `assets/bgm.mp3` (otomatis di-mix volume 0,16; user yang menyediakan/memilih — tanya sebelum generate musik berbayar). Preview cepat satu frame: `cd remotion && npx remotion still src/Root.tsx Main /tmp/f.png --frame=120 --props=props.json --scale=0.5 --browser-executable=$BROWSER_EXE`.

### 7. Teks di layar & kredit
Kredit foto/video otomatis tampil kecil di tiap scene dan harus ikut di caption bila platform meminta atribusi CC BY. Caption + hashtag ada di JSON (`caption`, `hashtags`) — tulis ulang bila berita berubah.

### 8. QA sebelum kirim
- `ffprobe`: 1080x1920, h264, durasi ≈ VO + 0,4 dtk. `volumedetect`: tidak clip (max < −1 dB).
- Contact sheet: `ffmpeg -ss t -i x.mp4 -frames:v 1 -vf scale=270:-1` ~10 titik → `tile=5x2` → lihat dengan Read. Cek: wajah tidak tertutup angka/stiker, subtitle tidak tumpang tindih / terpotong, tidak ada foto salah orang, label panel tidak di bawah subtitle, kredit terbaca, subtitle sinkron di 3 titik acak.
- Kompres untuk kirim: `ffmpeg -i in.mp4 -c:v libx264 -crf 24 -c:a copy -movflags +faststart share.mp4` (≈45 MB; asli ≈115 MB), kirim dengan SendUserFile.
- Laporkan jujur: apa yang sudah dicek, apa yang belum, sumber fakta, foto yang soft.

## Referensi cepat
| File | Fungsi |
|---|---|
| `fetch_news.py` | RSS → `out/news.json` |
| `fetch_photos.py` | foto CC Wikimedia + kredit |
| `vo_script.py` | naskah VO eja angka untuk AI Studio |
| `align_voice.py` | VO user → `words.json` |
| `build_props.py` | episode+VO → `remotion/props.json`, SFX, kredit |
| `render.sh` | render akhir |
| `remotion/src/Main.tsx` | komponen: punch zoom, wipe, stat, split, sticker, subtitle per kata |
| `render.py`, `episodes/*.json` (tanpa `.v2`) | pipeline v1 (slide, deprecated) |

## Gaya (dari konten user)
Hook kontras → pola berulang "yang satu X, yang satu Y" → CTA biner; hard cut ke beat, zoom pop, slow-mo, split-screen, subtitle bold kuning per kata. Hindari tampilan "slide PowerPoint": selalu full-bleed, selalu ada gerak di tiap scene.
