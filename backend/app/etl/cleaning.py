"""Silver transformation: text normalization with page lineage preserved."""
import re
from collections import Counter

ENCODING_FIXES = {
    "ﬁ": "fi",
    "ﬂ": "fl",
    "‘": "'",
    "’": "'",
    "“": '"',
    "”": '"',
    "–": "-",
    "—": "-",
    " ": " ",  # non-breaking space
    "•": "-",  # bullet
    "­": "",   # soft hyphen
    "​": "",   # zero-width space
}
# guard: an empty key would interleave the replacement between every character
ENCODING_FIXES = {k: v for k, v in ENCODING_FIXES.items() if k}

PAGE_NUMBER_LINE = re.compile(r"^\s*(page\s+)?\d{1,4}(\s+of\s+\d{1,4})?\s*$", re.IGNORECASE)


def _normalize_line(line: str) -> str:
    for bad, good in ENCODING_FIXES.items():
        line = line.replace(bad, good)
    return re.sub(r"[ \t]+", " ", line).strip()


def find_repeated_lines(pages: list[str], threshold: float = 0.5) -> set[str]:
    """Lines appearing near the top or bottom of most pages are headers/footers."""
    if len(pages) < 3:
        return set()
    counter: Counter[str] = Counter()
    for text in pages:
        lines = [_normalize_line(l) for l in text.splitlines() if l.strip()]
        for candidate in set(lines[:3] + lines[-3:]):
            if candidate and not PAGE_NUMBER_LINE.match(candidate):
                counter[candidate] += 1
    cutoff = max(3, int(len(pages) * threshold))
    return {line for line, count in counter.items() if count >= cutoff}


def clean_pages(pages: list[dict]) -> list[dict]:
    """Return pages with a 'cleaned_text' key added; raw text is untouched."""
    raw_texts = [p["raw_text"] for p in pages]
    repeated = find_repeated_lines(raw_texts)

    cleaned_pages = []
    for page in pages:
        seen: set[str] = set()
        out_lines: list[str] = []
        for raw_line in page["raw_text"].splitlines():
            line = _normalize_line(raw_line)
            if not line:
                if out_lines and out_lines[-1] != "":
                    out_lines.append("")
                continue
            if line in repeated or PAGE_NUMBER_LINE.match(line):
                continue
            # drop exact duplicate lines within a page (artifact of PDF layers)
            key = line.lower()
            if len(line) > 40 and key in seen:
                continue
            seen.add(key)
            out_lines.append(line)
        cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(out_lines)).strip()
        cleaned_pages.append({**page, "cleaned_text": cleaned})
    return cleaned_pages
