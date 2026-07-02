from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pandas as pd
import streamlit as st

from components.charts import candlestick_chart, high_low_area, histogram, line_chart, rsi_chart
from components.kpi import kpi_card
from components.style import inject_css
from config.db import get_engine, test_connection
from config.settings import load_settings
from services.indicators import add_moving_averages, add_returns, add_rsi
from services.ticker_repository import TickerRepository
from utils.formatting import compact_number, rupiah

st.set_page_config(
    page_title="Bitcoin / Indodax MySQL Dashboard",
    page_icon="₿",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()

BUCKET_OPTIONS = {
    "1 menit": 60,
    "5 menit": 300,
    "15 menit": 900,
    "1 jam": 3600,
    "4 jam": 14400,
    "1 hari": 86400,
}


def clear_all_cache() -> None:
    st.cache_data.clear()


def as_float_or_none(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except Exception:
        return None


def datetime_from_inputs(prefix: str, default: datetime | None = None) -> datetime:
    default = default or datetime.now()
    d = st.date_input(f"Tanggal {prefix}", value=default.date(), key=f"date_{prefix}")
    t = st.time_input(f"Jam {prefix}", value=default.time().replace(microsecond=0), key=f"time_{prefix}")
    return datetime.combine(d, t)


def row_value(df: pd.DataFrame, column: str) -> Any:
    if df.empty or not column or column not in df.columns:
        return None
    return df.iloc[0][column]


def build_value_inputs(prefix: str, col, with_timestamp: bool = True) -> dict[str, Any]:
    values: dict[str, Any] = {}
    values["symbol"] = st.text_input("Pair / Symbol", value="btc_idr", key=f"{prefix}_symbol")
    if with_timestamp:
        values["timestamp"] = datetime_from_inputs(prefix)
    values["price"] = as_float_or_none(st.text_input("Price", key=f"{prefix}_price", placeholder="Contoh: 1223000"))
    if col.low_24:
        values["low_24"] = as_float_or_none(st.text_input("Low 24h", key=f"{prefix}_low24"))
    if col.high_24:
        values["high_24"] = as_float_or_none(st.text_input("High 24h", key=f"{prefix}_high24"))
    if col.volume:
        values["volume"] = as_float_or_none(st.text_input("Volume", key=f"{prefix}_volume"))
    if col.has_ohlc:
        st.caption("Field OHLC hanya dipakai kalau tabel kamu memang punya kolom open/high/low/close.")
        values["open"] = as_float_or_none(st.text_input("Open", key=f"{prefix}_open"))
        values["high"] = as_float_or_none(st.text_input("High", key=f"{prefix}_high"))
        values["low"] = as_float_or_none(st.text_input("Low", key=f"{prefix}_low"))
        values["close"] = as_float_or_none(st.text_input("Close", key=f"{prefix}_close"))
    return values


try:
    db_settings, col_settings = load_settings()
except Exception as exc:
    st.error(f"Konfigurasi belum valid: {exc}")
    st.stop()

engine = get_engine(db_settings)
repo = TickerRepository(engine, db_settings, col_settings)

with st.sidebar:
    st.title("₿ Bitcoin DB")
    st.caption("Streamlit + MySQL + Plotly")
    if st.button("Refresh data/cache"):
        clear_all_cache()
        st.rerun()
    with st.expander("Konfigurasi aktif", expanded=False):
        st.write(f"Host: `{db_settings.host}:{db_settings.port}`")
        st.write(f"Database: `{db_settings.database}`")
        st.write(f"Tabel: `{db_settings.table}`")
        st.write("Kolom:")
        st.json(col_settings.__dict__)

try:
    test_connection(engine)
except Exception as exc:
    st.error("Gagal konek ke MySQL. Cek `.streamlit/secrets.toml` atau `.env`.")
    st.exception(exc)
    st.stop()

try:
    symbols = repo.distinct_symbols()
except Exception:
    symbols = []

with st.sidebar:
    if symbols:
        selected_symbol = st.selectbox("Pair utama", symbols, index=0)
    else:
        selected_symbol = st.text_input("Pair utama", value="btc_idr")

st.title("Bitcoin / Indodax MySQL Dashboard")
st.markdown(
    "<span class='small-note'>Dashboard untuk membaca jutaan data ticker dari MySQL/phpMyAdmin, "
    "menyajikan tabel 500 data per halaman, CRUD, candlestick dari last_price, indikator, serta analitik harga.</span>",
    unsafe_allow_html=True,
)

tab_dashboard, tab_data, tab_chart, tab_analytics, tab_tools = st.tabs(
    ["Dashboard", "Data & CRUD", "Candlestick", "Analitik", "Tools"]
)

with tab_dashboard:
    st.subheader("Ringkasan")
    try:
        latest = repo.latest_row(selected_symbol)
        total = repo.count_rows(symbol=selected_symbol)
    except Exception as exc:
        st.error("Gagal membaca ringkasan data.")
        st.exception(exc)
        latest = pd.DataFrame()
        total = 0

    latest_price = row_value(latest, col_settings.price)
    low_24 = row_value(latest, col_settings.low_24)
    high_24 = row_value(latest, col_settings.high_24)
    last_time = row_value(latest, col_settings.timestamp)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Harga terakhir", rupiah(latest_price), f"Pair: {selected_symbol}")
    with c2:
        kpi_card("Low 24h", rupiah(low_24), "Dari kolom low_24 bila tersedia")
    with c3:
        kpi_card("High 24h", rupiah(high_24), "Dari kolom high_24 bila tersedia")
    with c4:
        kpi_card("Total baris pair", compact_number(total), f"Update terakhir: {last_time if last_time is not None else '-'}")

    st.divider()
    st.markdown("#### Data terbaru")
    if latest.empty:
        st.info("Belum ada data untuk pair ini, atau nama pair belum sesuai dengan isi tabel.")
    else:
        st.dataframe(latest, use_container_width=True, hide_index=True)

    with st.expander("Catatan penting soal low_24/high_24 dan candlestick"):
        st.write(
            "Kalau tabel kamu hanya berisi `last_price`, `low_24h`, dan `high_24h`, maka `low_24h/high_24h` adalah statistik 24 jam, "
            "bukan OHLC candle murni. Aplikasi ini tetap bisa membuat candlestick dari snapshot `price` dengan cara mengelompokkan data "
            "per interval waktu, lalu mengambil open dari harga pertama, high dari harga maksimum, low dari harga minimum, dan close dari harga terakhir. "
            "Kalau tabel kamu sudah punya kolom `open/high/low/close`, isi mapping kolom OHLC di `.env` atau `secrets.toml`."
        )

with tab_data:
    st.subheader("Read + Pagination 500 Data per Page")
    f1, f2, f3, f4 = st.columns([1.2, 1.2, .8, .8])
    with f1:
        search = st.text_input("Search ID / Pair", placeholder="btc_idr, ai_idr, id...")
    with f2:
        symbol_filter = st.selectbox("Filter Pair", [""] + symbols, index=0) if symbols else st.text_input("Filter Pair", value="")
    with f3:
        per_page = st.number_input("Per page", min_value=10, max_value=500, value=500, step=10)
    with f4:
        page = st.number_input("Page", min_value=1, value=int(st.session_state.get("page", 1)), step=1)
    st.session_state["page"] = int(page)

    try:
        total_filtered = repo.count_rows(search=search, symbol=symbol_filter)
        max_page = max(1, (total_filtered + int(per_page) - 1) // int(per_page))
        if st.session_state["page"] > max_page:
            st.session_state["page"] = max_page
        data = repo.fetch_page(st.session_state["page"], int(per_page), search=search, symbol=symbol_filter)
        st.caption(f"Total hasil: {total_filtered:,} baris | Page {st.session_state['page']:,} / {max_page:,}")
        nav1, nav2, nav3 = st.columns([.8, .8, 5])
        with nav1:
            if st.button("← Prev", disabled=st.session_state["page"] <= 1):
                st.session_state["page"] -= 1
                st.rerun()
        with nav2:
            if st.button("Next →", disabled=st.session_state["page"] >= max_page):
                st.session_state["page"] += 1
                st.rerun()
        st.dataframe(data, use_container_width=True, hide_index=True, height=520)
    except Exception as exc:
        st.error("Gagal membaca data tabel.")
        st.exception(exc)

    st.divider()
    crud1, crud2, crud3 = st.columns(3)
    with crud1:
        with st.expander("Create data", expanded=False):
            with st.form("create_form"):
                values = build_value_inputs("create", col_settings, with_timestamp=True)
                submitted = st.form_submit_button("Simpan")
                if submitted:
                    try:
                        new_id = repo.insert_row(values)
                        clear_all_cache()
                        st.success(f"Data berhasil dibuat. ID baru: {new_id}")
                    except Exception as exc:
                        st.error("Gagal create data.")
                        st.exception(exc)
    with crud2:
        with st.expander("Update data", expanded=False):
            with st.form("update_form"):
                row_id = st.text_input("ID yang diupdate", key="update_id")
                st.caption("Isi hanya field yang ingin diubah.")
                values = build_value_inputs("update", col_settings, with_timestamp=False)
                update_timestamp = st.checkbox("Ubah timestamp juga?", key="update_ts_check")
                if update_timestamp:
                    values["timestamp"] = datetime_from_inputs("update_timestamp")
                submitted = st.form_submit_button("Update")
                if submitted:
                    try:
                        affected = repo.update_row(row_id, values)
                        clear_all_cache()
                        st.success(f"Update selesai. Baris terdampak: {affected}")
                    except Exception as exc:
                        st.error("Gagal update data.")
                        st.exception(exc)
    with crud3:
        with st.expander("Delete data", expanded=False):
            with st.form("delete_form"):
                row_id = st.text_input("ID yang dihapus", key="delete_id")
                confirm = st.checkbox("Saya yakin ingin menghapus data ini")
                submitted = st.form_submit_button("Delete")
                if submitted:
                    if not confirm:
                        st.warning("Centang konfirmasi dulu sebelum delete.")
                    else:
                        try:
                            affected = repo.delete_row(row_id)
                            clear_all_cache()
                            st.success(f"Delete selesai. Baris terdampak: {affected}")
                        except Exception as exc:
                            st.error("Gagal delete data.")
                            st.exception(exc)

with tab_chart:
    st.subheader("Candlestick Bitcoin")
    today = datetime.now().date()
    cc1, cc2, cc3, cc4 = st.columns([1.1, 1, 1, 1])
    with cc1:
        chart_symbol = st.selectbox("Pair", symbols if symbols else [selected_symbol], index=0, key="chart_symbol")
    with cc2:
        start_date = st.date_input("Dari tanggal", value=today - timedelta(days=30), key="chart_start")
    with cc3:
        end_date = st.date_input("Sampai tanggal", value=today, key="chart_end")
    with cc4:
        bucket_label = st.selectbox("Interval candle", list(BUCKET_OPTIONS.keys()), index=2)

    try:
        candles = repo.fetch_candles(
            chart_symbol,
            start_date,
            end_date,
            bucket_seconds=BUCKET_OPTIONS[bucket_label],
            max_candles=2200,
        )
        if candles.empty:
            st.info("Data candle kosong. Cek pair, rentang tanggal, atau mapping kolom timestamp/price.")
        else:
            candles = add_moving_averages(candles, windows=(7, 25))
            st.plotly_chart(
                candlestick_chart(candles, f"{chart_symbol} | Candle {bucket_label}"),
                use_container_width=True,
                theme=None,
            )
            st.download_button(
                "Download candle CSV",
                data=candles.to_csv(index=False).encode("utf-8"),
                file_name=f"candles_{chart_symbol}_{bucket_label}.csv",
                mime="text/csv",
            )
    except Exception as exc:
        st.error("Gagal membuat candlestick.")
        st.exception(exc)

with tab_analytics:
    st.subheader("Analitik Harga")
    a1, a2, a3, a4 = st.columns([1.1, 1, 1, 1])
    with a1:
        analytic_symbol = st.selectbox("Pair analitik", symbols if symbols else [selected_symbol], index=0, key="analytic_symbol")
    with a2:
        analytic_start = st.date_input("Dari", value=datetime.now().date() - timedelta(days=30), key="analytic_start")
    with a3:
        analytic_end = st.date_input("Sampai", value=datetime.now().date(), key="analytic_end")
    with a4:
        analytic_bucket = st.selectbox("Bucket", list(BUCKET_OPTIONS.keys()), index=2, key="analytic_bucket")

    try:
        series = repo.fetch_price_series(
            analytic_symbol,
            analytic_start,
            analytic_end,
            bucket_seconds=BUCKET_OPTIONS[analytic_bucket],
            max_points=5000,
        )
        if series.empty:
            st.info("Data analitik kosong.")
        else:
            series = add_returns(series, price_col="price")
            series = add_rsi(series, price_col="price", period=14)
            p1, p2 = st.columns(2)
            with p1:
                st.plotly_chart(line_chart(series, "price", "Rata-rata Harga per Bucket"), use_container_width=True, theme=None)
            with p2:
                st.plotly_chart(high_low_area(series), use_container_width=True, theme=None)
            p3, p4 = st.columns(2)
            with p3:
                st.plotly_chart(histogram(series, "return_pct", "Distribusi Return (%)"), use_container_width=True, theme=None)
            with p4:
                st.plotly_chart(line_chart(series, "volatility_24", "Rolling Volatility 24 Bucket"), use_container_width=True, theme=None)
            p5, p6 = st.columns(2)
            with p5:
                st.plotly_chart(rsi_chart(series), use_container_width=True, theme=None)
            with p6:
                st.plotly_chart(line_chart(series, "drawdown_pct", "Drawdown (%)"), use_container_width=True, theme=None)
    except Exception as exc:
        st.error("Gagal membuat analitik.")
        st.exception(exc)

with tab_tools:
    st.subheader("Tools Database")
    t1, t2 = st.columns([1.1, 1])
    with t1:
        st.markdown("#### Struktur kolom tabel")
        try:
            st.dataframe(repo.table_columns(), use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error("Gagal membaca struktur tabel.")
            st.exception(exc)
    with t2:
        st.markdown("#### Mode data")
        if col_settings.has_ohlc:
            st.markdown("<span class='status-ok'>OHLC asli aktif.</span>", unsafe_allow_html=True)
            st.write("Candlestick memakai kolom open/high/low/close langsung dari tabel.")
        else:
            st.markdown("<span class='status-warn'>Snapshot ticker aktif.</span>", unsafe_allow_html=True)
            st.write("Candlestick dibuat dari agregasi `price` per interval waktu.")
        st.markdown("#### Saran index untuk 6 juta row")
        st.code(
            f"""
CREATE INDEX idx_{db_settings.table}_{col_settings.symbol}_{col_settings.timestamp}
ON {db_settings.table} ({col_settings.symbol}, {col_settings.timestamp});

CREATE INDEX idx_{db_settings.table}_{col_settings.timestamp}
ON {db_settings.table} ({col_settings.timestamp});
            """.strip(),
            language="sql",
        )

st.caption("Dibuat untuk project bitcoin-python. Sesuaikan nama tabel/kolom di `.env` atau `.streamlit/secrets.toml`.")
