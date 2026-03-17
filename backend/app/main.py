"""TenderFish API — Autonomous Procurement Intelligence."""

import asyncio
import uuid
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.models import Opportunity, Run, Source, get_db, init_db
from app.orchestrator import run_search

app = FastAPI(title="TenderFish API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


# ── Schemas ──────────────────────────────────────────────────────────


class RunCreate(BaseModel):
    company_name: str
    capabilities: str = ""
    keywords: list[str] = []
    sectors: list[str] = []
    geography: str = ""
    certifications: str = ""
    opportunity_types: list[str] = []
    exclusions: str = ""
    selected_sources: list[str] = []


class RunResponse(BaseModel):
    id: str
    company_name: str
    status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    total_sources: int
    completed_sources: int
    total_opportunities: int
    error_summary: str | None = None
    source_statuses: dict
    streaming_urls: dict = {}

    class Config:
        from_attributes = True


class OpportunityResponse(BaseModel):
    id: str
    run_id: str
    source_id: str
    title: str
    url: str
    issuing_organization: str
    deadline: str | None
    budget: str | None
    location: str | None
    summary: str
    required_documents: list
    eligibility: str
    submission_steps: str
    confidence_score: float
    match_score: float
    match_reason: str
    blockers: list
    recommended_action: str

    class Config:
        from_attributes = True


class SourceResponse(BaseModel):
    id: str
    name: str
    base_url: str
    enabled: bool
    auth_notes: str

    class Config:
        from_attributes = True


# ── Routes ───────────────────────────────────────────────────────────


@app.get("/api/sources", response_model=list[SourceResponse])
def list_sources(db: Session = Depends(get_db)):
    return db.query(Source).filter(Source.enabled == 1).all()


def _run_search_sync(run_id: str):
    """Wrapper to run async search in a new event loop (for BackgroundTasks)."""
    asyncio.run(run_search(run_id))


@app.post("/api/runs", response_model=RunResponse)
def create_run(body: RunCreate, background: BackgroundTasks, db: Session = Depends(get_db)):
    sources = body.selected_sources or ["sam_gov", "grants_gov", "sbir_gov"]
    run = Run(
        id=str(uuid.uuid4()),
        company_name=body.company_name,
        capabilities=body.capabilities,
        keywords=body.keywords,
        sectors=body.sectors,
        geography=body.geography,
        certifications=body.certifications,
        opportunity_types=body.opportunity_types,
        exclusions=body.exclusions,
        selected_sources=sources,
        status="pending",
        started_at=datetime.now(timezone.utc),
        total_sources=len(sources),
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    # Launch background task
    background.add_task(_run_search_sync, run.id)

    return run


@app.get("/api/runs/{run_id}", response_model=RunResponse)
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(Run).get(run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    return run


@app.get("/api/runs/{run_id}/opportunities", response_model=list[OpportunityResponse])
def list_opportunities(run_id: str, db: Session = Depends(get_db)):
    opps = (
        db.query(Opportunity)
        .filter(Opportunity.run_id == run_id)
        .order_by(Opportunity.match_score.desc())
        .all()
    )
    return opps


@app.get("/api/opportunities/{opp_id}", response_model=OpportunityResponse)
def get_opportunity(opp_id: str, db: Session = Depends(get_db)):
    opp = db.query(Opportunity).get(opp_id)
    if not opp:
        raise HTTPException(404, "Opportunity not found")
    return opp


@app.get("/api/runs/{run_id}/brief")
def get_brief(run_id: str, db: Session = Depends(get_db)):
    """Generate an action brief for the top opportunities in a run."""
    run = db.query(Run).get(run_id)
    if not run:
        raise HTTPException(404, "Run not found")

    opps = (
        db.query(Opportunity)
        .filter(Opportunity.run_id == run_id)
        .order_by(Opportunity.match_score.desc())
        .limit(5)
        .all()
    )

    brief_items = []
    for opp in opps:
        score_pct = round(opp.match_score * 100)
        verdict = "PURSUE" if score_pct >= 50 else "REVIEW" if score_pct >= 20 else "SKIP"
        brief_items.append({
            "title": opp.title,
            "source": opp.source_id,
            "match": f"{score_pct}%",
            "verdict": verdict,
            "reason": opp.match_reason,
            "deadline": opp.deadline or "Not specified",
            "blockers": opp.blockers or [],
            "action": opp.recommended_action,
        })

    return {
        "company": run.company_name,
        "total_opportunities": run.total_opportunities,
        "sources_searched": len(run.selected_sources),
        "top_opportunities": brief_items,
    }


@app.get("/health")
def health():
    return {"status": "ok", "service": "tenderfish"}
