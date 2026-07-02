from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Optional

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_COLUMN_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_ ]*$")


def _secret(section: str, key: str, default: str | int = ""):
    try:
        return st.secrets.get(section, {}).get(key, default)
    except Exception:
        return default


def _env_or_secret(env_name: str, section: str, key: str, default: str = "") -> str:
    value = os.getenv(env_name)
    if value is not None:
        return value
    secret_value = _secret(section, key, default)
    return str(secret_value) if secret_value is not None else default


def _clean_identifier(value: str, fallback: str = "") -> str:
    value = (value or "").strip()
    if not value:
        return fallback
    if not _IDENTIFIER.match(value):
        raise ValueError(
            f"Nama database/tabel tidak valid: {value!r}. Gunakan huruf, angka, dan underscore saja."
        )
    return value


def _clean_column(value: str, fallback: str = "") -> str:
    value = (value or "").strip()
    if not value:
        return fallback
    # Aman untuk MySQL karena setiap kolom di-query memakai backtick.
    # Spasi tetap diizinkan untuk berjaga-jaga kalau kolom lama bernama `last price`.
    if not _COLUMN_IDENTIFIER.match(value):
        raise ValueError(
            f"Nama kolom tidak valid: {value!r}. Gunakan huruf, angka, underscore, atau spasi."
        )
    return value


@dataclass(frozen=True)
class DBSettings:
    host: str
    port: int
    user: str
    password: str
    database: str
    table: str


@dataclass(frozen=True)
class ColumnSettings:
    id: str
    symbol: str
    timestamp: str
    price: str
    low_24: str
    high_24: str
    volume: str
    open: str = ""
    high: str = ""
    low: str = ""
    close: str = ""

    @property
    def has_ohlc(self) -> bool:
        return all([self.open, self.high, self.low, self.close])

    @property
    def selectable_columns(self) -> list[str]:
        cols = [
            self.id,
            self.symbol,
            self.timestamp,
            self.price,
            self.low_24,
            self.high_24,
            self.volume,
            self.open,
            self.high,
            self.low,
            self.close,
        ]
        seen: set[str] = set()
        output: list[str] = []
        for col in cols:
            if col and col not in seen:
                output.append(col)
                seen.add(col)
        return output


def load_settings() -> tuple[DBSettings, ColumnSettings]:
    table = _clean_identifier(_env_or_secret("MYSQL_TABLE", "mysql", "table", "ticker_bitcoin"))
    db = DBSettings(
        host=_env_or_secret("MYSQL_HOST", "mysql", "host", "localhost"),
        port=int(_env_or_secret("MYSQL_PORT", "mysql", "port", "3306")),
        user=_env_or_secret("MYSQL_USER", "mysql", "user", "root"),
        password=_env_or_secret("MYSQL_PASSWORD", "mysql", "password", ""),
        database=_clean_identifier(_env_or_secret("MYSQL_DATABASE", "mysql", "database", "crypto_db")),
        table=table,
    )

    col = ColumnSettings(
        id=_clean_column(_env_or_secret("COL_ID", "columns", "id", "id")),
        symbol=_clean_column(_env_or_secret("COL_SYMBOL", "columns", "symbol", "pair")),
        timestamp=_clean_column(_env_or_secret("COL_TIMESTAMP", "columns", "timestamp", "created_at")),
        price=_clean_column(_env_or_secret("COL_PRICE", "columns", "price", "last_price")),
        low_24=_clean_column(_env_or_secret("COL_LOW_24", "columns", "low_24", "low_24h"), ""),
        high_24=_clean_column(_env_or_secret("COL_HIGH_24", "columns", "high_24", "high_24h"), ""),
        volume=_clean_column(_env_or_secret("COL_VOLUME", "columns", "volume", ""), ""),
        open=_clean_column(_env_or_secret("COL_OPEN", "columns", "open", ""), ""),
        high=_clean_column(_env_or_secret("COL_HIGH", "columns", "high", ""), ""),
        low=_clean_column(_env_or_secret("COL_LOW", "columns", "low", ""), ""),
        close=_clean_column(_env_or_secret("COL_CLOSE", "columns", "close", ""), ""),
    )
    return db, col
