from sqlalchemy import String, Integer, Float, DateTime, Boolean, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base

class Position(Base):
    __tablename__ = "positions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(16), index=True)
    qty: Mapped[float] = mapped_column(Float, default=0)
    avg_cost: Mapped[float] = mapped_column(Float, default=0)
    bucket: Mapped[str] = mapped_column(String(16), default="stable")  # stable/growth/spec
    target_weight: Mapped[float] = mapped_column(Float, default=0.0)   # 0..1

class Watchlist(Base):
    __tablename__ = "watchlist"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(16), index=True, unique=True)
    tags: Mapped[str] = mapped_column(String(256), default="")  # comma separated
    thesis: Mapped[str] = mapped_column(Text, default="")
    support_1: Mapped[float | None] = mapped_column(Float, nullable=True)
    resistance_1: Mapped[float | None] = mapped_column(Float, nullable=True)

class QuoteCache(Base):
    __tablename__ = "quotes_cache"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(16), index=True, unique=True)
    last_price: Mapped[float] = mapped_column(Float)
    change_pct: Mapped[float] = mapped_column(Float)
    volume: Mapped[float] = mapped_column(Float)
    timestamp: Mapped[str] = mapped_column(String(64))
    updated_at: Mapped[str] = mapped_column(String(64))

class NewsItem(Base):
    __tablename__ = "news_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(16), index=True)
    title: Mapped[str] = mapped_column(String(512))
    summary: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(128))
    url: Mapped[str] = mapped_column(String(1024))
    ts: Mapped[str] = mapped_column(String(64), index=True)
    importance: Mapped[int] = mapped_column(Integer, default=3)  # 1=high,2=med,3=low

class AlertLog(Base):
    __tablename__ = "alerts_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(16), index=True)
    type: Mapped[str] = mapped_column(String(64))
    severity: Mapped[int] = mapped_column(Integer, default=2)  # 1 highest
    message: Mapped[str] = mapped_column(Text)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    emailed: Mapped[bool] = mapped_column(Boolean, default=False)

class DailyBrief(Base):
    __tablename__ = "daily_briefs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[str] = mapped_column(String(32), index=True, unique=True)  # YYYY-MM-DD
    content_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    emailed: Mapped[bool] = mapped_column(Boolean, default=False)
