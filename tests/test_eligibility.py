import pytest

from filters.eligibility import get_edu_level, match_job

EDU_HIERARCHY = {
    "class_viii": 1, "madhyamik": 2, "hs_class_xii": 3, "iti": 3,
    "diploma": 4, "graduation": 5, "b_sc_agri": 5, "b_tech": 6, "llb": 6,
    "masters": 7, "mba": 7, "mca": 7, "m_tech": 8, "phd": 9,
}

BASE_PROFILE = {
    "age": 28,
    "category": "UR",
    "education": "graduation",
    "district": "Howrah",
    "sectors": ["board", "district", "psu", "department", "university", "panchayat"],
    "min_match_score": 60,
}

BASE_JOB = {
    "post_name": "Lower Division Clerk",
    "layer": "district",
    "district": "Howrah",
    "age_limit_general": 37,
    "min_education": "madhyamik",
    "apply_mode": "offline",
    "source_id": "dist_howrah",
}


def test_ur_within_age_limit():
    result = match_job(BASE_JOB, BASE_PROFILE, EDU_HIERARCHY)
    assert result is not None
    assert result["score"] >= 60


def test_ur_over_age_limit_excluded():
    job = {**BASE_JOB, "age_limit_general": 25}
    profile = {**BASE_PROFILE, "age": 30}
    result = match_job(job, profile, EDU_HIERARCHY)
    assert result is None


def test_sc_gets_age_relaxation():
    job = {**BASE_JOB, "age_limit_general": 28}
    profile = {**BASE_PROFILE, "age": 30, "category": "SC"}
    result = match_job(job, profile, EDU_HIERARCHY)
    assert result is not None


def test_st_gets_5_year_relaxation():
    job = {**BASE_JOB, "age_limit_general": 27}
    profile = {**BASE_PROFILE, "age": 30, "category": "ST"}
    result = match_job(job, profile, EDU_HIERARCHY)
    assert result is not None


def test_obc_gets_3_year_relaxation():
    job = {**BASE_JOB, "age_limit_general": 28}
    profile = {**BASE_PROFILE, "age": 30, "category": "OBC-A"}
    result = match_job(job, profile, EDU_HIERARCHY)
    assert result is not None


def test_underqualified_excluded():
    job = {**BASE_JOB, "min_education": "b_tech"}
    profile = {**BASE_PROFILE, "education": "madhyamik"}
    result = match_job(job, profile, EDU_HIERARCHY)
    assert result is None


def test_overqualified_not_excluded():
    job = {**BASE_JOB, "min_education": "madhyamik"}
    profile = {**BASE_PROFILE, "education": "phd"}
    result = match_job(job, profile, EDU_HIERARCHY)
    assert result is not None


def test_same_district_boost():
    result = match_job(BASE_JOB, BASE_PROFILE, EDU_HIERARCHY)
    assert result is not None
    assert "same district" in result["reasons"]


def test_state_level_post_gets_partial_boost():
    job = {**BASE_JOB, "district": None}
    result = match_job(job, BASE_PROFILE, EDU_HIERARCHY)
    assert result is not None
    assert "state-level post" in result["reasons"]


def test_edu_level_hierarchy():
    assert get_edu_level("class_viii", EDU_HIERARCHY) < get_edu_level("graduation", EDU_HIERARCHY)
    assert get_edu_level("graduation", EDU_HIERARCHY) < get_edu_level("phd", EDU_HIERARCHY)
