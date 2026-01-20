import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Position, Watchlist, QuoteCache, AlertLog, DailyBrief

router = APIRouter()

@router.get("/portfolio")
def get_portfolio(db: Session = Depends(get_db)):
    positions = db.query(Position).all()
    return {
        "positions": [
            {
                "symbol": p.symbol,
                "qty": p.qty,
                "avg_cost": p.avg_cost,
                "bucket": p.bucket,
                "target_weight": p.target_weight,
            } for p in positions
        ],
    }

@router.get("/watchlist")
def get_watchlist(db: Session = Depends(get_db)):
    items = db.query(Watchlist).all()
    return [
        {
            "symbol": w.symbol,
            "tags": w.tags,
            "thesis": w.thesis,
            "support_1": w.support_1,
            "resistance_1": w.resistance_1,
        } for w in items
    ]

@router.get("/quotes")
def get_quotes(db: Session = Depends(get_db)):
    quotes = db.query(QuoteCache).all()
    return [
        {
            "symbol": q.symbol,
            "last_price": q.last_price,
            "change_pct": q.change_pct,
            "volume": q.volume,
            "timestamp": q.timestamp,
            "updated_at": q.updated_at,
        } for q in quotes
    ]

@router.get("/alerts")
def get_alerts(limit: int = 50, db: Session = Depends(get_db)):
    alerts = db.query(AlertLog).order_by(AlertLog.created_at.desc()).limit(limit).all()
    return [
        {
            "symbol": a.symbol,
            "type": a.type,
            "severity": a.severity,
            "message": a.message,
            "created_at": str(a.created_at),
            "emailed": a.emailed
        } for a in alerts
    ]

@router.get("/brief/latest")
def latest_brief(db: Session = Depends(get_db)):
    row = db.query(DailyBrief).order_by(DailyBrief.created_at.desc()).first()
    if not row:
        return {"date": None, "content": None}
    return {"date": row.date, "content": json.loads(row.content_json)}
