from __future__ import annotations

from dataclasses import dataclass
from datetime import date as pydate
from datetime import timedelta


@dataclass
class VoteDate:
    month: int = 0
    day: int = 0
    year: int = 0


def list_to_date(parts: list[int] | tuple[int, int, int]) -> VoteDate:
    month, day, year = parts
    return VoteDate(month=month, day=day, year=year)


def current_date() -> VoteDate:
    today = pydate.today()
    return VoteDate(month=today.month, day=today.day, year=today.year)


def leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _days_in_month(month: int, year: int) -> int:
    if month in (1, 3, 5, 7, 8, 10, 12):
        return 31
    if month in (4, 6, 9, 11):
        return 30
    return 29 if leap_year(year) else 28


def normalize_date(value: VoteDate) -> VoteDate:
    month = value.month
    day = value.day
    year = value.year

    while month > 12:
        month -= 12
        year += 1
    while month < 1:
        month += 12
        year -= 1

    while True:
        dim = _days_in_month(month, year)
        if day > dim:
            day -= dim
            month += 1
            if month > 12:
                month = 1
                year += 1
            continue
        if day < 1:
            month -= 1
            if month < 1:
                month = 12
                year -= 1
            day += _days_in_month(month, year)
            continue
        break

    return VoteDate(month=month, day=day, year=year)


def add_days(value: VoteDate, days: int) -> VoteDate:
    dt = pydate(value.year, value.month, value.day) + timedelta(days=days)
    return VoteDate(month=dt.month, day=dt.day, year=dt.year)


def add_months(value: VoteDate, months: int) -> VoteDate:
    month_index = (value.month - 1) + months
    year = value.year + month_index // 12
    month = (month_index % 12) + 1
    day = min(value.day, _days_in_month(month, year))
    return VoteDate(month=month, day=day, year=year)


def add_years(value: VoteDate, years: int) -> VoteDate:
    year = value.year + years
    day = min(value.day, _days_in_month(value.month, year))
    return VoteDate(month=value.month, day=day, year=year)


def date_add(date1: VoteDate, date2: VoteDate) -> VoteDate:
    result = add_days(date1, date2.day)
    result = add_months(result, date2.month)
    result = add_years(result, date2.year)
    return result


def weekday_to_weekday_name(index: int) -> str:
    names = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    return names[index]


def date_weekday_name(value: VoteDate) -> str:
    idx = pydate(value.year, value.month, value.day).weekday()
    return weekday_to_weekday_name(idx)


def date_short_weekday_name(value: VoteDate) -> str:
    return date_weekday_name(value)[:3]


def month_to_month_name(month: int) -> str:
    names = [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ]
    return names[month - 1]


def date_month_name(value: VoteDate) -> str:
    return month_to_month_name(value.month)


def date_short_month_name(value: VoteDate) -> str:
    return date_month_name(value)[:3]
