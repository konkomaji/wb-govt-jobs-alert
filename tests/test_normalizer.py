import pytest

from parsers.pdf_text import (
    extract_apply_end,
    extract_pay,
    normalise_text,
    extract_vacancy_count,
)
from parsers.multi_post import detect_multi_post, split_posts


def test_bengali_numeral_translation():
    text = "আবেদনের শেষ তারিখ ০৫/০৬/২০২৫"
    norm = normalise_text(text)
    assert "05/06/2025" in norm


def test_date_format_ddmmyyyy():
    text = "last date: 15/06/2025"
    result = extract_apply_end(text)
    assert result == "2025-06-15"


def test_date_format_dd_mm_yyyy_dash():
    text = "closing date: 20-07-2025"
    result = extract_apply_end(text)
    assert result == "2025-07-20"


def test_date_format_dd_dot_mm_dot_yyyy():
    text = "apply before 30.08.2025"
    result = extract_apply_end(text)
    assert result == "2025-08-30"


def test_date_format_ordinal_month():
    text = "last date of application: 5th June 2025"
    result = extract_apply_end(text)
    assert result == "2025-06-05"


def test_date_format_month_name():
    text = "apply upto June 15 2025"
    result = extract_apply_end(text)
    assert result == "2025-06-15"


def test_returns_latest_date_when_multiple():
    text = "published on 01/01/2025. last date: 30/06/2025. exam date 15/07/2025"
    result = extract_apply_end(text)
    assert result == "2025-06-30"


def test_pay_level_extraction():
    text = "pay level 6 in the pay matrix"
    result = extract_pay(text)
    assert "6" in result


def test_pay_band_extraction():
    text = "pay band pb-2 with grade pay 4200"
    result = extract_pay(text)
    assert "pb-2" in result.lower() or "4200" in result


def test_consolidated_pay_flagged():
    text = "consolidated pay of rs 15000 per month"
    result = extract_pay(text)
    assert "contractual" in result.lower()


def test_multi_post_detected():
    text = """
    Name of Post: Lower Division Clerk
    vacancies: 10
    Name of Post: Upper Division Clerk
    vacancies: 5
    Name of Post: Data Entry Operator
    vacancies: 3
    """
    assert detect_multi_post(text) is True


def test_single_post_not_detected():
    text = "Name of Post: Pharmacist. Age limit: 40 years. Pay Level 5."
    assert detect_multi_post(text) is False


def test_split_posts_returns_chunks():
    text = (
        "Name of Post: Clerk\n" + "a" * 250 + "\n"
        "Name of Post: Typist\n" + "b" * 250 + "\n"
        "Name of Post: Peon\n" + "c" * 250
    )
    chunks = split_posts(text)
    assert len(chunks) >= 2
