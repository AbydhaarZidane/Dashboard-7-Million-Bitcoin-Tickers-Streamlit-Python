# Bitcoin / Indodax MySQL Dashboard - Streamlit

Project ini dibuat untuk membaca jutaan data ticker dari MySQL/phpMyAdmin, lalu menyajikannya lewat Streamlit dengan tabel pagination, CRUD, candlestick, serta analitik harga.

Skema yang dipakai sebagai default sudah disesuaikan dengan screenshot phpMyAdmin kamu:

```text
id | pair | last_price | high_24h | low_24h | created_at
```

Contoh data:

```text
1 | btc_idr | 185830000.00000000 | 190000000.00000000 | 177044100.00000000 | 2025-10-20 15:01:45
```

## Fitur

- Read data dari MySQL
- Pagination maksimal 500 data per halaman
- Search berdasarkan ID atau pair/symbol
- Create, Update, Delete
- Candlestick chart interaktif dari snapshot `last_price`
- Line chart harga
- High-low range chart
- Return distribution
- Rolling volatility
- RSI 14
- Drawdown chart
- Styling Streamlit dark modern dengan aksen Bitcoin

## 1. Struktur project

```text
bitcoin-python/
├── app.py
├── requirements.txt
├── .env.example
├── .streamlit/
│   └── secrets.toml.example
├── config/
│   ├── db.py
│   └── settings.py
├── services/
│   ├── ticker_repository.py
│   └── indicators.py
├── components/
│   ├── charts.py
│   ├── kpi.py
│   └── style.py
├── utils/
│   └── formatting.py
└── sql/
    └── indexes.sql
```

## 2. Instalasi

Buka terminal di folder project, lalu jalankan:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Untuk Linux/Mac:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Konfigurasi database

Copy file `.env.example` menjadi `.env`, lalu sesuaikan nama database dan tabel:

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=
MYSQL_DATABASE=crypto_db
MYSQL_TABLE=ticker_bitcoin

COL_ID=id
COL_SYMBOL=pair
COL_TIMESTAMP=created_at
COL_PRICE=last_price
COL_LOW_24=low_24h
COL_HIGH_24=high_24h
COL_VOLUME=

COL_OPEN=
COL_HIGH=
COL_LOW=
COL_CLOSE=
```

Kalau nama tabel kamu bukan `ticker_bitcoin`, cukup ganti `MYSQL_TABLE`.

Kalau ternyata nama kolom di database benar-benar memakai spasi, contoh `last price`, tulis seperti ini:

```env
COL_PRICE=last price
COL_LOW_24=low 24h
COL_HIGH_24=high 24h
COL_TIMESTAMP=created at
```

Namun kalau masih bisa diubah, lebih rapi pakai underscore seperti `last_price`, `low_24h`, `high_24h`, dan `created_at`.

## 4. Menjalankan aplikasi

```bash
streamlit run app.py
```

Aplikasi akan terbuka di browser, biasanya pada alamat:

```text
http://localhost:8501
```

## 5. Penjelasan candlestick

Tabel pada screenshot belum punya kolom candle asli seperti:

```text
open | high | low | close | volume
```

Karena itu aplikasi membuat candlestick dari `last_price` dengan cara mengelompokkan data per interval waktu:

- `open`: harga pertama pada interval
- `high`: harga tertinggi pada interval
- `low`: harga terendah pada interval
- `close`: harga terakhir pada interval

Kolom `high_24h` dan `low_24h` tetap ditampilkan sebagai data ringkasan 24 jam dari exchange, tetapi tidak dipaksa menjadi candle asli.

Kalau nanti tabel kamu sudah punya OHLC asli, isi bagian ini di `.env`:

```env
COL_OPEN=open
COL_HIGH=high
COL_LOW=low
COL_CLOSE=close
```

## 6. Penting untuk 6 juta row

Agar data tidak berat, jalankan index berikut di phpMyAdmin atau MySQL client. Sesuaikan nama tabel bila berbeda:

```sql
CREATE INDEX idx_ticker_pair_created_at
ON ticker_bitcoin (pair, created_at);

CREATE INDEX idx_ticker_created_at
ON ticker_bitcoin (created_at);

CREATE INDEX idx_ticker_pair
ON ticker_bitcoin (pair);

CREATE INDEX idx_ticker_created_id
ON ticker_bitcoin (created_at, id);
```

Pagination `LIMIT OFFSET` tetap bisa melambat kalau lompat ke page yang sangat jauh. Untuk project UAS, model ini sudah aman dan mudah dipahami. Untuk versi produksi, lebih bagus memakai keyset pagination berbasis `id` atau `created_at`.

## 7. Catatan dependency

Library utama yang dipakai:

- Streamlit untuk dashboard web
- Pandas untuk manipulasi data
- NumPy untuk perhitungan numerik
- Plotly untuk candlestick dan chart interaktif
- SQLAlchemy + mysql-connector-python untuk koneksi MySQL
- python-dotenv untuk konfigurasi `.env`
