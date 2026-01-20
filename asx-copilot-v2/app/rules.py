from dataclasses import dataclass

@dataclass(frozen=True)
class BucketThresholds:
    move_pct: float
    vol_mult: float
    support_break_buffer: float
    min_dollar_traded: float

# Tune these later; MVP defaults
THRESHOLDS = {
    "stable": BucketThresholds(move_pct=3.0, vol_mult=2.0, support_break_buffer=0.01,  min_dollar_traded=2_000_000),
    "growth": BucketThresholds(move_pct=5.0, vol_mult=2.5, support_break_buffer=0.015, min_dollar_traded=1_000_000),
    "spec":   BucketThresholds(move_pct=8.0, vol_mult=3.0, support_break_buffer=0.025, min_dollar_traded=300_000),
}

def classify_news_severity(title: str, summary: str) -> int:
    t = (title + " " + summary).lower()
    sev1_keywords = [
        "trading halt", "halt", "capital raising", "placement", "entitlement offer",
        "guidance", "profit warning", "downgrade", "upgrade",
        "takeover", "scheme", "regulatory", "litigation",
        "material contract", "termination", "suspension"
    ]
    sev2_keywords = ["quarterly", "appendix 4c", "drill", "results", "production", "earnings", "ceo", "cfo", "director"]

    if any(k in t for k in sev1_keywords):
        return 1
    if any(k in t for k in sev2_keywords):
        return 2
    return 3
