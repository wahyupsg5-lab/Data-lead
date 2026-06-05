# Leading Data Lab (Railway) — SEMUA koin

Auto-tarik data untuk **semua** linear USDT perpetual di Bybit (tanpa daftar manual).

## Yang ditarik (level 1 jam, untuk skrining lintas-semesta)
- `leading_data/<COIN>_funding.csv`  : `ts, funding`
- `leading_data/<COIN>_oi_1h.csv`    : `ts, oi`
- `leading_data/<COIN>_kline_1h.csv` : `ts, open, high, low, close, volume`

5m & LSR **tidak** ditarik di sini (5m x ratusan koin = ukuran GB & berjam-jam).
Tarik 5m hanya untuk koin yang lolos skrining nanti.

## Live (background)
- `flow_data/<COIN>_flowliq_5m.csv` : order-flow + likuidasi semua koin.
  CATATAN: publicTrade untuk ratusan koin = bandwidth besar; pakai plan Railway memadai.

## Deploy
1. Push semua file ke GitHub -> Railway Deploy from GitHub.
2. **Pasang Volume** (mount mis. `/data`) -> data aman saat redeploy.
3. Buka URL -> tekan "Tarik historis SEMUA koin" (proses 2-4 jam, jalan di background).
4. "ZIP semua CSV" -> kirim ke Claude.

## Endpoint
`/` dashboard | `/fetch` mulai tarik | `/status` log | `/files` daftar | `/zipall` unduh semua | `/health`

## Catatan
- OI window mengikuti yang disediakan Bybit.
- Banyak koin baru listing -> histori pendek; itu wajar.
- Rate limit: sleep sudah dipasang; kalau kena limit, jeda otomatis lalu lanjut.
