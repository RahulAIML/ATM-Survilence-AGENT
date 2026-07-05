"""Natural-language incident search.

Gemini translates the user query into structured filters (threat level,
keywords, time range, camera) applied as SQL; without an API key a keyword
fallback still works. Optionally produces a natural-language answer/summary.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db.models import Incident
from app.llm import gemini

logger = logging.getLogger(__name__)

_INTERPRET_PROMPT = """You translate a security operator's natural-language query about
surveillance incidents into JSON filters.

Query: "{query}"
Current UTC time: {now}

Respond with JSON only:
{{
  "keywords": ["list", "of", "search", "terms"],   // for matching summaries/reasoning
  "threat_levels": ["LOW"|"MEDIUM"|"HIGH"|"CRITICAL"],  // empty = all
  "hours_back": <number or null>,   // e.g. 24 for "today", 168 for "this week", null = all time
  "wants_summary": true/false,      // true if the user asks to summarize/explain
  "limit": <int, default 25>
}}"""


def _fallback_interpretation(query: str) -> dict[str, Any]:
    q = query.lower()
    levels = [lvl for lvl in ("LOW", "MEDIUM", "HIGH", "CRITICAL") if lvl.lower() in q]
    hours = None
    if "today" in q:
        hours = 24
    elif "week" in q:
        hours = 168
    elif "hour" in q:
        hours = 1
    stop = {"show", "all", "find", "events", "incidents", "incident", "the", "this", "with",
            "was", "why", "what", "summarize", "summary", "detections", "involving", "me",
            "list", "today", "yesterday", "week", "hour", "hours", "last", "recent",
            "threat", "level", "high", "low", "medium", "critical"}
    keywords = [w for w in q.replace("?", " ").replace(",", " ").split()
                if len(w) > 2 and w not in stop and not w.isdigit()]
    return {
        "keywords": keywords[:6],
        "threat_levels": levels,
        "hours_back": hours,
        "wants_summary": any(w in q for w in ("summarize", "summary", "why", "explain")),
        "limit": 25,
    }


async def interpret_query(query: str) -> dict[str, Any]:
    result = await gemini.generate_json(
        _INTERPRET_PROMPT.format(query=query, now=datetime.now(timezone.utc).isoformat())
    )
    if not result:
        result = _fallback_interpretation(query)
    result.setdefault("keywords", [])
    result.setdefault("threat_levels", [])
    result.setdefault("hours_back", None)
    result.setdefault("wants_summary", False)
    result.setdefault("limit", 25)
    return result


def apply_filters(db: Session, interp: dict[str, Any]) -> list[Incident]:
    query = db.query(Incident)
    if interp["threat_levels"]:
        query = query.filter(Incident.threat_level.in_([lvl.upper() for lvl in interp["threat_levels"]]))
    if interp["hours_back"]:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=float(interp["hours_back"]))
        query = query.filter(Incident.created_at >= cutoff)
    if interp["keywords"]:
        clauses = []
        for kw in interp["keywords"][:8]:
            like = f"%{kw}%"
            clauses.append(Incident.summary.ilike(like))
            clauses.append(Incident.reasoning.ilike(like))
            clauses.append(Incident.scene_context.ilike(like))
        query = query.filter(or_(*clauses))
    limit = max(1, min(int(interp.get("limit") or 25), 100))
    return query.order_by(Incident.created_at.desc()).limit(limit).all()


async def summarize_results(query: str, incidents: list[Incident]) -> str | None:
    if not incidents:
        return "No matching incidents found."
    listing = "\n".join(
        f"- #{i.id} [{i.threat_level} {i.threat_score:.0f}] {i.created_at:%Y-%m-%d %H:%M}: {i.summary[:200]}"
        for i in incidents[:20]
    )
    answer = await gemini.generate_text(
        f"You are AwareX's incident analyst. The operator asked: \"{query}\"\n\n"
        f"Matching incidents:\n{listing}\n\n"
        "Answer the operator's question concisely and factually based only on these incidents."
    )
    return answer


async def answer_incident_question(incident: Incident, question: str) -> str:
    """Q&A over a single incident (e.g. 'why was this classified HIGH?')."""
    context = (
        f"Incident #{incident.id} ({incident.created_at:%Y-%m-%d %H:%M})\n"
        f"Threat: {incident.threat_level} (score {incident.threat_score})\n"
        f"Summary: {incident.summary}\nScene: {incident.scene_context}\n"
        f"Reasoning: {incident.reasoning}\nPrediction: {incident.prediction}\n"
        f"Recommendation: {incident.recommendation}\n"
        f"Threat breakdown: {incident.threat_breakdown}\n"
        f"Detections: {incident.detections}"
    )
    answer = await gemini.generate_text(
        f"You are AwareX's incident analyst. Using ONLY this incident record:\n\n{context}\n\n"
        f"Operator question: {question}\n\nAnswer clearly and concisely."
    )
    if answer:
        return answer
    # Deterministic fallback
    breakdown = incident.threat_breakdown or []
    contributions = ", ".join(f"{c['event_type']} (+{c['contribution']})" for c in breakdown[:5]) or "no recorded contributions"
    return (
        f"(LLM unavailable — rule-based answer) Incident #{incident.id} was classified "
        f"{incident.threat_level} with Threat Index {incident.threat_score}. "
        f"Main contributing events: {contributions}. Reasoning on record: {incident.reasoning[:400]}"
    )
