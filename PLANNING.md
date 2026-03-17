# TenderFish — Planning Package (Phase 0)

## A. Product Brief

**TenderFish** is an autonomous procurement intelligence agent that uses TinyFish web agents to search live government opportunity portals, extract structured data, and deliver ranked, actionable results.

Users provide a company profile (capabilities, keywords, sectors, certifications). TenderFish dispatches AI web agents to navigate SAM.gov, Grants.gov, and SBIR.gov in real-time — handling search, pagination, filters, and detail extraction — then returns a scored, prioritized action brief.

One search replaces hours of manual portal browsing across fragmented government sites.

## B. User and Problem Definition

**Target User:** Small business government contracting officers, BD managers, grant writers, and SBIR/STTR proposal teams at companies with 5-500 employees.

**Problem:** Federal procurement opportunities are scattered across 3+ portals with different UIs, search paradigms, and data formats. A single daily opportunity scan requires:
- Visiting SAM.gov, Grants.gov, SBIR.gov separately
- Running keyword searches on each
- Navigating paginated results
- Opening detail pages to assess fit
- Manually tracking deadlines, set-asides, and eligibility
- Comparing across sources

This takes 1-3 hours daily. Most small businesses miss opportunities or check inconsistently.

**Pain removed:** TenderFish automates the entire multi-portal search, extraction, and assessment workflow. A 2-minute form submission replaces 1-3 hours of manual browsing.

## C. Value Proposition

> "Give TenderFish your company profile. It autonomously searches live procurement portals, extracts the best-fit opportunities, and returns a structured action brief — in minutes instead of hours."

**Why compelling:**
- Solves a real, expensive problem ($50-150/hr analyst time)
- Works on live websites in real-time (not cached/scraped data)
- Covers multiple portals in one action
- Adds intelligence (scoring, blockers, recommendations) on top of extraction
- Users can watch the agent work via live streaming URLs

## D. Source Selection Table

| Source | URL | Value | Complexity | Auth Risk | Demo Suitability | MVP Priority |
|--------|-----|-------|------------|-----------|------------------|--------------|
| SAM.gov | sam.gov | High — primary federal contracting portal | Medium — dynamic filters, pagination | None — public | Excellent — rich results | P0 |
| Grants.gov | grants.gov | High — federal grants hub | Medium — search + detail pages | None — public | Good — clear structure | P0 |
| SBIR.gov | sbir.gov | High — SBIR/STTR topics | Low-Medium — keyword search | None — public | Good — niche value | P0 |

All three sources are public, require no authentication, return structured opportunity data, and demonstrate meaningful multi-step web workflows.

## E. Architecture Proposal

```
┌──────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Frontend   │────▶│   Backend API    │────▶│  TinyFish API   │
│  Next.js 16  │◀────│   FastAPI        │◀────│  SSE Streaming  │
│  Tailwind    │     │                  │     │                 │
│  Port 3001   │     │  Port 8000       │     │  agent.tinyfish │
└──────────────┘     └──────┬───────────┘     └─────────────────┘
                            │
                    ┌───────┴────────┐
                    │   SQLite DB    │
                    │  tenderfish.db │
                    └────────────────┘
```

**Frontend:** Next.js 16 + React 19 + TypeScript + Tailwind CSS v4. Client-side rendered pages for real-time polling. Three routes: home (form), run (progress + results), opportunity (detail).

**Backend:** FastAPI (Python). Chosen over Node for faster async I/O with httpx SSE streaming. Background tasks via FastAPI BackgroundTasks + asyncio.run wrapper.

**TinyFish Integration:** `tinyfish/client.py` — SSE streaming client using httpx. Captures all 5 event types (STARTED, STREAMING_URL, PROGRESS, COMPLETE, HEARTBEAT). Progress callbacks update DB in real-time.

**Storage:** SQLite — zero-config, sufficient for hackathon, persists across restarts.

**Job Flow:**
1. Frontend POSTs company profile → Backend creates Run record
2. BackgroundTask launches `run_search()` in new event loop
3. `run_search()` dispatches parallel async tasks per source
4. Each source task: build goal → POST TinyFish SSE → parse → normalize → score
5. Frontend polls `/api/runs/{id}` every 2s, fetches opportunities on completion

**Error Handling:** Per-source isolation. One source failing doesn't abort others. Partial results are kept. Timeouts handled at client (300s) and orchestrator levels.

## F. Data Schema

