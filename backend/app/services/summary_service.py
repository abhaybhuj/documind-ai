import re
from typing import List, Tuple


def generate_document_summary(filename: str, pages: List[Tuple[int, str]]) -> Tuple[str, List[str]]:
    """
    Create a concise, evidence-grounded extractive summary and key points
    referencing specific page numbers.
    """
    if not pages:
        return f"No extractable text was found in {filename}.", []

    key_points: List[str] = []
    for page_num, text in pages[:5]:
        cleaned = (text or "").strip()
        if not cleaned:
            continue
        sentences = re.split(r"(?<=[.!?।])\s+|\n+", cleaned)
        for sent in sentences:
            s = sent.strip()
            if len(s) >= 30:
                key_points.append(f"Page {page_num}: {s[:220]}{'...' if len(s) > 220 else ''}")
                break

    total_words = sum(len((t or "").split()) for _, t in pages)
    overview = (
        f"{filename} spans {len(pages)} page(s) with approximately {total_words:,} words. "
        + (key_points[0] if key_points else "Text extracted and indexed for retrieval.")
    )
    return overview, key_points
