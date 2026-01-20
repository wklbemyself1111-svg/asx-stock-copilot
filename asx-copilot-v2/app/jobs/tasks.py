import json
from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Position, Watchlist, QuoteCache, NewsItem, AlertLog, DailyBrief
from app.rules import THRESHOLDS, classify_news_severity
from app.services.eodhd import EODHDClient
from app.services.mailer import send_email
from app.services.brief import build_daily_brief, save_brief

def _now_sydney() -> datetime:
    return datetime.now(ZoneInfo(settings.APP_TZ))

def _symbols(db: Session) -> list[str]:
    syms = {p.symbol for p in db.query(Position).all()}
    syms |= {w.symbol for w in db.query(Watchlist).all()}
    return sorted(syms)

def _create_alert(db: Session, symbol: str, type_: str, severity: int, message: str, payload: dict) -> None:
    # Basic spam protection: skip exact duplicate last alert for same symbol/type
    recent = db.query(AlertLog).filter(AlertLog.symbol == symbol, AlertLog.type == type_).order_by(AlertLog.created_at.desc()).first()
    if recent and recent.message == message:
        return
    db.add(AlertLog(symbol=symbol, type=type_, severity=severity, message=message, payload_json=json.dumps(payload)))
    db.commit()

async def poll_quotes_and_alerts(db: Session) -> None:
    client = EODHDClient()
    now = _now_sydney().isoformat(timespec="seconds")

    positions = {p.symbol: p for p in db.query(Position).all()}
    watch = {w.symbol: w for w in db.query(Watchlist).all()}

    for sym in _symbols(db):
        q = await client.get_quote(sym)

        # Normalize (EODHD payload varies by plan)
        last = float(q.get("close") or q.get("price") or q.get("last") or 0.0)
        change_pct = float(q.get("change_p") or q.get("change_percent") or q.get("changePercent") or 0.0)
        volume = float(q.get("volume") or 0.0)
        ts = str(q.get("timestamp") or q.get("date") or now)

        if last <= 0:
            continue

        # Upsert QuoteCache
        existing = db.query(QuoteCache).filter(QuoteCache.symbol == sym).first()
        if existing:
            existing.last_price = last
            existing.change_pct = change_pct
            existing.volume = volume
            existing.timestamp = ts
            existing.updated_at = now
        else:
            db.add(QuoteCache(symbol=sym, last_price=last, change_pct=change_pct, volume=volume, timestamp=ts, updated_at=now))
        db.commit()

        bucket = positions.get(sym).bucket if sym in positions else "growth"
        thr = THRESHOLDS.get(bucket, THRESHOLDS["growth"])
        dollar_traded = last * volume

        if abs(change_pct) >= thr.move_pct:
            msg = f"{sym} moved {change_pct:.1f}% today (bucket={bucket})."
            _create_alert(db, sym, "ABNORMAL_MOVE", severity=2, message=msg,
                          payload={"change_pct": change_pct, "last": last, "volume": volume, "bucket": bucket})

        if dollar_traded > 0 and dollar_traded < thr.min_dollar_traded:
            msg = f"{sym} liquidity low today (~${dollar_traded:,.0f} traded). Risk of poor fills."
            _create_alert(db, sym, "LIQUIDITY_RISK", severity=2, message=msg,
                          payload={"dollar_traded": dollar_traded, "bucket": bucket})

        w = watch.get(sym)
        if w and w.support_1:
            if last < float(w.support_1) * (1 - thr.support_break_buffer):
                msg = f"{sym} broke support {float(w.support_1):.3f} (last={last:.3f})."
                _create_alert(db, sym, "SUPPORT_BREAK", severity=1, message=msg,
                              payload={"support_1": w.support_1, "last": last, "buffer": thr.support_break_buffer})

async def poll_news_and_alerts(db: Session) -> None:
    client = EODHDClient()
    syms = _symbols(db)
    if not syms:
        return

    symbols_csv = ",".join(syms)
    items = await client.get_news(symbols_csv=symbols_csv, limit=80)

    holdings = {p.symbol for p in db.query(Position).all()}
    watch = {w.symbol for w in db.query(Watchlist).all()}

    for it in items:
        sym = (it.get("symbol") or it.get("s") or "").strip()
        if not sym:
            continue

        title = (it.get("title") or "").strip()
        summary = (it.get("content") or it.get("summary") or "").strip()
        url = (it.get("link") or it.get("url") or "").strip()
        ts = str(it.get("date") or it.get("publishedAt") or it.get("datetime") or "")

        exists = db.query(NewsItem).filter(NewsItem.symbol == sym, NewsItem.title == title, NewsItem.ts == ts).first()
        if exists:
            continue

        sev = classify_news_severity(title, summary)
        db.add(NewsItem(symbol=sym, title=title[:512], summary=summary, source=str(it.get("source") or "EODHD"),
                        url=url[:1024], ts=ts[:64], importance=sev))
        db.commit()

        if sym in holdings and sev in (1, 2):
            msg = f"NEWS (SEV{sev}) {sym}: {title}"
            _create_alert(db, sym, "NEWS", severity=sev, message=msg, payload={"title": title, "url": url})
        elif sym in watch and sev == 1:
            msg = f"WATCHLIST NEWS (SEV1) {sym}: {title}"
            _create_alert(db, sym, "NEWS", severity=1, message=msg, payload={"title": title, "url": url})

def email_unsent_alerts(db: Session, max_batch: int = 12) -> None:
    unsent = db.query(AlertLog).filter(AlertLog.emailed == False).order_by(AlertLog.created_at.asc()).limit(max_batch).all()
    if not unsent:
        return

    items = []
    for a in unsent:
        items.append(f"<li><b>{a.symbol}</b> [{a.type}] (SEV{a.severity}) — {a.message}</li>")
        a.emailed = True
    db.commit()

    subject = f"ASX Copilot Alerts ({len(items)})"
    html = f"""
    <h3>New alerts</h3>
    <ul>{''.join(items)}</ul>
    <p>Timestamp: {_now_sydney().isoformat(timespec='seconds')}</p>
    """
    send_email(subject, html)

def email_daily_brief(db: Session) -> None:
    brief = build_daily_brief(db)
    save_brief(db, brief)

    row = db.query(DailyBrief).filter(DailyBrief.date == brief["date"]).first()
    if row and row.emailed:
        return

    movers_html = "".join([
        f"<li><b>{m['symbol']}</b> {float(m['change_pct']):.1f}% (bucket={m['bucket']})</li>"
        for m in brief["top_movers"]
    ])
    alerts_html = "".join([
        f"<li><b>{a['symbol']}</b> [{a['type']}] SEV{a['severity']} — {a['message']}</li>"
        for a in brief["recent_alerts"]
    ])

    subject = f"ASX Daily Brief — {brief['date']}"
    html = f"""
    <h2>Daily Brief — {brief['date']}</h2>
    <p><b>Portfolio est. value:</b> ${brief['portfolio_value_est']:,.2f}</p>
    <p><b>Bucket weights:</b> {brief['bucket_weights_pct']}</p>

    <h3>Top movers</h3>
    <ul>{movers_html or '<li>No quote data yet.</li>'}</ul>

    <h3>Recent alerts</h3>
    <ul>{alerts_html or '<li>No alerts.</li>'}</ul>

    <p style="color:#666">{brief['notes']}</p>
    """
    send_email(subject, html)

    if row:
        row.emailed = True
        db.commit()
