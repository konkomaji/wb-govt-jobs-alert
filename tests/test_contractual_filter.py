import pytest
import yaml

from filters.contractual import check_permanent, get_soft_flags


@pytest.fixture
def keywords():
    with open("config/keywords.yaml") as f:
        return yaml.safe_load(f)


HARD_EXCLUDE_SAMPLES = [
    "consolidated pay of rs 15000 per month",
    "engagement on purely contractual basis",
    "purely temporary appointment",
    "on contract basis for one year",
    "fixed term engagement",
    "project based recruitment",
    "on ad-hoc basis pending regular appointment",
    "daily wage basis",
    "work charge establishment",
    "muster roll appointment",
    "casual basis engagement",
    "honorarium of rs 5000 per month",
    "stipend of rs 8000 per month",
]


@pytest.mark.parametrize("text", HARD_EXCLUDE_SAMPLES)
def test_hard_exclude_returns_false(keywords, text):
    assert check_permanent(text, keywords) is False


def test_permanent_post_returns_true(keywords):
    text = "grade pay 4200 in pay band pb-2, regular establishment post, age limit 37 years"
    assert check_permanent(text, keywords) is True


def test_pay_level_post_returns_true(keywords):
    text = "pay level 6 as per 7th cpc, substantive post, apply online"
    assert check_permanent(text, keywords) is True


def test_bengali_text_with_contractual_keyword(keywords):
    text = "consolidated pay এ নিযুক্তি হবে"
    assert check_permanent(text, keywords) is False


def test_soft_flag_does_not_exclude(keywords):
    text = "post on deputation basis from state government"
    assert check_permanent(text, keywords) is True


def test_soft_flags_returned(keywords):
    text = "post on deputation from central government"
    flags = get_soft_flags(text, keywords)
    assert "deputation" in flags


def test_empty_text_is_permanent(keywords):
    assert check_permanent("", keywords) is True
