"""KU graph HTTP API."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from sc.services import ku_graph

app = FastAPI(title="Sapiens Graph API")


class LinkRequest(BaseModel):
    from_ku_id: str
    to_ku_id: str
    weight: float = Field(..., ge=0.0, le=1.0)


@app.post("/api/graph/link", status_code=201)
async def link_knowledge_units(link_request: LinkRequest):
    if link_request.from_ku_id == link_request.to_ku_id:
        raise HTTPException(status_code=400, detail="Cannot link a KU to itself")

    ok = ku_graph.add_link(
        from_ku_id=link_request.from_ku_id,
        to_ku_id=link_request.to_ku_id,
        weight=link_request.weight,
    )
    if not ok:
        raise HTTPException(status_code=400, detail="Failed to create link")

    return {
        "message": "Link created",
        "from_ku_id": link_request.from_ku_id,
        "to_ku_id": link_request.to_ku_id,
        "weight": link_request.weight,
    }


@app.get("/api/graph/links/{ku_id}")
async def get_outgoing_links(ku_id: str):
    links = ku_graph.get_links_from(ku_id) or []
    return {
        "ku_id": ku_id,
        "links": [{"to_ku_id": t, "weight": w} for t, w in links],
    }


@app.get("/api/graph/all_links")
async def get_all_graph_links():
    return ku_graph.get_all_links()
