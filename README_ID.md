# ADDVANE Autonomous Starter

Starter kit backend untuk alur kerja enam agen AI ADDVANE: NOVA, PIXEL, ARTHUR, ATLAS, VICTOR, dan ELLA.

## Status dan batasan
- Ini adalah starter kit, bukan layanan yang sudah di-deploy atau aktif 24/7.
- Worker memeriksa antrean setiap 20 detik dan menjalankan agen secara berurutan.
- Agen menghasilkan analisis/teks. Belum ada integrasi Canva, marketplace, pembayaran, WhatsApp, email, atau media sosial.
- Dashboard web adalah panel uji sederhana, bukan autentikasi produksi.
- Sebelum produksi, tambahkan autentikasi kuat, pembatasan akses CORS, rate limit, logging, backup, monitoring, dan penanganan retry.

## Environment variables
Atur di dashboard hosting (jangan commit rahasia ke GitHub):
- `DATABASE_URL`: connection string PostgreSQL Supabase. Gunakan Session Pooler dan pastikan password di-URL-encode bila mengandung karakter khusus.
- `OPENAI_API_KEY`: API key dari OpenAI Platform.
- `OPENAI_MODEL`: model API yang tersedia di akun, default `gpt-4.1-mini`.
- `ADMIN_TOKEN`: token acak panjang untuk melindungi endpoint admin.

## Deploy
1. Unggah isi repositori ke GitHub Private.
2. Hubungkan repositori ke layanan hosting container yang mendukung Docker.
3. Atur environment variables di hosting.
4. Deploy dan periksa `/health`.
5. Buka `web/index.html` secara lokal atau host secara terpisah, lalu isi alamat API dan token admin.

## Catatan database
Aplikasi membuat tabel `jobs` otomatis saat startup. Untuk produksi, gunakan migrasi database dan kredensial terbatas. Jangan gunakan kredensial database di browser.
