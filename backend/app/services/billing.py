from datetime import datetime, timedelta
from math import ceil

FREE_MINUTES = 15
DAY_HOURLY_RATE = 8
NIGHT_HOURLY_RATE = 4
DAILY_CAP = 80
NIGHT_START_HOUR = 22
NIGHT_END_HOUR = 8


def normalize_datetime(value):
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)


def format_datetime(dt):
    return dt.isoformat(timespec="minutes")


def is_night_hour(hour):
    return hour >= NIGHT_START_HOUR or hour < NIGHT_END_HOUR


def get_hourly_rate(dt):
    return NIGHT_HOURLY_RATE if is_night_hour(dt.hour) else DAY_HOURLY_RATE


def _day_end_of(dt):
    return (dt + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


def _flush_day(day_date, day_h, night_h, details, totals):
    if day_h == 0 and night_h == 0:
        return
    raw_fee = day_h * DAY_HOURLY_RATE + night_h * NIGHT_HOURLY_RATE
    capped_fee = min(raw_fee, DAILY_CAP)
    if raw_fee > DAILY_CAP:
        ratio = DAILY_CAP / raw_fee
        day_amt = round(day_h * DAY_HOURLY_RATE * ratio, 2)
        night_amt = round(night_h * NIGHT_HOURLY_RATE * ratio, 2)
    else:
        day_amt = round(day_h * DAY_HOURLY_RATE, 2)
        night_amt = round(night_h * NIGHT_HOURLY_RATE, 2)
    actual_day_total = round(day_amt + night_amt, 2)
    details.append({
        "date": day_date,
        "day_hours": day_h,
        "night_hours": night_h,
        "day_amount": day_amt,
        "night_amount": night_amt,
        "day_total": actual_day_total,
        "capped": raw_fee > DAILY_CAP,
        "raw_fee": round(raw_fee, 2),
    })
    totals["day_hours"] += day_h
    totals["night_hours"] += night_h
    totals["day_amount"] += day_amt
    totals["night_amount"] += night_amt
    totals["amount"] += actual_day_total


def calculate_fee(entry_time, exit_time):
    started_at = normalize_datetime(entry_time)
    ended_at = normalize_datetime(exit_time)
    total_minutes = max(0, (ended_at - started_at).total_seconds() / 60)

    if total_minutes <= FREE_MINUTES:
        return {
            "duration_hours": round(total_minutes / 60, 2),
            "amount": 0,
            "free_minutes": FREE_MINUTES,
            "day_rate": DAY_HOURLY_RATE,
            "night_rate": NIGHT_HOURLY_RATE,
            "night_start": f"{NIGHT_START_HOUR:02d}:00",
            "night_end": f"{NIGHT_END_HOUR:02d}:00",
            "day_hours": 0,
            "night_hours": 0,
            "day_amount": 0,
            "night_amount": 0,
            "daily_details": [],
        }

    billing_start = started_at + timedelta(minutes=FREE_MINUTES)
    billable_minutes = total_minutes - FREE_MINUTES
    billable_hours = ceil(billable_minutes / 60)

    daily_details = []
    totals = {"day_hours": 0, "night_hours": 0, "day_amount": 0.0, "night_amount": 0.0, "amount": 0.0}

    current_day_date = billing_start.strftime("%Y-%m-%d")
    day_hours = 0
    night_hours = 0

    current = billing_start
    hours_left = billable_hours

    while hours_left > 0:
        hour_start = current
        next_hour = (current + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        next_day = _day_end_of(hour_start)

        rate = get_hourly_rate(hour_start)
        if rate == DAY_HOURLY_RATE:
            day_hours += 1
        else:
            night_hours += 1

        if next_hour >= next_day:
            _flush_day(current_day_date, day_hours, night_hours, daily_details, totals)
            current_day_date = next_day.strftime("%Y-%m-%d")
            day_hours = 0
            night_hours = 0

        current = next_hour
        hours_left -= 1

    _flush_day(current_day_date, day_hours, night_hours, daily_details, totals)

    return {
        "duration_hours": round(total_minutes / 60, 2),
        "amount": round(totals["amount"], 2),
        "free_minutes": FREE_MINUTES,
        "day_rate": DAY_HOURLY_RATE,
        "night_rate": NIGHT_HOURLY_RATE,
        "night_start": f"{NIGHT_START_HOUR:02d}:00",
        "night_end": f"{NIGHT_END_HOUR:02d}:00",
        "day_hours": totals["day_hours"],
        "night_hours": totals["night_hours"],
        "day_amount": round(totals["day_amount"], 2),
        "night_amount": round(totals["night_amount"], 2),
        "daily_details": daily_details,
    }
