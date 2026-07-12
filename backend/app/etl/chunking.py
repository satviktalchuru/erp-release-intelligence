"""Semantic chunking: split cleaned pages by document headings, not tokens."""
import hashlib
import re

NUMBERED_HEADING = re.compile(r"^(\d+(\.\d+)*)[.)]?\s+\S")
LABELED_HEADING = re.compile(
    r"^(feature|module|section|chapter|enhancement|update|change)\s*[:\-]", re.IGNORECASE
)
MIN_CHUNK_CHARS = 80


def is_heading(line: str) -> bool:
    line = line.strip()
    if not line or len(line) > 120:
        return False
    if NUMBERED_HEADING.match(line):
        return True
    if LABELED_HEADING.match(line):
        return True
    if line.isupper() and len(line.split()) <= 10 and len(line) > 3:
        return True
    # Title Case line without terminal punctuation, short enough to be a heading
    words = line.split()
    if (
        2 <= len(words) <= 12
        and not line[-1] in ".:;,"
        and sum(1 for w in words if w[:1].isupper()) >= max(2, int(len(words) * 0.6))
        and not line.lower().startswith(("the ", "this ", "these ", "for ", "you ", "note "))
    ):
        return True
    return False


def heading_level(line: str) -> int:
    match = NUMBERED_HEADING.match(line.strip())
    if match:
        return min(match.group(1).count(".") + 1, 4)
    if line.strip().isupper():
        return 1
    return 2


def build_chunks(cleaned_pages: list[dict]) -> list[dict]:
    """Group cleaned lines under their nearest heading.

    Each chunk records its heading path, first page number, raw and
    cleaned text, and a stable chunk_key hash for idempotent reloads.
    """
    chunks: list[dict] = []
    path: list[str] = []
    current: dict | None = None

    def flush() -> None:
        nonlocal current
        if current and len(current["cleaned_text"].strip()) >= MIN_CHUNK_CHARS:
            current["cleaned_text"] = current["cleaned_text"].strip()
            current["raw_text"] = current["raw_text"].strip()
            chunks.append(current)
        current = None

    for page in cleaned_pages:
        page_no = page["page_number"]
        for line in page["cleaned_text"].splitlines():
            if is_heading(line):
                flush()
                level = heading_level(line)
                del path[level - 1 :]
                path.append(line.strip())
                current = {
                    "heading": line.strip()[:300],
                    "section_path": " > ".join(path)[:500],
                    "page_number": page_no,
                    "raw_text": "",
                    "cleaned_text": "",
                }
                continue
            if current is None:
                current = {
                    "heading": None,
                    "section_path": " > ".join(path)[:500] or "Document",
                    "page_number": page_no,
                    "raw_text": "",
                    "cleaned_text": "",
                }
            current["cleaned_text"] += line + "\n"
            current["raw_text"] += line + "\n"
    flush()

    for index, chunk in enumerate(chunks):
        chunk["chunk_index"] = index
        identity = f"{chunk['section_path']}|{index}|{chunk['page_number']}"
        chunk["chunk_key"] = hashlib.sha1(identity.encode()).hexdigest()
    return chunks
