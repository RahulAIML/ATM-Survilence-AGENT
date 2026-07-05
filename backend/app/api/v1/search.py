"""Natural-language incident search."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.base import get_db
from app.schemas import IncidentListItem, SearchQuery, SearchResult
from app.services.search import apply_filters, interpret_query, summarize_results

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResult)
async def natural_language_search(payload: SearchQuery, db: Session = Depends(get_db)):
    interpretation = await interpret_query(payload.query)
    incidents = apply_filters(db, interpretation)
    answer = None
    if interpretation.get("wants_summary"):
        answer = await summarize_results(payload.query, incidents)
    return SearchResult(
        interpretation=interpretation,
        results=[IncidentListItem.model_validate(i) for i in incidents],
        answer=answer,
    )
