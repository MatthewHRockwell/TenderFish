# TenderFish — Technical Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER BROWSER                             │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │              Next.js 16 Frontend (Port 3001)              │  │
│  │                                                           │  │
│  │  ┌─────────┐  ┌──────────────┐  ┌───────────────────┐    │  │
│  │  │  Home   │  │ Run Progress │  │ Opportunity Detail│    │  │
│  │  │  Form   │──│ + Action     │──│ + Blockers        │    │  │
│  │  │         │  │   Brief      │  │ + Recommendation  │    │  │
│  │  └─────────┘  └──────┬───────┘  └───────────────────┘    │  │
│  └──────────────────────┼────────────────────────────────────┘  │
└─────────────────────────┼───────────────────────────────────────┘
                          │ REST API (poll every 2s)
┌─────────────────────────┼───────────────────────────────────────┐
│              FastAPI Backend (Port 8000)                         │
│                         │                                       │
│  ┌──────────┐  ┌────────┴─────────┐  ┌────────────────────┐    │
│  │  Routes  │  │   Orchestrator   │  │  Intelligence      │    │
│  │ main.py  │  │ orchestrator.py  │  │  intelligence.py   │    │
│  │          │  │                  │  │                    │    │
│  │ POST /   │  │ Parallel async   │  │ Score (0-1)        │    │
│  │ api/runs │──│ task dispatch    │──│ Blocker detection  │    │
│  │          │  │ Per-source       │  │ PURSUE/REVIEW/SKIP │    │
│  │ GET /api │  │ isolation        │  │ Action brief       │    │
│  │ /runs/id │  │                  │  │                    │    │
│  └──────────┘  └────────┬─────────┘  └────────────────────┘    │
│                         │                                       │
│  ┌──────────────────────┴──────────────────────────────────┐    │
│  │              TinyFish Integration Layer                  │    │
│  │                                                         │    │
│  │  ┌──────────────┐  ┌─────────────────────────────────┐  │    │
│  │  │  client.py   │  │         goals.py                │  │    │
│  │  │              │  │                                 │  │    │
│  │  │ SSE stream   │  │ SAM.gov goal builder            │  │    │
│  │  │ 5 event      │  │ Grants.gov goal builder         │  │    │
│  │  │ types        │  │ SBIR.gov goal builder           │  │    │
│  │  │ Progress     │  │                                 │  │    │
│  │  │ callbacks    │  │ Natural-language prompts with    │  │    │
│  │  │              │  │ field specs + stop conditions    │  │    │
│  │  └──────┬───────┘  └─────────────────────────────────┘  │    │
│  └─────────┼───────────────────────────────────────────────┘    │
│            │                                                    │
│  ┌─────────┴────────┐                                           │
│  │   SQLite DB      │                                           │
│  │  tenderfish.db   │                                           │
│  │                  │                                           │
│  │  Runs            │                                           │
│  │  Opportunities   │                                           │
│  │  Sources         │                                           │
│  └──────────────────┘                                           │
└─────────────────────────────────────────────────────────────────┘
                          │
                          │ POST /v1/automation/run-sse
                          │ SSE streaming response
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    TinyFish Web Agent API                        │
│                                                                 │
│  Receives natural-language goals                                │
│  Launches headless browser agent                                │
│  Navigates live websites autonomously                           │
│  Returns structured results via SSE stream                      │
│  Provides live browser streaming URL                            │
│                                                                 │
│  Events: STARTED → STREAMING_URL → PROGRESS* → COMPLETE        │
└─────────────────────────────────────────────────────────────────┘
                          │
            ┌─────────────┼─────────────┐
            ▼             ▼             ▼
      ┌──────────┐ ┌──────────┐ ┌──────────┐
      │ SAM.gov  │ │Grants.gov│ │ SBIR.gov │
      │          │ │          │ │          │
      │ Search   │ │ Search   │ │ Search   │
      │ Filter   │ │ Browse   │ │ Browse   │
      │ Paginate │ │ Extract  │ │ Extract  │
      │ Extract  │ │          │ │          │
      └──────────┘ └──────────┘ └──────────┘
