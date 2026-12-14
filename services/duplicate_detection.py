import re
from difflib import SequenceMatcher
from models.bug import Bug

STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "but",
    "by",
    "for",
    "from",
    "has",
    "have",
    "in",
    "into",
    "is",
    "it",
    "its",
    "not",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "was",
    "were",
    "when",
    "while",
    "with",
    "after",
    "before",
    "still",
    "should",
    "issue",
    "bug",
    "problem",
}


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]{2,}", (text or "").lower())
    return {t for t in tokens if t not in STOP_WORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def _overlap_ratio(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    denom = min(len(a), len(b))
    return len(a & b) / denom if denom else 0.0


def compute_similarity(
    query_title: str,
    query_description: str,
    query_module: str,
    candidate: Bug,
    query_project_id: int | None = None,
) -> tuple[float, list[str]]:
    """Compute similarity between proposed bug details and an existing Bug record."""
    q_title_tokens = _tokenize(query_title)
    c_title_tokens = _tokenize(candidate.title)

    q_body_tokens = _tokenize(f"{query_title} {query_description} {query_module}")
    c_body_tokens = _tokenize(
        f"{candidate.title} {candidate.description} {candidate.affected_module} {candidate.actual_result}"
    )

    title_jaccard = _jaccard(q_title_tokens, c_title_tokens)
    title_overlap = _overlap_ratio(q_title_tokens, c_title_tokens)
    title_seq = SequenceMatcher(
        None, (query_title or "").lower().strip(), (candidate.title or "").lower().strip()
    ).ratio()

    body_jaccard = _jaccard(q_body_tokens, c_body_tokens)
    body_overlap = _overlap_ratio(q_body_tokens, c_body_tokens)

    module_bonus = 0.0
    if query_module and candidate.affected_module:
        qm = query_module.strip().lower()
        cm = candidate.affected_module.strip().lower()
        if qm == cm:
            module_bonus = 0.14
        elif qm in cm or cm in qm:
            module_bonus = 0.08

    project_bonus = 0.05 if (query_project_id and candidate.project_id == query_project_id) else 0.0

    score = (
        0.32 * max(title_jaccard, title_overlap * 0.85)
        + 0.22 * title_seq
        + 0.27 * max(body_jaccard, body_overlap * 0.8)
        + module_bonus
        + project_bonus
    )
    matched = sorted((q_body_tokens & c_body_tokens))[:6]
    return min(1.0, score), matched


def find_similar_bugs(
    title: str,
    description: str = "",
    affected_module: str = "",
    project_id: int | None = None,
    exclude_bug_id: int | None = None,
    threshold: float = 0.24,
    limit: int = 5,
) -> list[dict]:
    """Find potentially duplicate or related bug reports using Python text similarity."""
    clean_title = (title or "").strip()
    clean_desc = (description or "").strip()
    if len(clean_title) < 4 and len(clean_desc) < 10:
        return []

    query = Bug.query
    if exclude_bug_id:
        query = query.filter(Bug.id != exclude_bug_id)

    candidates = query.order_by(Bug.updated_at.desc()).limit(250).all()
    results = []

    for candidate in candidates:
        score, matched_terms = compute_similarity(
            clean_title,
            clean_desc,
            affected_module,
            candidate,
            query_project_id=project_id,
        )
        if score >= threshold:
            results.append(
                {
                    "id": candidate.id,
                    "bug_code": candidate.display_key,
                    "title": candidate.title,
                    "status": candidate.status,
                    "severity": candidate.severity,
                    "project_id": candidate.project_id,
                    "project_name": candidate.project.project_name if candidate.project else "",
                    "affected_module": candidate.affected_module,
                    "confidence_score": candidate.confidence_score,
                    "similarity": round(score, 3),
                    "similarity_percent": int(round(score * 100)),
                    "matched_terms": matched_terms,
                }
            )

    results.sort(key=lambda item: item["similarity"], reverse=True)
    return results[:limit]


def is_strong_duplicate_match(similarity_percent: int | float, threshold: int = 60) -> bool:
    """Flag matches exceeding strong duplicate similarity cutoff."""
    return float(similarity_percent) >= float(threshold)



def count_high_confidence_duplicates(matches: list[dict], min_pct: int = 60) -> int:
    """Count candidate duplicates above min_pct similarity."""
    return sum(1 for m in matches if int(m.get("similarity_percent", 0)) >= int(min_pct))
