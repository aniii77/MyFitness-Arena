from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

def plan_end(start: date) -> date:
    return start + relativedelta(months=1) - timedelta(days=1)

def next_membership(prev_end: date | None, renewed_on: date, grace_days: int = 0):
    """Returns (start, end, is_continuation, gap_days)."""
    if prev_end is None:
        return renewed_on, plan_end(renewed_on), False, 0

    expected_start = prev_end + timedelta(days=1)
    gap_days = max(0, (renewed_on - expected_start).days)

    if gap_days <= grace_days:
        return expected_start, plan_end(expected_start), True, 0
    return renewed_on, plan_end(renewed_on), False, gap_days