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
        }

    billing_start = started_at + timedelta(minutes=FREE_MINUTES)
    billable_minutes = total_minutes - FREE_MINUTES
    billable_hours = ceil(billable_minutes / 60)

    day_hours_count = 0
    night_hours_count = 0
    amount = 0.0
    day_amount = 0.0

    current = billing_start
    hours_remaining = billable_hours

    while hours_remaining > 0:
        hour_start = current
        next_hour = (current + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        next_day = (hour_start + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)

        rate = get_hourly_rate(hour_start)
        if rate == DAY_HOURLY_RATE:
            day_hours_count += 1
        else:
            night_hours_count += 1

        if next_hour >= next_day:
            day_amount += rate
            if day_amount > DAILY_CAP:
                day_amount = DAILY_CAP
            amount += day_amount
            day_amount = 0.0
        else:
            day_amount += rate
            if day_amount > DAILY_CAP:
                day_amount = DAILY_CAP

        current = next_hour
        hours_remaining -= 1

    amount += day_amount

    return {
        "duration_hours": round(total_minutes / 60, 2),
        "amount": round(amount, 2),
        "free_minutes": FREE_MINUTES,
        "day_rate": DAY_HOURLY_RATE,
        "night_rate": NIGHT_HOURLY_RATE,
        "night_start": f"{NIGHT_START_HOUR:02d}:00",
        "night_end": f"{NIGHT_END_HOUR:02d}:00",
        "day_hours": day_hours_count,
        "night_hours": night_hours_count,
    }
