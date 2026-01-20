from app.db import SessionLocal, Base, engine
from app.models import Position, Watchlist

Base.metadata.create_all(bind=engine)
db = SessionLocal()

# Replace these with your real holdings (symbols should match EODHD format, e.g., BHP.AX)
db.add_all([
    Position(symbol="BHP.AX", qty=10, avg_cost=45.0, bucket="stable", target_weight=0.20),
    Position(symbol="CSL.AX", qty=2, avg_cost=280.0, bucket="stable", target_weight=0.20),
])

# Replace these with your watchlist (optional support/resistance)
db.add_all([
    Watchlist(symbol="NXT.AX", tags="infra,datacentres", thesis="AI infra tailwind", support_1=10.0, resistance_1=12.0),
])

db.commit()
db.close()
print("Seeded DB.")
