import re
from typing import Optional

from dateutil import parser as dateutil_parser

BENGALI_NUMERAL_MAP = {
    '০': '0', '১': '1', '২': '2', '৩': '3', '৪': '4',
    '৫': '5', '৬': '6', '৭': '7', '৮': '8', '৯': '9',
}

SECTION_HEADERS = {
    "educational qualification", "essential qualification", "minimum qualification",
    "qualifications", "eligibility criteria", "age limit", "pay scale",
    "pay level", "number of vacancies", "how to apply", "important dates",
}


def normalise_text(text: str) -> str:
    """Lowercase, translate Bengali numerals to ASCII, collapse whitespace."""
    for bn, ascii_ch in BENGALI_NUMERAL_MAP.items():
        text = text.replace(bn, ascii_ch)
    text = text.lower()
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def extract_post_name(text: str) -> Optional[str]:
    """Extract the job post name from normalised PDF text."""
    patterns = [
        r'(?:name of (?:the )?post|post name|designation)\s*[:\-]\s*(.+?)(?:\n|$)',
        r'(?:advt(?:\.)?|advertisement)\s*no[:\.\s]+\S+\s+(.+?)(?:\n|$)',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            val = m.group(1).strip()
            if val and len(val) < 150:
                return val

    for line in text.splitlines():
        line = line.strip()
        if (line.isupper() and 3 < len(line) < 70
                and line.lower() not in SECTION_HEADERS
                and not re.match(r'^\d', line)):
            return line.title()

    return None


def _parse_date(raw: str) -> Optional[str]:
    """Try dateutil parse; return ISO YYYY-MM-DD or None."""
    raw = raw.strip().strip(".,;")
    try:
        dt = dateutil_parser.parse(raw, dayfirst=True, fuzzy=True)
        if 2000 <= dt.year <= 2100:
            return dt.strftime("%Y-%m-%d")
    except Exception:
        pass
    return None


def extract_apply_end(text: str) -> Optional[str]:
    """Find last application date from PDF text."""
    patterns = [
        r'(?:last date|closing date|last date of (?:application|receipt)|apply before|apply upto|apply on or before)\s*[:\-]?\s*([\d]{1,2}[\-/\.][\d]{1,2}[\-/\.][\d]{2,4})',
        r'(?:last date|closing date|apply before|apply upto)\s*[:\-]?\s*(\d{1,2}(?:st|nd|rd|th)?\s+\w+\s+\d{4})',
        r'(?:last date|closing date)\s*[:\-]?\s*(\w+\s+\d{1,2},?\s+\d{4})',
    ]
    dates = []
    for pat in patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            d = _parse_date(m.group(1))
            if d:
                dates.append(d)
    return max(dates) if dates else None


def extract_pay(text: str) -> str:
    """Extract pay level/scale string from PDF text."""
    if "consolidated pay" in text:
        return "Consolidated (likely contractual)"
    patterns = [
        r'(?:pay level|level[\-\s])(\d+)',
        r'pay band[\s\-:]+([^\n]{1,60})',
        r'grade pay[\s\-:]+rs\.?\s*(\d[\d,]+)',
        r'pay scale[\s\-:]+([^\n]{1,60})',
        r'pay matrix[\s\-:]+([^\n]{1,60})',
        r'(?:basic|monthly|fixed)\s+pay[\s\-:]+([^\n]{1,60})',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return "See notification"


def extract_min_education(text: str, edu_keywords: dict) -> str:
    """Find the lowest essential qualification level required."""
    essential_section = ""
    m = re.search(
        r'(?:essential qualification|educational qualification|minimum qualification|eligibility criteria)(.*?)(?:desirable|age limit|how to apply|pay scale|$)',
        text, re.IGNORECASE | re.DOTALL
    )
    if m:
        essential_section = m.group(1)
    else:
        essential_section = text

    found_levels = []
    for edu_key, keywords in edu_keywords.items():
        for kw in keywords:
            if kw in essential_section:
                found_levels.append(edu_key)
                break

    if not found_levels:
        return "See notification"

    hierarchy = {
        "class_viii": 1, "madhyamik": 2, "hs_class_xii": 3, "iti": 3,
        "diploma": 4, "graduation": 5, "b_sc_agri": 5, "b_tech": 6, "llb": 6,
        "masters": 7, "mba": 7, "mca": 7, "m_tech": 8, "phd": 9,
    }
    found_levels.sort(key=lambda k: hierarchy.get(k, 0))
    return found_levels[0]


def extract_age_limit(text: str) -> Optional[int]:
    """Extract upper age limit for general/UR category."""
    patterns = [
        r'(?:age limit|maximum age|upper age|not more than|below the age of)\s*[:\-]?\s*(\d{2})\s*years',
        r'(\d{2})\s*years\s*(?:as on|as of)',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            age = int(m.group(1))
            if 18 <= age <= 65:
                return age
    return None


def extract_notification_no(text: str) -> Optional[str]:
    """Extract advertisement/notification number."""
    patterns = [
        r'(?:advt\.?\s*no\.?|advertisement\s*no\.?|notification\s*no\.?|memo\s*no\.?|ref\.?\s*no\.?)\s*[:\-]?\s*([A-Z0-9\/\-\.]+)',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


def extract_vacancy_count(text: str) -> Optional[int]:
    """Extract total number of vacancies."""
    vague = ["as per requirement", "will be determined", "as required", "as per need"]
    for v in vague:
        if v in text:
            return None

    patterns = [
        r'(?:total posts|no\.?\s*of posts|number of vacancies|total vacancies|total no\.?\s*of)\s*[:\-]?\s*(\d+)',
        r'(\d+)\s*(?:posts?|vacancies)',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            count = int(m.group(1))
            if 0 < count < 10000:
                return count
    return None


def detect_apply_mode(text: str) -> str:
    """Detect application mode: online, offline, walk-in, or unknown."""
    if re.search(r'apply online|online application|online form', text, re.IGNORECASE):
        return "online"
    if re.search(r'walk[\-\s]?in|walk in interview', text, re.IGNORECASE):
        return "walk-in"
    if re.search(r'speed post|by post|postal|send by post|registered post', text, re.IGNORECASE):
        return "offline"
    return "unknown"


def extract_exam_date(text: str) -> Optional[str]:
    """Extract written exam date if mentioned in PDF."""
    patterns = [
        r'(?:date of examination|exam date|written test date|date of written)\s*[:\-]?\s*([\d]{1,2}[\-/\.][\d]{1,2}[\-/\.][\d]{2,4})',
        r'(?:date of examination|exam date)\s*[:\-]?\s*(\d{1,2}(?:st|nd|rd|th)?\s+\w+\s+\d{4})',
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            d = _parse_date(m.group(1))
            if d:
                return d
    return None
