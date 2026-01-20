from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from zoneinfo import ZoneInfo

from app.config import settings
from app.db import SessionLocal
from app.jobs.tasks import poll_quotes_and_alerts, poll_news_and_alerts, email_unsent_alerts, email_daily_brief

def start_scheduler() -> AsyncIOScheduler:
    tz = ZoneInfo(settings.APP_TZ)
    sched = AsyncIOScheduler(timezone=tz)

    async def _poll():
        db = SessionLocal()
        try:
            await poll_quotes_and_alerts(db)
            await poll_news_and_alerts(db)
        finally:
            db.close()

    def _email_alerts():
        db = SessionLocal()
        try:
            email_unsent_alerts(db)
        finally:
            db.close()

    def _daily_brief():
        db = SessionLocal()
        try:
            email_daily_brief(db)
        finally:
            db.close()

    # Poll quotes/news every N minutes (MVP: always; add market-hours gate later)
    sched.add_job(_poll, IntervalTrigger(minutes=settings.POLL_MINUTES), id="poll")

    # Send any queued alerts every 2 minutes
    sched.add_job(_email_alerts, IntervalTrigger(minutes=2), id="email_alerts")

    # Daily brief after close (Sydney time)
    sched.add_job(
        _daily_brief,
        CronTrigger(hour=settings.DAILY_BRIEF_HOUR, minute=settings.DAILY_BRIEF_MINUTE),
        id="daily_brief"
    )

    sched.start()
    return sched
