"""Run orchestrator — executes TinyFish agents across sources in parallel."""

import asyncio
import logging
import uuid
from datetime import datetime, timezone

from app.intelligence import detect_blockers, recommend_action
from app.intelligence import score_opportunity as score_opp
from app.models import Opportunity, Run, SessionLocal
from tinyfish.client import parse_opportunities, submit_task
from tinyfish.goals import SOURCE_GOAL_BUILDERS


def normalize_opportunity(raw: dict, source_id: str, run_id: str) -> dict:
    """Map raw extracted fields to our normalized schema."""
    return {
        "id": str(uuid.uuid4()),
        "run_id": run_id,
        "source_id": source_id,
        "title": raw.get("title", "Untitled Opportunity"),
        "url": raw.get("url", ""),
        "issuing_organization": raw.get("issuing_organization", raw.get("agency", "")),
        "deadline": raw.get("deadline", raw.get("close_date", "")),
        "budget": raw.get("award_ceiling", raw.get("award_amount", raw.get("budget", ""))),
        "location": raw.get("location", raw.get("geography", "")),
        "summary": raw.get("summary", raw.get("description", "")),
        "required_documents": raw.get("required_documents", []),
        "eligibility": raw.get("eligibility", ""),
        "submission_steps": raw.get("submission_steps", ""),
        "confidence_score": 0.7,
        "raw_payload": raw,
    }



async def execute_source(source_id: str, run: Run, on_progress=None) -> list[dict]:
    """Execute TinyFish agent for a single source. Returns normalized opportunities."""
    builder = SOURCE_GOAL_BUILDERS.get(source_id)
    if not builder:
        return []

    # Build the goal
    kwargs = {
        "keywords": run.keywords or [],
    }
    if source_id != "sbir_gov":
        kwargs["geography"] = run.geography or ""
    kwargs["sectors"] = run.sectors or []

    goal, url = builder(**kwargs)

    # Progress callback that tags events with source_id
    def source_progress(event_type, data):
        if on_progress:
            on_progress(source_id, event_type, data)

    # Execute via TinyFish
    result = await submit_task(goal=goal, url=url, on_progress=source_progress)

    # Extract opportunities — use print() for guaranteed visibility
    raw_result = result.get("result")
    print(f"[{source_id}] TinyFish status={result.get('status')}, error={result.get('error')}")
    print(f"[{source_id}] result type={type(raw_result).__name__}, preview={str(raw_result)[:500]}")
    print(f"[{source_id}] full result keys: {list(result.keys()) if isinstance(result, dict) else 'N/A'}")

    output = result.get("output") or result.get("result") or result.get("data") or result
    raw_opps = parse_opportunities(output)
    print(f"[{source_id}] Parsed {len(raw_opps)} opportunities from output type={type(output).__name__}")

    # Normalize + intelligence
    normalized = []
    for raw in raw_opps:
        opp = normalize_opportunity(raw, source_id, run.id)
        score, reason = score_opp(
            opp,
            run.keywords or [],
            run.sectors or [],
            capabilities=run.capabilities or "",
            certifications=run.certifications or "",
        )
        blockers = detect_blockers(opp, certifications=run.certifications or "")
        action = recommend_action(opp, score, blockers)
        opp["match_score"] = score
        opp["match_reason"] = reason
        opp["blockers"] = blockers
        opp["recommended_action"] = action
        normalized.append(opp)

    return normalized


async def run_search(run_id: str):
    """Execute a full search run across all selected sources."""
    db = SessionLocal()
    try:
        run = db.query(Run).get(run_id)
        if not run:
            return

        run.status = "running"
        run.started_at = datetime.now(timezone.utc)
        run.total_sources = len(run.selected_sources)
        run.source_statuses = {s: "pending" for s in run.selected_sources}
        run.streaming_urls = {}
        db.commit()

        all_opportunities = []
        errors = []

        # Progress callback: updates DB with streaming URLs and progress text
        def on_progress(source_id, event_type, data):
            try:
                if event_type == "streaming_url" and data:
                    urls = dict(run.streaming_urls or {})
                    urls[source_id] = data
                    run.streaming_urls = urls
                    db.commit()
                elif event_type == "progress" and data:
                    statuses = dict(run.source_statuses)
                    statuses[source_id] = f"running | {data}"
                    run.source_statuses = statuses
                    db.commit()
            except Exception:
                pass  # Don't let progress updates break the search

        # Execute sources in parallel
        tasks = {}
        for source_id in run.selected_sources:
            tasks[source_id] = asyncio.create_task(execute_source(source_id, run, on_progress=on_progress))

        for source_id, task in tasks.items():
            try:
                # Update status to running
                statuses = dict(run.source_statuses)
                statuses[source_id] = "running"
                run.source_statuses = statuses
                db.commit()

                opps = await task

                # Update status to completed
                statuses = dict(run.source_statuses)
                statuses[source_id] = f"completed ({len(opps)} found)"
                run.source_statuses = statuses
                run.completed_sources = sum(1 for v in statuses.values() if "completed" in v or "failed" in v)
                db.commit()

                all_opportunities.extend(opps)

            except Exception as e:
                statuses = dict(run.source_statuses)
                statuses[source_id] = f"failed: {str(e)[:100]}"
                run.source_statuses = statuses
                run.completed_sources = sum(1 for v in statuses.values() if "completed" in v or "failed" in v)
                db.commit()
                errors.append(f"{source_id}: {e}")

        # Persist opportunities
        for opp_data in all_opportunities:
            db.add(Opportunity(**opp_data))

        # Sort by match score
        all_opportunities.sort(key=lambda x: x["match_score"], reverse=True)

        # Update run
        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        run.total_opportunities = len(all_opportunities)
        run.error_summary = "; ".join(errors) if errors else None
        db.commit()

    except Exception as e:
        run.status = "failed"
        run.error_summary = str(e)
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
    finally:
        db.close()