### Run
| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Primary key |
| company_name | string | Company name |
| capabilities | text | Free-text capabilities |
| keywords | JSON list | Search keywords |
| sectors | JSON list | Target sectors |
| geography | string | Geographic focus |
| certifications | string | Company certs |
| opportunity_types | JSON list | SBIR, Contract, Grant, etc. |
| exclusions | text | Excluded categories |
| selected_sources | JSON list | Source IDs to search |
| status | string | pending/running/completed/failed |
| started_at | datetime | Run start time |
| completed_at | datetime | Run completion time |
| total_sources | int | Number of sources selected |
| completed_sources | int | Sources finished |
| total_opportunities | int | Total opportunities found |
| error_summary | text | Aggregated error messages |
| source_statuses | JSON dict | Per-source status strings |
| streaming_urls | JSON dict | Per-source live browser URLs |

### Opportunity
| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Primary key |
| run_id | string | Foreign key to Run |
| source_id | string | Source identifier |
| title | string | Opportunity title |
| url | string | Link to source portal |
| issuing_organization | string | Agency/department |
| deadline | string | Response deadline |
| budget | string | Award ceiling/amount |
| location | string | Geographic location |
| summary | text | Description |
| required_documents | JSON list | Required submission docs |
| eligibility | text | Eligibility requirements |
| submission_steps | text | How to apply |
| confidence_score | float | Extraction confidence (0-1) |
| match_score | float | Profile match score (0-1) |
| match_reason | string | Why it matched |
| blockers | JSON list | Identified blockers |
| recommended_action | string | Next step recommendation |
| raw_payload | JSON | Original extracted data |
| created_at | datetime | Record creation time |

### Source
| Field | Type | Description |
|-------|------|-------------|
| id | string | Primary key (sam_gov, etc.) |
| name | string | Display name |
| base_url | string | Starting URL |
| enabled | int | 1=active, 0=disabled |
| auth_notes | string | Authentication requirements |
| extraction_notes | text | Field mapping hints |

## G. TinyFish Integration Plan

**Endpoint:** `POST /v1/automation/run-sse` (SSE streaming)

**Auth:** `X-API-Key` header from `TINYFISH_API_KEY` env var

**SSE Events Handled:**
| Event | Action |
|-------|--------|
| STARTED | Store run_id |
| STREAMING_URL | Store URL, update DB for frontend display |
| PROGRESS | Update source status with purpose text |
| COMPLETE | Extract status, result, error; return |
| HEARTBEAT | Ignore (keep-alive) |

**Goal Construction:** Per-source goal builders in `tinyfish/goals.py`. Each generates a natural-language goal that specifies:
- What to search for (keywords, filters)
- How many results (up to 15)
- What fields to extract (title, deadline, agency, etc.)
- What to do if blocked (return partial results)
- Output format (JSON array)

**Partial Failure Strategy:** Each source executes independently. A source timeout or error is recorded but doesn't fail the run. Results from successful sources are still persisted and scored.

**Timeout:** 300s per source (TinyFish agent navigation can take 2-4 minutes for complex multi-page workflows).

## H. Build Plan

| Phase | Milestone | Status |
|-------|-----------|--------|
| 0 | Planning package | This document |
| 1 | MVP skeleton (frontend + backend + DB + TinyFish client) | COMPLETE |
| 2 | Live agent execution (3 sources, real results) | COMPLETE |
| 3 | Intelligence layer (scoring, blockers, recommendations) | COMPLETE |
| 4 | UX polish (progress, streaming, brief, timer) | COMPLETE |
| 5 | Submission package (docs, demo script, X post) | IN PROGRESS |

## I. Master Checklist

### Planning
- [x] Product brief
- [x] User and problem definition
- [x] Value proposition
- [x] Source selection table
- [x] Architecture proposal
- [x] Data schema
- [x] TinyFish integration plan
- [x] Build plan
- [x] Master checklist
- [x] Definition of done
- [x] Risks and mitigations

### Architecture
- [x] Frontend scaffold (Next.js 16 + Tailwind)
- [x] Backend scaffold (FastAPI)
- [x] Database models (SQLAlchemy + SQLite)
- [x] TinyFish client wrapper (SSE streaming)
- [x] Goal construction helpers (3 sources)
- [x] Run orchestrator (parallel async execution)
- [x] Results normalization pipeline

### TinyFish Integration
- [x] SSE streaming client
- [x] STARTED event handling
- [x] STREAMING_URL capture + DB persistence
- [x] PROGRESS event capture + live status updates
- [x] COMPLETE event parsing + result extraction
- [x] HEARTBEAT handling
- [x] Timeout handling (300s)
- [x] HTTP error handling
- [x] Robust output parsing (10+ key formats + fallback)

### Source Execution
- [x] SAM.gov goal builder + live execution (15 results validated)
- [x] Grants.gov goal builder + live execution (3 results validated)
- [x] SBIR.gov goal builder + live execution (completed status confirmed)
- [x] Parallel source execution
- [x] Per-source error isolation
- [x] Per-source progress tracking

