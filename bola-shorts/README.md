# bola-shorts

Mesin video bola vertikal 9:16 bergaya `@taktik.tipsi` (motion graphic, full-frame), up to date dengan berita.
Output: MP4 1080x1920 + caption/hashtag/sumber di JSON episode. Posting tetap manual.
Panduan kerja lengkap untuk Claude ada di skill: `.claude/skills/bola-shorts/SKILL.md` (dipanggil dengan `/bola-shorts`).

## Alur (v2, Remotion)
1. `python3 fetch_news.py --hours 36 --full 6` → `out/news.json`; pilih topik (campur: rekor, transfer, hasil, bola lokal).
2. Tulis `episodes/<id>.v2.json` (naskah + storyboard; contoh: `episodes/2026-12-10-mbappe.v2.json`).
3. Visual legal: `python3 fetch_photos.py "<query>" <nama>` (foto CC Wikimedia) + klip stok Pexels di `assets/broll/`.
4. `python3 vo_script.py episodes/<id>.v2.json` → naskah VO (angka dieja) → **kamu generate VO di Google AI Studio**.
5. `python3 align_voice.py episodes/<id>.v2.json vo.mp3` → `out/<id>/voice.mp3` + `words.json` (timing dari energi suara).
6. `./render.sh episodes/<id>.v2.json` → `out/<id>/<id>.mp4` (± 3 menit). Opsional `assets/bgm.mp3`.

## Batasan yang sengaja dijaga
- Tidak menarik klip siaran pertandingan (risiko mute/strike). Klip highlight milik/izin sendiri: taruh di `assets/broll/`.
- Kredit foto/video tampil otomatis di video; sertakan di caption bila lisensinya CC BY.
- Sumber berita andal hanya CNN Indonesia; cross-check angka dengan sumber kedua.
- `edge-tts` tidak dipakai (butuh WebSocket, tidak didukung proxy sandbox).

## Akurasi align_voice.py
Diukur ke ground truth ElevenLabs (episode Mbappé): rata-rata ±0,14 dtk, p90 ±0,32 dtk, maks ±0,9 dtk. Untuk presisi penuh, transkripsi VO ke `words.json` berformat `[{"text","start","end"}]`.

## Pipeline v1 (deprecated)
`render.py` + `episodes/<id>.json` (kartu Pillow + ffmpeg, tampak seperti slide). Disimpan untuk referensi.
