from __future__ import annotations

import numpy as np
import pandas as pd


def add_moving_averages(df: pd.DataFrame, windows: tuple[int, ...] = (7, 25)) -> pd.DataFrame:
    out = df.copy()
    if "close" in out:
        source = out["close"]
    elif "price" in out:
        source = out["price"]
    else:
        return out
    for window in windows:
        out[f"MA{window}"] = source.rolling(window=window, min_periods=1).mean()
    return out


def add_returns(df: pd.DataFrame, price_col: str = "price") -> pd.DataFrame:
    out = df.copy()
    if price_col not in out:
        price_col = "close" if "close" in out else price_col
    out["return_pct"] = out[price_col].pct_change() * 100
    out["log_return"] = np.log(out[price_col] / out[price_col].shift(1))
    out["volatility_24"] = out["log_return"].rolling(24, min_periods=3).std() * np.sqrt(24) * 100
    out["drawdown_pct"] = (out[price_col] / out[price_col].cummax() - 1) * 100
    return out


def add_rsi(df: pd.DataFrame, price_col: str = "price", period: int = 14) -> pd.DataFrame:
    out = df.copy()
    if price_col not in out:
        price_col = "close" if "close" in out else price_col
    delta = out[price_col].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    out["RSI"] = 100 - (100 / (1 + rs))
    return out
