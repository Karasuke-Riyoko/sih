"""
RAG Service for teachreel-ai.
Retrieves authentic context from the Swami Vivekananda Teachings RAG Dataset (160 records),
with graceful fallback to broader educational reference sources.
"""

import os
import json
import re

DATASET_PATH = os.path.join(os.path.dirname(__file__), "..", "database", "quotes.json")

_TEACHINGS_CACHE = None

def _load_teachings():
    global _TEACHINGS_CACHE
    if _TEACHINGS_CACHE is not None:
        return _TEACHINGS_CACHE
    if os.path.exists(DATASET_PATH):
        try:
            with open(DATASET_PATH, "r", encoding="utf-8") as f:
                _TEACHINGS_CACHE = json.load(f)
                return _TEACHINGS_CACHE
        except Exception as e:
            print(f"Error loading teachings dataset: {e}")
    return {"records": []}

def get_educational_context(topic: str) -> dict:
    """
    Retrieves educational context for the given topic.
    Searches the 160-item Swami Vivekananda RAG dataset first.
    """
    data = _load_teachings()
    records = data.get("records", [])
    topic_lower = topic.lower().strip()
    topic_tokens = set(re.findall(r'[a-zA-Z0-9]+', topic_lower))

    best_match = None
    best_score = 0

    for rec in records:
        score = 0
        theme = rec.get("theme", "").lower()
        keywords = [k.lower() for k in rec.get("keywords", [])]
        teaching = rec.get("teaching", "").lower()
        lesson = rec.get("lesson", "").lower()

        if theme in topic_lower or topic_lower in theme:
            score += 15
        for kw in keywords:
            if kw in topic_lower:
                score += 10
            elif set(re.findall(r'[a-zA-Z0-9]+', kw)) & topic_tokens:
                score += 4
        content_tokens = set(re.findall(r'[a-zA-Z0-9]+', f"{teaching} {lesson}"))
        score += len(content_tokens & topic_tokens) * 2

        if score > best_score:
            best_score = score
            best_match = rec

    if best_match and best_score >= 4:
        quote_part = f"\nAuthentic Quote: \"{best_match['quote']}\"" if best_match.get("quote") else ""
        context = (
            f"Teacher: Swami Vivekananda\n"
            f"Theme: {best_match.get('theme')}\n"
            f"Core Teaching: {best_match.get('teaching')}\n"
            f"Key Lesson: {best_match.get('lesson')}\n"
            f"Suggested Hook: {best_match.get('reel_hook')}{quote_part}\n\n"
            f"Pedagogical Instruction: {data.get('usage_rule', 'Use the teaching and lesson fields to generate original explanations, stories and modern examples.')}"
        )
        return {
            "context": context,
            "sources": ["The Complete Works of Swami Vivekananda (CWSV), Advaita Ashrama"],
            "matched_record": best_match
        }

    # Fallback to wikipedia if not found in dataset
    try:
        import wikipedia
        search_results = wikipedia.search(topic, results=1)
        if search_results:
            page = wikipedia.page(search_results[0], auto_suggest=False)
            return {
                "context": page.summary,
                "sources": [page.url]
            }
    except Exception as e:
        print(f"Error fetching fallback context for {topic}: {e}")

    # Fallback to first teaching if nothing else matches
    if records:
        rec = records[0]
        return {
            "context": f"Swami Vivekananda teaching on {rec.get('theme')}: {rec.get('teaching')} - Lesson: {rec.get('lesson')}",
            "sources": ["Complete Works of Swami Vivekananda"]
        }

    return {"context": f"Provide an inspiring educational teaching on {topic}.", "sources": []}
