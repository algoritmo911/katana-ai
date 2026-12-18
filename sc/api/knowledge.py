"""Knowledge Unit HTTP API (standalone FastAPI app for now — merge routers in P0-4)."""
from __future__ import annotations

import time
from collections import defaultdict
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from sc.models import KnowledgeUnit
from sc.services.flowshield import is_under_attack
from sc.services.ku_generator import generate_ku_from_prompt

app = FastAPI(title="Sapiens Knowledge API")

knowledge_units_db: Dict[str, KnowledgeUnit] = {}
rate_tracker: Dict[str, List[float]] = defaultdict(list)
REQUEST_WINDOW_SECONDS = 60


class KUDefinition(BaseModel):
    prompt: str
    context: Dict[str, Any] = {}


def get_request_count_for_ip(ip: str) -> int:
    now = time.time()
    rate_tracker[ip] = [t for t in rate_tracker[ip] if now - t < REQUEST_WINDOW_SECONDS]
    return len(rate_tracker[ip])


def record_request_for_ip(ip: str) -> None:
    rate_tracker[ip].append(time.time())


@app.post("/api/knowledge/units", response_model=KnowledgeUnit, status_code=201)
async def create_knowledge_unit(definition: KUDefinition, request: Request):
    client_ip = request.client.host if request.client else "unknown"
    count = get_request_count_for_ip(client_ip)
    if is_under_attack(ip=client_ip, request_count=count + 1):
        record_request_for_ip(client_ip)
        raise HTTPException(status_code=429, detail=f"Too many requests from {client_ip}")

    record_request_for_ip(client_ip)

    try:
        ku = generate_ku_from_prompt(prompt=definition.prompt, context=definition.context)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate KU: {e}") from e

    if ku.id in knowledge_units_db:
        raise HTTPException(status_code=500, detail=f"Duplicate KU ID: {ku.id}")

    knowledge_units_db[ku.id] = ku
    return ku


@app.get("/api/knowledge/units/{ku_id}", response_model=KnowledgeUnit)
async def get_knowledge_unit(ku_id: str):
    if ku_id not in knowledge_units_db:
        raise HTTPException(status_code=404, detail=f"KU '{ku_id}' not found")
    return knowledge_units_db[ku_id]
