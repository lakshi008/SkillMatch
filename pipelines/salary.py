"""Salary text parsing.

Only used when the source did not provide structured salary fields (mainly HN posts).
To avoid false positives such as "$5M seed round", a line is only parsed when it is the
post's header line or contains a pay keyword. Implausible values are dropped, not guessed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

PAY_KEYWORDS = re.compile(
    r"salary|compensation|\bpay\b|base|range|\bote\b|\bctc\b|lpa|per annum|"
    r"/yr|/year|a year|per year|/hr|per hour|k\b",
    re.I,
)
CURRENCY_SYMBOLS = {"$": "USD", "£": "GBP", "€": "EUR", "₹": "INR"}
CURRENCY_CODES = {"usd", "gbp", "eur", "inr", "cad", "aud", "chf", "sgd"}

_SUFFIX = r"(?:[kKmM]|lpa|LPA|lakhs?)"
RANGE_RX = re.compile(
    r"(?P<cur>[$£€₹]|\b(?:usd|gbp|eur|inr|cad|aud|chf|sgd)\b)?\s*"
    r"(?P<a>\d{1,3}(?:[,.]\d{3})+|\d+(?:\.\d+)?)\s*(?P<as>" + _SUFFIX + r")?"
    r"\s*(?:-|–|—|to)\s*(?P<cur2>[$£€₹])?\s*"
    r"(?P<b>\d{1,3}(?:[,.]\d{3})+|\d+(?:\.\d+)?)\s*(?P<bs>" + _SUFFIX + r")?"
    r"(?P<tail>[^\n]{0,25})",
    re.IGNORECASE,
)

YEARLY_FACTOR = {"year": 1, "month": 12, "week": 52, "day": 260, "hour": 2080}
# Plausible yearly bounds per currency; outside them the parse is discarded.
BOUNDS = {"INR": (100_000, 100_000_000), "default": (8_000, 1_500_000)}


@dataclass
class Salary:
    min: float
    max: float
    currency: str | None
    period: str


def _to_number(num: str, suffix: str | None) -> float:
    n = num.replace(",", "")
    if n.count(".") > 1 or (n.count(".") == 1 and len(n.split(".")[1]) == 3):
        n = n.replace(".", "")  # European thousands separator
    value = float(n)
    s = (suffix or "").lower()
    if s == "k":
        value *= 1_000
    elif s == "m":
        value *= 1_000_000
    elif s.startswith("lakh") or s == "lpa":
        value *= 100_000
    return value


def _period(tail: str, value: float, suffix: str | None) -> str:
    t = tail.lower()
    if re.search(r"/\s*h(ou)?r|per hour|hourly|an hour", t):
        return "hour"
    if re.search(r"/\s*mo|per month|monthly|a month", t):
        return "month"
    if re.search(r"/\s*day|per day|daily", t):
        return "day"
    return "year"


def parse_salary_text(text: str | None, header_line: str | None = None) -> Salary | None:
    if not text and not header_line:
        return None
    candidates = []
    if header_line:
        candidates.append(header_line)
    for line in (text or "").splitlines():
        if PAY_KEYWORDS.search(line):
            candidates.append(line)
    for line in candidates:
        m = RANGE_RX.search(line)
        if not m:
            continue
        cur_tok = (m.group("cur") or m.group("cur2") or "").strip()
        currency = CURRENCY_SYMBOLS.get(cur_tok) or (
            cur_tok.upper() if cur_tok.lower() in CURRENCY_CODES else None
        )
        a_suffix = m.group("as") or m.group("bs")
        if not currency and not a_suffix:
            continue  # bare number ranges like "2-3 years" are not salaries
        lo = _to_number(m.group("a"), a_suffix)
        hi = _to_number(m.group("b"), m.group("bs") or a_suffix)
        if lo > hi:
            lo, hi = hi, lo
        if (a_suffix or "").lower() == "lpa" or "lakh" in (a_suffix or "").lower():
            currency = currency or "INR"
        period = _period(m.group("tail") or "", hi, a_suffix)
        yearly_hi = hi * YEARLY_FACTOR[period]
        lo_b, hi_b = BOUNDS.get(currency or "", BOUNDS["default"])
        if not (lo_b <= yearly_hi <= hi_b) or hi > lo * 4:
            continue
        return Salary(lo, hi, currency, period)
    return None


def to_yearly(value: float | None, period: str | None) -> float | None:
    if value is None or not period:
        return None
    return value * YEARLY_FACTOR.get(period, 1)
