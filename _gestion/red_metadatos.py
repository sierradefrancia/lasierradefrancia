"""Informative metadata diagnostics for the canonical sitemap; no ranking inference."""

import re
import unicodedata
from collections import defaultdict

# Preserve the comparable policy used in SEO-013 and SEO-014.
MIN_JACCARD = 0.70
MIN_SHARED_TERMS = 7
SHORT_DESCRIPTION = 80
LONG_DESCRIPTION = 160


def terms(value):
    ascii_value = unicodedata.normalize("NFKD", value.lower()).encode("ascii", "ignore").decode()
    return set(re.findall(r"[a-z0-9]+", ascii_value))


def duplicate_groups(pages, key):
    grouped = defaultdict(list)
    for page in pages:
        value = page.get(key, "")
        if value:
            grouped[value].append(page["url"])
    return [
        {"value": value, "urls": sorted(urls)}
        for value, urls in sorted(grouped.items())
        if len(urls) > 1
    ]


def summarize(pages):
    """Review candidates, not errors; no inference of query competition."""
    scope = sorted((p for p in pages if p.get("in_sitemap")), key=lambda p: p["url"])
    nonempty = [(p["url"], terms(p.get("description", ""))) for p in scope if p.get("description")]
    pairs = []
    candidate_urls = set()
    for i, (url, tokens) in enumerate(nonempty):
        if len(tokens) < MIN_SHARED_TERMS:
            continue
        for other_url, other_tokens in nonempty[:i]:
            shared = len(tokens & other_tokens)
            if shared < MIN_SHARED_TERMS:
                continue
            similarity = shared / len(tokens | other_tokens)
            if similarity < MIN_JACCARD:
                continue
            pairs.append({"url": other_url, "other_url": url, "jaccard": round(similarity, 4), "shared_terms": shared})
            candidate_urls.update((url, other_url))
    return {
        "scope_pages": len(scope),
        "length_policy": {"description_shorter_than": SHORT_DESCRIPTION, "description_longer_than": LONG_DESCRIPTION},
        "similarity_policy": {"min_jaccard": MIN_JACCARD, "min_shared_terms": MIN_SHARED_TERMS, "interpretation": "editorial review candidates, not proof of cannibalization"},
        "missing_titles": [p["url"] for p in scope if not p.get("title")],
        "missing_descriptions": [p["url"] for p in scope if not p.get("description")],
        "duplicate_titles": duplicate_groups(scope, "title"),
        "duplicate_descriptions": duplicate_groups(scope, "description"),
        "short_descriptions": [{"url": p["url"], "length": len(p["description"])} for p in scope if p.get("description") and len(p["description"]) < SHORT_DESCRIPTION],
        "long_descriptions": [{"url": p["url"], "length": len(p["description"])} for p in scope if len(p.get("description", "")) > LONG_DESCRIPTION],
        "similar_description_pairs": sorted(pairs, key=lambda p: (-p["jaccard"], p["url"], p["other_url"])),
        "similar_description_pages": sorted(candidate_urls),
        "home": next(({"url": p["url"], "title": p.get("title", ""), "title_length": len(p.get("title", "")), "description_length": len(p.get("description", ""))} for p in scope if p["url"] == "https://lasierradefrancia.es/"), None),
    }
