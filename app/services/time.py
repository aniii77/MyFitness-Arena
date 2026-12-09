from datetime import datetime, date
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

def today_ist() -> date:
    return datetime.now(IST).date()