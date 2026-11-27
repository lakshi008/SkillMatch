from pipelines.salary import parse_salary_text, to_yearly


def test_parses_k_range_with_symbol() -> None:
    s = parse_salary_text(None, "Engineer | Remote | $140k - $180k")
    assert s and (s.min, s.max, s.currency, s.period) == (140000, 180000, "USD", "year")


def test_parses_hourly() -> None:
    s = parse_salary_text(None, "$50-70/hr contract")
    assert s and s.period == "hour" and to_yearly(s.max, s.period) == 70 * 2080


def test_parses_lpa() -> None:
    s = parse_salary_text("CTC 12-18 LPA")
    assert s and s.currency == "INR" and s.min == 1_200_000


def test_rejects_non_salary_numbers() -> None:
    assert parse_salary_text(None, "2-3 years experience") is None
    assert parse_salary_text(None, "We raised $5M - $10M") is None


def test_ignores_lines_without_pay_keywords() -> None:
    assert parse_salary_text("Our team grew from 10-40 people") is None
