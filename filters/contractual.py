def check_permanent(text: str, keywords: dict) -> bool:
    """Return False if any hard contractual keyword found in text."""
    normalised = text.lower()
    for kw in keywords.get("contractual_signals", {}).get("hard_exclude", []):
        if kw in normalised:
            return False
    return True


def get_soft_flags(text: str, keywords: dict) -> list[str]:
    """Return list of soft-flag keywords found — for manual review, not auto-exclusion."""
    normalised = text.lower()
    return [
        kw for kw in keywords.get("contractual_signals", {}).get("soft_flag", [])
        if kw in normalised
    ]
