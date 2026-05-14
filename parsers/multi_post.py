import re


def detect_multi_post(text: str) -> bool:
    """Return True if this PDF notification contains multiple separate job posts."""
    name_count = len(re.findall(r'(?:name of (?:the )?post|post name)\s*[:\-]', text, re.IGNORECASE))
    if name_count > 2:
        return True

    if re.search(r'sl\.?\s*no\.?|serial\s*no\.?', text, re.IGNORECASE):
        if re.search(r'\b(?:name of post|post name)\b', text, re.IGNORECASE):
            return True

    numbered_posts = re.findall(r'^\s*\d+\.\s+[A-Z]', text, re.MULTILINE)
    if len(numbered_posts) >= 2:
        return True

    return False


def split_posts(text: str) -> list[str]:
    """Split multi-post notification into individual post text chunks."""
    if not detect_multi_post(text):
        return [text]

    chunks = _split_by_post_name(text)
    if not chunks or len(chunks) < 2:
        chunks = _split_by_numbered_list(text)
    if not chunks or len(chunks) < 2:
        chunks = _split_by_table_rows(text)

    valid = [c.strip() for c in chunks if len(c.strip()) > 200]
    return valid if len(valid) >= 2 else [text]


def _split_by_post_name(text: str) -> list[str]:
    """Split on repeated 'Name of Post:' occurrences."""
    parts = re.split(r'(?=(?:name of (?:the )?post|post name)\s*[:\-])', text, flags=re.IGNORECASE)
    return [p for p in parts if p.strip()]


def _split_by_numbered_list(text: str) -> list[str]:
    """Split on numbered list markers at line start."""
    parts = re.split(r'(?=^\s*\d+\.\s+[A-Z])', text, flags=re.MULTILINE)
    return [p for p in parts if p.strip()]


def _split_by_table_rows(text: str) -> list[str]:
    """Split on table row separators."""
    parts = re.split(r'(?=^\s*\|)', text, flags=re.MULTILINE)
    return [p for p in parts if p.strip()]
