# bola-shorts

Mesin bikin video bola vertikal (9:16) bergaya `@taktik.tipsi`, tetap up to date dengan berita.
Hasil akhir: MP4 1080x1920 + `caption.txt` (caption, hashtag, sumber). Posting tetap manual.

## Alur harian (1–2 video)
1. **Berita** — `python3 fetch_news.py --hours 36 --full 8` -> `out/news.json` (RSS CNN Indonesia; feed lain bisa ditambah di `FEEDS`).
2. **Pilih + verifikasi** — pilih 1–2 cerita paling panas, kunci fakta (skor, menit, angka) dari isi artikel. Jangan nulis angka yang tidak ada di sumber.
3. **Naskah** — `episodes/<tanggal>-<slug>.json`. Satu scene = satu kalimat. Pola: hook kontras/angka -> data -> "yang satu X, yang satu Y" -> CTA pilihan biner.
4. **Suara** — ElevenLabs (voice Alqis `XotCjwyXKZut9iYp5lQ8`, model `eleven_v4`), simpan `out/<id>/voice.mp3` + `out/<id>/words.json` (timestamp per kata -> subtitle karaoke presisi).
5. **Visual** — ilustrasi pop-art (`assets/illustrations/`), kartu data (dirender otomatis dari JSON), atau foto/klip milik sendiri.
6. **Render** — `python3 render.py episodes/<id>.json --frames` -> `out/<id>/<id>.mp4` + `contact.png` untuk QA visual.

## Batasan yang sengaja dijaga
- **Tidak menarik klip pertandingan broadcaster** (hak cipta; risiko mute/strike pada akun). Pakai ilustrasi, kartu data, atau klip yang kamu punya haknya.
- Foto Wikimedia/Openverse **tidak bisa diakses dari sandbox cloud** (429/blokir). Dari laptop sendiri bisa; taruh foto di `assets/photos/` dan tulis kreditnya di caption sesuai lisensi.
- Feed berita saat ini 1 sumber utama (CNN Indonesia). Cross-check angka penting dengan sumber kedua sebelum posting.
- `edge-tts` tidak dipakai: butuh WebSocket, tidak didukung proxy sandbox.

## Biaya per video (ElevenLabs, ukuran sebenarnya episode pertama)
Suara 48 dtk ≈ 636 kredit (~US$0.06); tiap ilustrasi ≈ 190 kredit (~US$0.02).

## Format `episodes/*.json`
`scenes[].text` (satu kalimat), `hl` (kata kunci kuning), `visual` = `{image, crop:"square", focus:0..1}` atau
`{card:{kind:"stat"|"score", tag, big, sub, note}}`, `sticker` = `{text, pos:"tl|tr|c", rot, color}`.
Subtitle dihitung dari `words.json`; jika tidak ada, fallback ke jeda suara / proporsi karakter.
