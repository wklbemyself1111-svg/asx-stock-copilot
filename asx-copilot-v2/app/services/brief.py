import json
from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Position, QuoteCache, AlertLog, DailyBrief

def build_daily_brief(db: Session) -> dict:
    tz = ZoneInfo(settings.APP_TZ)
    today = datetime.now(tz).date().isoformat()

    positions = db.query(Position).all()
    quotes = {q.symbol: q for q in db.query(QuoteCache).all()}

    movers = []
    total_value = 0.0
    bucket_value = {"stable": 0.0, "growth": 0.0, "spec": 0.0}

    for p in positions:
        q = quotes.get(p.symbol)
        if not q:
            continue
        val = float(p.qty) * float(q.last_price)
        total_value += val
        bucket_value[p.bucket] = bucket_value.get(p.bucket, 0.0) + val
        movers.append({
            "symbol": p.symbol,
            "bucket": p.bucket,
            "last": q.last_price,
            "change_pct": q.change_pct,
            "volume": q.volume
        })

    movers.sort(key=lambda x: abs(float(x["change_pct"])), reverse=True)

    bucket_weights = {}
    if total_value > 0:
        for k, v in bucket_value.items():
            bucket_weights[k] = round(100.0 * v / total_value, 1)
    else:
        bucket_weights = {"stable": 0, "growth": 0, "spec": 0}

    alerts_recent = db.query(AlertLog).order_by(AlertLog.created_at.desc()).limit(25).all()
    alerts_list = [{
        "symbol": a.symbol,
        "type": a.type,
        "severity": a.severity,
        "message": a.message,
        "created_at": str(a.created_at)
    } for a in alerts_recent]

    brief = {
        "date": today,
        "portfolio_value_est": round(total_value, 2),
        "bucket_weights_pct": bucket_weights,
        "top_movers": movers[:7],
        "recent_alerts": alerts_list[:10],
        "actions": [],
        "notes": "MVP: Add P&L vs avg_cost, allocation drift, and catalysts calendar in next iteration."
    }
    return brief

def save_brief(db: Session, brief: dict) -> None:
    today = brief["date"]
    existing = db.query(DailyBrief).filter(DailyBrief.date == today).first()
    payload = json.dumps(brief, ensure_ascii=False)
    if existing:
        existing.content_json = payload
    else:
        db.add(DailyBrief(date=today, content_json=payload))
    db.commit()
