from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def chart_template() -> dict:
    return {
        "layout": {
            "paper_bgcolor": "rgba(0,0,0,0)",
            "plot_bgcolor": "rgba(15,23,42,0.18)",
            "font": {"color": "#e5e7eb"},
            "xaxis": {"gridcolor": "rgba(148,163,184,.16)", "zerolinecolor": "rgba(148,163,184,.22)"},
            "yaxis": {"gridcolor": "rgba(148,163,184,.16)", "zerolinecolor": "rgba(148,163,184,.22)"},
        }
    }


def candlestick_chart(df: pd.DataFrame, title: str = "Candlestick") -> go.Figure:
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06,
        row_heights=[0.72, 0.28],
        subplot_titles=(title, "Volume"),
    )
    fig.add_trace(
        go.Candlestick(
            x=df["time"],
            open=df["open"],
            high=df["high"],
            low=df["low"],
            close=df["close"],
            name="OHLC",
            increasing_line_color="#22c55e",
            decreasing_line_color="#ef4444",
            increasing_fillcolor="rgba(34,197,94,.75)",
            decreasing_fillcolor="rgba(239,68,68,.75)",
        ),
        row=1,
        col=1,
    )
    for ma_col in [c for c in df.columns if c.startswith("MA")]:
        fig.add_trace(go.Scatter(x=df["time"], y=df[ma_col], mode="lines", name=ma_col), row=1, col=1)
    if "volume" in df:
        fig.add_trace(go.Bar(x=df["time"], y=df["volume"], name="Volume", opacity=0.62), row=2, col=1)
    fig.update_layout(
        template=chart_template(),
        height=680,
        margin=dict(l=20, r=20, t=60, b=20),
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_yaxes(title_text="Harga", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    return fig


def line_chart(df: pd.DataFrame, y: str, title: str) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["time"], y=df[y], mode="lines", name=y))
    fig.update_layout(
        template=chart_template(),
        title=title,
        height=420,
        margin=dict(l=20, r=20, t=55, b=20),
        hovermode="x unified",
    )
    return fig


def high_low_area(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["time"], y=df["high"], mode="lines", name="High"))
    fig.add_trace(go.Scatter(x=df["time"], y=df["low"], mode="lines", name="Low", fill="tonexty"))
    if "price" in df:
        fig.add_trace(go.Scatter(x=df["time"], y=df["price"], mode="lines", name="Avg Price"))
    fig.update_layout(
        template=chart_template(),
        title="Range High-Low per Bucket",
        height=420,
        margin=dict(l=20, r=20, t=55, b=20),
        hovermode="x unified",
    )
    return fig


def histogram(df: pd.DataFrame, y: str, title: str) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Histogram(x=df[y].dropna(), nbinsx=60, name=y))
    fig.update_layout(
        template=chart_template(),
        title=title,
        height=380,
        margin=dict(l=20, r=20, t=55, b=20),
    )
    return fig


def rsi_chart(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["time"], y=df["RSI"], mode="lines", name="RSI"))
    fig.add_hline(y=70, line_dash="dash", annotation_text="Overbought 70")
    fig.add_hline(y=30, line_dash="dash", annotation_text="Oversold 30")
    fig.update_yaxes(range=[0, 100])
    fig.update_layout(
        template=chart_template(),
        title="RSI 14",
        height=360,
        margin=dict(l=20, r=20, t=55, b=20),
        hovermode="x unified",
    )
    return fig
