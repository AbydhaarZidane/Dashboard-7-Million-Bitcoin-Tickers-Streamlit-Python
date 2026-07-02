from __future__ import annotations

import streamlit as st


CSS = """
<style>
:root {
    --btc: #f7931a;
    --btc-soft: rgba(247, 147, 26, .16);
    --bg-card: rgba(15, 23, 42, .72);
    --border: rgba(148, 163, 184, .18);
    --text-soft: #cbd5e1;
}

.stApp {
    background:
        radial-gradient(circle at 12% 15%, rgba(247,147,26,.16), transparent 30%),
        radial-gradient(circle at 88% 10%, rgba(34,211,238,.10), transparent 25%),
        linear-gradient(135deg, #020617 0%, #0f172a 48%, #111827 100%);
    color: #e5e7eb;
}

.block-container {
    padding-top: 1.3rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(15,23,42,.96), rgba(2,6,23,.98));
    border-right: 1px solid var(--border);
}

h1, h2, h3 {
    letter-spacing: -.03em;
}

.card {
    padding: 1rem 1.1rem;
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 18px;
    box-shadow: 0 18px 40px rgba(0,0,0,.22);
}

.kpi-card {
    padding: .95rem 1rem;
    background: linear-gradient(145deg, rgba(15,23,42,.88), rgba(30,41,59,.62));
    border: 1px solid var(--border);
    border-radius: 18px;
    min-height: 112px;
}
.kpi-label {
    color: var(--text-soft);
    font-size: .84rem;
    margin-bottom: .2rem;
}
.kpi-value {
    color: #ffffff;
    font-size: 1.55rem;
    font-weight: 750;
    line-height: 1.15;
}
.kpi-help {
    margin-top: .25rem;
    color: #94a3b8;
    font-size: .78rem;
}

.status-ok {
    color: #86efac;
    font-weight: 650;
}
.status-warn {
    color: #fbbf24;
    font-weight: 650;
}
.status-bad {
    color: #fca5a5;
    font-weight: 650;
}

.stButton > button {
    border-radius: 12px;
    border: 1px solid rgba(247,147,26,.45);
}

div[data-testid="stMetricValue"] {
    color: #f8fafc;
}

.small-note {
    color: #94a3b8;
    font-size: .86rem;
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
