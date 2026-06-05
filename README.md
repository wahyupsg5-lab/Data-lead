# Leading Data Lab (Railway)

Satu service yang: (1) menarik data historis **funding / open interest / long-short ratio**
lewat REST, dan (2) mengumpulkan **order-flow (taker buy/sell) + likuidasi** secara LIVE
lewat WebSocket. Hasil disimpan sebagai CSV yang bisa diunduh dan dikirim ke Claude.

## Deploy di Railway
1. Buat repo GitHub berisi semua file ini, lalu **New Project -> Deploy from GitHub** di Railway.
   (Railway baca `requirements.txt` via Nixpacks dan `Procfile` untuk perintah start.)
2. **WAJIB pasang Volume** agar data tidak hilang saat redeploy:
   - Railway -> service -> **Variables/Volumes -> add Volume**, mount mis. `/data`.
   - Railway otomatis mengisi `RAILWAY_VOLUME_MOUNT_PATH`; app langsung memakainya.
3. (Opsional) set variable `COINS` = daftar koin dipisah koma untuk mengubah default.
4. Buka URL service yang diberikan Railway.

## Cara pakai
- **Tarik historis**: di halaman, tekan tombol "Tarik historis" (sekali jalan, beberapa menit).
- **Live**: collector order-flow/likuidasi jalan otomatis sejak service hidup. Biarkan
  beberapa hari/minggu agar data menumpuk (tidak ada backfill).
- **Kirim ke Claude**: tekan "ZIP semua CSV" untuk unduh `leading_data_all.zip`, lalu kirim.

## Endpoint
- `/`            dashboard
- `/fetch`       mulai tarik historis (background)
- `/status`      status & log tarik historis
- `/files`       daftar file JSON
- `/download/<folder>/<name>`  unduh satu CSV
- `/zipall`      unduh semua sebagai zip
- `/health`      health check

## Format file
- `leading_data/<COIN>_funding.csv` : `ts, funding`
- `leading_data/<COIN>_oi_1h.csv`   : `ts, oi`
- `leading_data/<COIN>_lsr_1h.csv`  : `ts, buyRatio, sellRatio`
- `leading_data/<COIN>_kline_1h.csv` : `ts, open, high, low, close, volume`
- `leading_data/<COIN>_kline_5m.csv` : `ts, open, high, low, close, volume`
- `flow_data/<COIN>_flowliq_5m.csv` : `bucket_sec, symbol, taker_buy, taker_sell, liq_long, liq_short`

## Catatan
- OI: Bybit hanya menyimpan window terbatas (bukan full 2025) — ambil apa adanya.
- L/S ratio: hanya ~500 titik terakhir.
- Konvensi sisi likuidasi (`liq_long`/`liq_short`) ditebak di `collector.py` — verifikasi sampel.
- Likuidasi historis instan: pakai vendor (Coinglass / Tardis.dev) bila tak mau menunggu.
