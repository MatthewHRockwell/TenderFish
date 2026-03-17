"""SQLAlchemy models for TenderFish."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


class Run(Base):
    __tablename__ = "runs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    company_name = Column(String, nullable=False)
    capabilities = Column(Text, default="")
    keywords = Column(JSON, default=list)
    sectors = Column(JSON, default=list)
    geography = Column(String, default="")
    certifications = Column(String, default="")
    opportunity_types = Column(JSON, default=list)
    exclusions = Column(Text, default="")
    selected_sources = Column(JSON, default=list)
    status = Column(String, default="pending")  # pending, running, completed, failed
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)
    total_sources = Column(Integer, default=0)
    completed_sources = Column(Integer, default=0)
    total_opportunities = Column(Integer, default=0)
    error_summary = Column(Text, nullable=True)
    # Per-source status tracking
    source_statuses = Column(JSON, default=dict)
    # Live browser view URLs from TinyFish (source_id -> url)
    streaming_urls = Column(JSON, default=dict)


class Opportunity(Base):
    __tablename__ = "opportunities"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    run_id = Column(String, nullable=False, index=True)
    source_id = Column(String, nullable=False)
    title = Column(String, nullable=False)
    url = Column(String, default="")
    issuing_organization = Column(String, default="")
    deadline = Column(String, nullable=True)
    budget = Column(String, nullable=True)
    location = Column(String, nullable=True)
    summary = Column(Text, default="")
    required_documents = Column(JSON, default=list)
    eligibility = Column(Text, default="")
    submission_steps = Column(Text, default="")
    confidence_score = Column(Float, default=0.5)
    match_score = Column(Float, default=0.0)
    match_reason = Column(String, default="")
    blockers = Column(JSON, default=list)
    recommended_action = Column(String, default="")
    raw_payload = Column(JSON, default=dict)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Source(Base):
    __tablename__ = "sources"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    base_url = Column(String, nullable=False)
    enabled = Column(Integer, default=1)
    auth_notes = Column(String, default="")
    extraction_notes = Column(Text, default="")


# Database setup
DATABASE_URL = "sqlite:///./tenderfish.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


def init_db():
    """Create tables and seed sources."""
    Base.metadata.create_all(engine)

    db = SessionLocal()
    if db.query(Source).count() == 0:
        sources = [
            Source(
                id="sam_gov",
                name="SAM.gov",
                base_url="https://sam.gov/search/?index=opp&sort=-modifiedDate&sfm%5Bstatus%5D%5Bis_active%5D=true",
                enabled=1,
                auth_notes="Public, no auth required",
                extraction_notes="Contract opportunities. Use keyword search + NAICS filter.",
            ),
            Source(
                id="grants_gov",
                name="Grants.gov",
                base_url="https://www.grants.gov/search-grants",
                enabled=1,
                auth_notes="Public, no auth required",
                extraction_notes="Federal grants. Search by keyword, filter by agency + eligibility.",
            ),
            Source(
                id="sbir_gov",
                name="SBIR.gov",
                base_url="https://www.sbir.gov/sbirsearch/topic/current",
                enabled=1,
                auth_notes="Public, no auth required",
                extraction_notes="SBIR/STTR solicitations. Search by keyword + agency.",
            ),
        ]
        db.add_all(sources)
        db.commit()
    db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