### Intelligence Layer
- [x] Keyword matching scorer
- [x] Sector matching scorer (1.5x weight)
- [x] Capability matching scorer
- [x] Deadline proximity bonus
- [x] Blocker detection (clearance, certs, set-asides, deadlines)
- [x] Recommended action generator (PURSUE/REVIEW/SKIP)
- [x] Action brief endpoint (top 5 with verdicts)

### Frontend
- [x] Home page with company profile form
- [x] Pre-seeded sample profile
- [x] Source selection toggles
- [x] Loading state with spinner
- [x] Run progress page with source status
- [x] Real-time progress messages from TinyFish
- [x] Live streaming URL ("Watch Live" links)
- [x] Elapsed timer
- [x] Action brief display (PURSUE/REVIEW/SKIP badges)
- [x] Results list sorted by relevance
- [x] Blocker count badges
- [x] Opportunity detail page
- [x] Score badges (color-coded)
- [x] External link to source portal
- [x] Back navigation
- [x] New Search button
- [x] Empty state (no results)
- [x] Error state
- [x] "Powered by TinyFish" footer

### Error Handling
- [x] Per-source failure isolation
- [x] Timeout handling (client + orchestrator)
- [x] HTTP error reporting
- [x] Graceful partial results
- [x] Error summary in run status

### Submission Package
- [x] Business case summary
- [x] Technical architecture summary
- [x] Demo script / runbook
- [x] X launch post draft
- [ ] Demo video recording (user records)
- [ ] X post published (user publishes)

### Final Review
- [x] End-to-end multi-source live test (SAM.gov 12 + Grants.gov 7 = 19 opportunities)
- [x] Demo path dry run (simpler keywords = faster, more reliable)
- [x] All challenge requirements verified (see below)
- [ ] Demo video recorded (user)
- [ ] X post published (user)

## J. Definition of Done

The project is complete when:
1. The app runs against live websites and returns real structured results
2. At least 2 sources return real opportunities in a single run
3. Results are scored, have blockers identified, and include action recommendations
4. The demo flow works reliably (form → launch → progress → results → detail)
5. The submission package is complete (business case, architecture, demo script, X post)
6. The demo video is recorded and shows live TinyFish web navigation
7. The X post is published tagging @Tiny_fish
8. The final checklist audit passes with no blockers

## K. Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| TinyFish agent timeout on complex sites | Medium | Medium | 300s timeout, partial results kept, per-source isolation |
| Government portal changes layout | Low | High | Natural-language goals are resilient to minor UI changes |
| CAPTCHA blocks agent | Medium | Low | Goals instruct agent to return partial results if blocked |
| Zero results from a source | Medium | Low | Other sources still return results; empty state handled in UI |
| TinyFish API rate limits | Low | High | Sequential source execution as fallback; only 3 sources |
| Demo recording timing | Medium | Medium | Pre-seed with known-good keywords; have backup recording |
| SQLite concurrency under load | Low | Low | Single-user hackathon demo; not a production concern |

## Challenge Requirements Verification

| Requirement | Status | Evidence |
|-------------|--------|----------|
| App solves a real-world problem | PASS | Automates 1-3 hr/day procurement portal scanning |
| Performs real multi-step web workflows | PASS | Agents search, filter, paginate, extract across SAM.gov, Grants.gov |
| Uses TinyFish as core browser execution | PASS | All extraction via TinyFish SSE API |
| Raw 2-3 min demo video (no slides) | READY | Demo script prepared, app validated |
| Demo shows live website navigation | PASS | Real-time progress messages + streaming URL |
| Public X post tagging @Tiny_fish | READY | Draft prepared (3 options) |
| Business case included | PASS | BUSINESS_CASE.md |
| Technical architecture included | PASS | TECHNICAL_ARCHITECTURE.md |
| Natural-language goal prompts | PASS | Per-source goal builders in goals.py |
| Live website interaction | PASS | SAM.gov, Grants.gov, SBIR.gov |
| Dynamic page support | PASS | JavaScript-heavy SAM.gov works |
| Structured outputs | PASS | JSON arrays with normalized fields |
| SSE streaming for live UI | PASS | Progress + streaming URL events |
| Error/partial result handling | PASS | Per-source isolation, timeout handling |

## L. Immediate Next Steps

1. ~~Build MVP skeleton~~ DONE
2. ~~Validate live execution~~ DONE
3. ~~Add intelligence layer~~ DONE
4. ~~Polish UI~~ DONE
5. Complete submission documents (this session)
6. Run multi-source live test for final validation
7. Record demo video
8. Publish X post