```

## Technology Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| Frontend | Next.js 16, React 19, TypeScript, Tailwind v4 | Fast scaffold, SSR for initial load, Tailwind for rapid styling |
| Backend | FastAPI (Python 3.12) | Native async/await for SSE streaming, fast development, excellent httpx integration |
| HTTP Client | httpx | Async streaming support for SSE, timeout management |
| Database | SQLite via SQLAlchemy | Zero-config, single-file, sufficient for demo scale |
| Async Execution | asyncio + FastAPI BackgroundTasks | Parallel source execution without external queue |
| TinyFish API | SSE streaming endpoint | Real-time progress visibility, streaming browser URLs |

## TinyFish Integration

### Endpoint Strategy

We use the **SSE streaming endpoint** (`POST /v1/automation/run-sse`) exclusively. This was chosen over sync/async polling because:

1. **Real-time progress** — PROGRESS events show what the agent is doing (e.g., "Navigating search results", "Extracting details for the first 15 opportunities")
2. **Live browser view** — STREAMING_URL events provide a URL where users can watch the agent navigate in real-time
3. **Single connection** — No polling overhead; results arrive as soon as the agent finishes

### Goal Construction

Each source has a dedicated goal builder (`tinyfish/goals.py`) that generates natural-language prompts. Goals specify:

- **What to search for** — Keywords from the user's profile
- **How to filter** — Geography, sectors, agencies
- **What to extract** — Explicit field list (title, deadline, agency, URL, summary, etc.)
- **How many results** — Up to 15 per source
- **What to do if blocked** — Return partial results with explanation
- **Output format** — JSON array of objects

Example SAM.gov goal (abbreviated):
```
Go to SAM.gov and search for active contract opportunities.
Search for: artificial intelligence, cybersecurity
Filter results to geography: United States. Focus on sectors: Defense.
For each opportunity on the first 2-3 pages (up to 15), extract:
- title, solicitation_number, issuing_organization, deadline, ...
Return the results as a JSON array of objects.
If you encounter a CAPTCHA, return whatever results you have so far.
```

### Output Parsing

TinyFish agents return varied formats. Our `parse_opportunities()` function handles:
- Direct JSON arrays
- Dicts with known keys (`results`, `opportunities`, `search_results`, etc.)
- Dicts with unknown keys (fallback: find any list-of-dicts value)
- JSON embedded in markdown code blocks
- JSON arrays buried in free text
- Single opportunity dicts

This robustness is critical — the agent's output format varies between runs.

## Live Workflow Execution

### Parallel Dispatch

When a user creates a run, the orchestrator:

1. Creates one `asyncio.Task` per selected source
2. All tasks begin executing simultaneously
3. Each task independently connects to TinyFish SSE
4. Progress callbacks update the database in real-time
5. Results from each source are normalized, scored, and persisted independently

### Per-Source Isolation

If SAM.gov times out but Grants.gov succeeds, the run still completes with Grants.gov results. The error is logged in `error_summary` and the source status shows `failed: ...` while other sources show `completed (N found)`.

## Intelligence Pipeline

After extraction, each opportunity passes through:

1. **Scoring** — Keyword match (1x), sector match (1.5x), capability match (0.5x), deadline proximity bonus (+0.1 for 7-60 days)
2. **Blocker Detection** — Scans for clearance requirements, certification set-asides (8(a), HUBZone, SDVOSB), tight deadlines (<7 days)
3. **Action Recommendation** — Maps score + blockers to verdict: PURSUE (≥60%, no blockers), REVIEW (≥30%), SKIP (<30%)
4. **Brief Generation** — Top 5 opportunities with verdicts, match percentages, and recommended next steps

## Reliability and Error Handling

| Scenario | Handling |
|----------|---------|
| TinyFish 4xx/5xx | Return error status, record in source_statuses |
| Agent timeout (>300s) | httpx TimeoutException caught, source marked failed |
| No results from agent | Empty list returned, source marked "completed (0 found)" |
| Agent returns unexpected format | Fallback parsing chain (10+ strategies) |
| One source fails | Other sources continue independently |
| Database error during progress update | Silently caught, doesn't interrupt search |
| Frontend loses connection | Polling resumes automatically on reconnect |

## File Structure

```
TenderFish/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI routes + schemas
│   │   ├── models.py          # SQLAlchemy models + DB setup
│   │   ├── orchestrator.py    # Parallel source execution + normalization
│   │   └── intelligence.py    # Scoring, blockers, recommendations
│   ├── tinyfish/
│   │   ├── client.py          # SSE streaming client + output parser
│   │   └── goals.py           # Per-source goal builders
│   ├── .env                   # TINYFISH_API_KEY
│   └── requirements.txt       # Python dependencies
├── frontend/
│   ├── src/app/
│   │   ├── page.tsx           # Home — company profile form
│   │   ├── layout.tsx         # Root layout + nav
│   │   ├── run/[id]/page.tsx  # Run progress + results + brief
│   │   └── opportunity/[id]/page.tsx  # Opportunity detail
│   ├── .env.local             # NEXT_PUBLIC_API_URL
│   └── package.json           # Next.js 16 + React 19
├── PLANNING.md                # Phase 0 planning package
├── BUSINESS_CASE.md           # Business case summary
├── TECHNICAL_ARCHITECTURE.md  # This document
├── DEMO_SCRIPT.md             # Demo runbook
└── .gitignore
```
