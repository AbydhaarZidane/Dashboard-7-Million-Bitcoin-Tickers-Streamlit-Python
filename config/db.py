from __future__ import annotations

from urllib.parse import quote_plus

import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from config.settings import DBSettings


@st.cache_resource(show_spinner=False)
def get_engine(settings: DBSettings) -> Engine:
    password = quote_plus(settings.password)
    url = (
        f"mysql+mysqlconnector://{settings.user}:{password}"
        f"@{settings.host}:{settings.port}/{settings.database}?charset=utf8mb4"
    )
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=1800,
        pool_size=5,
        max_overflow=10,
        future=True,
    )


def test_connection(engine: Engine) -> bool:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return True
