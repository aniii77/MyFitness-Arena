from datetime import date
from app.services.membership import plan_end, next_membership

def test_first_plan():
    assert next_membership(None, date(2026,12,9)) == (date(2026,12,9), date(2027,1,8), False, 0)

def test_dec_1_to_dec_31():
    assert plan_end(date(2026,12,1)) == date(2026,12,31)

def test_your_example_jan_1():
    assert plan_end(date(2026,1,1)) == date(2026,1,31)

def test_feb_non_leap_and_leap():
    assert plan_end(date(2026,2,1)) == date(2026,2,28)
    assert plan_end(date(2028,2,1)) == date(2028,2,29)

def test_30_day_month():
    assert plan_end(date(2026,4,1)) == date(2026,4,30)

def test_month_end_joins():
    assert plan_end(date(2027,1,29)) == date(2027,2,27)
    assert plan_end(date(2027,1,30)) == date(2027,2,27)
    assert plan_end(date(2027,1,31)) == date(2027,2,27)

def test_renew_next_day_is_continuous():
    s, e, cont, gap = next_membership(date(2026,1,31), date(2026,2,1))
    assert (s, e, cont, gap) == (date(2026,2,1), date(2026,2,28), True, 0)

def test_one_day_late_is_gap():
    s, e, cont, gap = next_membership(date(2026,1,31), date(2026,2,2))
    assert (s, cont, gap) == (date(2026,2,2), False, 1)

def test_early_renewal_loses_no_days():
    s, e, cont, gap = next_membership(date(2026,1,31), date(2026,1,25))
    assert s == date(2026,2,1) and cont and gap == 0

def test_your_rejoin_example_is_gap():
    s, e, cont, gap = next_membership(date(2027,1,8), date(2027,2,10))
    assert not cont and gap == 32

def test_grace_days_allows_slack():
    assert next_membership(date(2027,1,8), date(2027,1,12), grace_days=3)[2] is True