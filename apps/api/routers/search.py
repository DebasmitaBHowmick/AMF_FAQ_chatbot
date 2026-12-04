from __future__ import annotations

from fastapi import APIRouter, HTTPException

from apps.api.models import SearchRequest, SearchResponse, SearchResult
from apps.api.rag.retrieval import retrieve

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResponse)
def search(request: SearchRequest) -> SearchResponse:
    query = request.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
    retrieval = retrieve(query, top_k=request.top_k)
    return SearchResponse(
        query=query,
        intent=retrieval.detected.intent,
        scheme_id=retrieval.detected.scheme_id,
        attribute=retrieval.detected.attribute,
        threshold_passed=retrieval.threshold_passed,
        results=[
            SearchResult(
                chunk_id=chunk.chunk_id,
                score=round(chunk.score, 4),
                cosine=round(chunk.cosine, 4),
                doc_id=chunk.doc_id,
                doc_type=chunk.doc_type,
                source_title=chunk.source_title,
                source_url=chunk.source_url,
                text=chunk.text,
                chunk_type=chunk.chunk_type,
                attribute=chunk.attribute,
                scheme_id=chunk.scheme_id,
                derived=chunk.derived,
            )
            for chunk in retrieval.results
        ],
    )
