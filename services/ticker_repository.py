from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

import pandas as pd
import streamlit as st
from sqlalchemy import text
from sqlalchemy.engine import Engine

from config.settings import ColumnSettings, DBSettings


def q(identifier: str) -> str:
    return f"`{identifier}`"


def _dt_start(value: date | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.combine(value, time.min)


def _dt_end(value: date | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.combine(value, time.max)


class TickerRepository:
    def __init__(self, engine: Engine, db: DBSettings, col: ColumnSettings):
        self.engine = engine
        self.db = db
        self.col = col
        self.table = q(db.table)

    def table_columns(self) -> pd.DataFrame:
        sql = text(
            """
            SELECT COLUMN_NAME, DATA_TYPE, COLUMN_TYPE, IS_NULLABLE, COLUMN_KEY, EXTRA
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = :database AND TABLE_NAME = :table
            ORDER BY ORDINAL_POSITION
            """
        )
        with self.engine.connect() as conn:
            return pd.read_sql(sql, conn, params={"database": self.db.database, "table": self.db.table})

    def distinct_symbols(self, limit: int = 300) -> list[str]:
        sql = text(
            f"SELECT DISTINCT {q(self.col.symbol)} AS symbol FROM {self.table} "
            f"WHERE {q(self.col.symbol)} IS NOT NULL ORDER BY {q(self.col.symbol)} LIMIT :limit"
        )
        with self.engine.connect() as conn:
            rows = conn.execute(sql, {"limit": limit}).fetchall()
        return [str(r[0]) for r in rows]

    def _where(self, search: str = "", symbol: str = "") -> tuple[str, dict[str, Any]]:
        clauses: list[str] = []
        params: dict[str, Any] = {}
        if symbol:
            clauses.append(f"{q(self.col.symbol)} = :symbol")
            params["symbol"] = symbol
        if search:
            clauses.append(
                f"(CAST({q(self.col.id)} AS CHAR) LIKE :search OR "
                f"CAST({q(self.col.symbol)} AS CHAR) LIKE :search)"
            )
            params["search"] = f"%{search}%"
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        return where, params

    @st.cache_data(ttl=20, show_spinner=False)
    def count_rows(_self, search: str = "", symbol: str = "") -> int:
        where, params = _self._where(search, symbol)
        sql = text(f"SELECT COUNT(*) FROM {_self.table}{where}")
        with _self.engine.connect() as conn:
            return int(conn.execute(sql, params).scalar() or 0)

    @st.cache_data(ttl=20, show_spinner=False)
    def fetch_page(_self, page: int, per_page: int = 500, search: str = "", symbol: str = "") -> pd.DataFrame:
        page = max(1, page)
        per_page = min(max(10, per_page), 500)
        offset = (page - 1) * per_page
        columns = ", ".join(q(c) for c in _self.col.selectable_columns)
        where, params = _self._where(search, symbol)
        params.update({"limit": per_page, "offset": offset})
        sql = text(
            f"SELECT {columns} FROM {_self.table}{where} "
            f"ORDER BY {q(_self.col.timestamp)} DESC, {q(_self.col.id)} DESC "
            f"LIMIT :limit OFFSET :offset"
        )
        with _self.engine.connect() as conn:
            return pd.read_sql(sql, conn, params=params)

    def insert_row(self, values: dict[str, Any]) -> int:
        allowed = {
            "symbol": self.col.symbol,
            "timestamp": self.col.timestamp,
            "price": self.col.price,
            "low_24": self.col.low_24,
            "high_24": self.col.high_24,
            "volume": self.col.volume,
            "open": self.col.open,
            "high": self.col.high,
            "low": self.col.low,
            "close": self.col.close,
        }
        payload: dict[str, Any] = {}
        cols: list[str] = []
        binds: list[str] = []
        for key, db_col in allowed.items():
            if db_col and key in values and values[key] not in (None, ""):
                bind_name = f"v_{key}"
                cols.append(q(db_col))
                binds.append(f":{bind_name}")
                payload[bind_name] = values[key]
        if not payload:
            raise ValueError("Tidak ada data valid untuk disimpan.")
        sql = text(f"INSERT INTO {self.table} ({', '.join(cols)}) VALUES ({', '.join(binds)})")
        with self.engine.begin() as conn:
            result = conn.execute(sql, payload)
            return int(result.lastrowid or 0)

    def update_row(self, row_id: int | str, values: dict[str, Any]) -> int:
        allowed = {
            "symbol": self.col.symbol,
            "timestamp": self.col.timestamp,
            "price": self.col.price,
            "low_24": self.col.low_24,
            "high_24": self.col.high_24,
            "volume": self.col.volume,
            "open": self.col.open,
            "high": self.col.high,
            "low": self.col.low,
            "close": self.col.close,
        }
        payload: dict[str, Any] = {"row_id": row_id}
        set_parts: list[str] = []
        for key, db_col in allowed.items():
            if db_col and key in values and values[key] not in (None, ""):
                bind_name = f"v_{key}"
                set_parts.append(f"{q(db_col)} = :{bind_name}")
                payload[bind_name] = values[key]
        if not set_parts:
            raise ValueError("Tidak ada field valid untuk diperbarui.")
        sql = text(f"UPDATE {self.table} SET {', '.join(set_parts)} WHERE {q(self.col.id)} = :row_id")
        with self.engine.begin() as conn:
            result = conn.execute(sql, payload)
            return int(result.rowcount or 0)

    def delete_row(self, row_id: int | str) -> int:
        sql = text(f"DELETE FROM {self.table} WHERE {q(self.col.id)} = :row_id")
        with self.engine.begin() as conn:
            result = conn.execute(sql, {"row_id": row_id})
            return int(result.rowcount or 0)

    @st.cache_data(ttl=20, show_spinner=False)
    def latest_row(_self, symbol: str = "") -> pd.DataFrame:
        where, params = _self._where("", symbol)
        columns = ", ".join(q(c) for c in _self.col.selectable_columns)
        sql = text(
            f"SELECT {columns} FROM {_self.table}{where} "
            f"ORDER BY {q(_self.col.timestamp)} DESC, {q(_self.col.id)} DESC LIMIT 1"
        )
        with _self.engine.connect() as conn:
            return pd.read_sql(sql, conn, params=params)

    @st.cache_data(ttl=30, show_spinner=False)
    def fetch_candles(
        _self,
        symbol: str,
        start_date: date,
        end_date: date,
        bucket_seconds: int = 3600,
        max_candles: int = 2000,
    ) -> pd.DataFrame:
        start_dt = _dt_start(start_date)
        end_dt = _dt_end(end_date)
        params = {
            "symbol": symbol,
            "start_dt": start_dt,
            "end_dt": end_dt,
            "bucket": int(bucket_seconds),
            "limit": int(max_candles),
        }
        ts = q(_self.col.timestamp)
        sym = q(_self.col.symbol)

        if _self.col.has_ohlc:
            volume_expr = f"CAST({q(_self.col.volume)} AS DECIMAL(30,10))" if _self.col.volume else "0"
            sql = text(
                f"""
                SELECT
                    {ts} AS time,
                    CAST({q(_self.col.open)} AS DECIMAL(30,10)) AS open,
                    CAST({q(_self.col.high)} AS DECIMAL(30,10)) AS high,
                    CAST({q(_self.col.low)} AS DECIMAL(30,10)) AS low,
                    CAST({q(_self.col.close)} AS DECIMAL(30,10)) AS close,
                    {volume_expr} AS volume
                FROM {_self.table}
                WHERE {sym} = :symbol
                  AND {ts} BETWEEN :start_dt AND :end_dt
                ORDER BY {ts} ASC
                LIMIT :limit
                """
            )
        else:
            volume_expr = f"COALESCE(CAST({q(_self.col.volume)} AS DECIMAL(30,10)),0)" if _self.col.volume else "0"
            sql = text(
                f"""
                SELECT
                    bucket_time AS time,
                    CAST(SUBSTRING_INDEX(GROUP_CONCAT(price_num ORDER BY row_time ASC SEPARATOR ','), ',', 1) AS DECIMAL(30,10)) AS open,
                    MAX(price_num) AS high,
                    MIN(price_num) AS low,
                    CAST(SUBSTRING_INDEX(GROUP_CONCAT(price_num ORDER BY row_time DESC SEPARATOR ','), ',', 1) AS DECIMAL(30,10)) AS close,
                    SUM(volume_num) AS volume
                FROM (
                    SELECT
                        FROM_UNIXTIME(FLOOR(UNIX_TIMESTAMP({ts}) / :bucket) * :bucket) AS bucket_time,
                        {ts} AS row_time,
                        CAST({q(_self.col.price)} AS DECIMAL(30,10)) AS price_num,
                        {volume_expr} AS volume_num
                    FROM {_self.table}
                    WHERE {sym} = :symbol
                      AND {ts} BETWEEN :start_dt AND :end_dt
                      AND {q(_self.col.price)} IS NOT NULL
                ) x
                GROUP BY bucket_time
                ORDER BY bucket_time ASC
                LIMIT :limit
                """
            )
        with _self.engine.connect() as conn:
            df = pd.read_sql(sql, conn, params=params)
        if not df.empty:
            df["time"] = pd.to_datetime(df["time"])
            for c in ["open", "high", "low", "close", "volume"]:
                df[c] = pd.to_numeric(df[c], errors="coerce")
            df = df.dropna(subset=["open", "high", "low", "close"])
        return df

    @st.cache_data(ttl=30, show_spinner=False)
    def fetch_price_series(
        _self,
        symbol: str,
        start_date: date,
        end_date: date,
        bucket_seconds: int = 3600,
        max_points: int = 5000,
    ) -> pd.DataFrame:
        start_dt = _dt_start(start_date)
        end_dt = _dt_end(end_date)
        volume_expr = f"COALESCE(CAST({q(_self.col.volume)} AS DECIMAL(30,10)),0)" if _self.col.volume else "0"
        sql = text(
            f"""
            SELECT
                FROM_UNIXTIME(FLOOR(UNIX_TIMESTAMP({q(_self.col.timestamp)}) / :bucket) * :bucket) AS time,
                AVG(CAST({q(_self.col.price)} AS DECIMAL(30,10))) AS price,
                MIN(CAST({q(_self.col.price)} AS DECIMAL(30,10))) AS low,
                MAX(CAST({q(_self.col.price)} AS DECIMAL(30,10))) AS high,
                SUM({volume_expr}) AS volume
            FROM {_self.table}
            WHERE {q(_self.col.symbol)} = :symbol
              AND {q(_self.col.timestamp)} BETWEEN :start_dt AND :end_dt
              AND {q(_self.col.price)} IS NOT NULL
            GROUP BY time
            ORDER BY time ASC
            LIMIT :limit
            """
        )
        params = {
            "symbol": symbol,
            "start_dt": start_dt,
            "end_dt": end_dt,
            "bucket": int(bucket_seconds),
            "limit": int(max_points),
        }
        with _self.engine.connect() as conn:
            df = pd.read_sql(sql, conn, params=params)
        if not df.empty:
            df["time"] = pd.to_datetime(df["time"])
            for c in ["price", "low", "high", "volume"]:
                df[c] = pd.to_numeric(df[c], errors="coerce")
            df = df.dropna(subset=["price"])
        return df
