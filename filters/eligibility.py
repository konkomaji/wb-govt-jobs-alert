from typing import Optional


def get_edu_level(education_key: str, hierarchy: dict) -> int:
    """Convert education key string to numeric level for comparison."""
    return hierarchy.get(education_key, 0)


def match_job(job: dict, profile: dict, edu_hierarchy: dict) -> Optional[dict]:
    """Score job against user profile. Returns None on hard exclusion, else {score, reasons}."""
    score = 0
    reasons = []

    age_limit = job.get("age_limit_general")
    if age_limit and profile.get("age", 0) > 0:
        limit = age_limit
        cat = profile.get("category", "UR")
        if cat in ("SC", "ST"):
            limit += 5
        elif cat.startswith("OBC"):
            limit += 3
        if profile["age"] > limit:
            return None
    score += 30
    reasons.append("age ok")

    min_edu = job.get("min_education")
    if min_edu and min_edu != "See notification":
        required = get_edu_level(min_edu, edu_hierarchy)
        candidate = get_edu_level(profile.get("education", "graduation"), edu_hierarchy)
        if candidate < required:
            return None
    score += 40
    reasons.append("education ok")

    job_district = job.get("district")
    profile_district = profile.get("district", "")
    if job_district and profile_district:
        if job_district.lower() == profile_district.lower():
            score += 20
            reasons.append("same district")
    elif job_district is None:
        score += 10
        reasons.append("state-level post")

    if job.get("layer") in profile.get("sectors", []):
        score += 5

    return {"score": score, "reasons": reasons}
