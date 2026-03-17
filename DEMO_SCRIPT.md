# TenderFish — Demo Script (2-3 Minute Raw Walkthrough)

## Pre-Demo Setup

1. Backend running: `cd backend && PYTHONPATH=.:$PYTHONPATH uvicorn app.main:app --port 8000`
2. Frontend running: `cd frontend && npx next dev --port 3001`
3. Fresh database: `rm -f backend/tenderfish.db` (auto-recreates on startup)
4. Browser open to `http://localhost:3001`
5. Screen recording started (OBS or similar)

## Demo Flow

### [0:00-0:15] Opening — The Problem

**Say:** "Small businesses spend 1-3 hours a day manually searching government procurement portals — SAM.gov, Grants.gov, SBIR.gov — each with different interfaces and data formats. TenderFish automates that entire workflow using TinyFish web agents."

**Show:** The TenderFish home page. Point out the company profile form already pre-seeded.

### [0:15-0:35] The Setup — Company Profile

**Say:** "Here's our company profile — Rockwell Intelligence, an AI and embedded systems company. We've set our keywords, target sectors, and we're searching across all three government portals simultaneously."

**Show:** Scroll through the form briefly:
- Company name: Rockwell Intelligence LLC
- Capabilities: AI, embedded systems, FPGA, cybersecurity
- Keywords: artificial intelligence, machine learning, cybersecurity, embedded systems, FPGA
- Sectors: Defense, Intelligence Community, Homeland Security, NASA, NSF
- All three sources selected (SAM.gov, Grants.gov, SBIR.gov)

### [0:35-0:45] Launch

**Say:** "One click launches autonomous agents across all three portals."

**Action:** Click "Search 3 Sources" button.

**Show:** The run page loads with:
- "Searching..." header
- Three source rows all showing "pending" then "running"
- Elapsed timer counting up

### [0:45-1:30] Live Agent Execution

**Say:** "These are real TinyFish web agents navigating live government websites right now. You can see what each agent is doing — searching, filtering, extracting data."

**Show:** Watch the progress messages update in real-time:
- SAM.gov: "Input keywords for search" → "Expand Federal Organizations to filter by Defense" → "Extract details for the first 15 opportunities"
- Point out the streaming URL: "And you can actually watch the agent's browser live" (click "Watch Live" if bandwidth permits)
- Sources completing one by one

**Note:** This takes 2-4 minutes in real-time. For the recording, you can narrate over the wait or cut to completion. Best approach: narrate the progress messages as they change, showing it's doing real work.

### [1:30-2:00] Results — Action Brief

**Say:** "15 opportunities found from SAM.gov alone. TenderFish doesn't just find them — it scores each one against our company profile and gives actionable recommendations."

**Show:**
- The Action Brief section: PURSUE / REVIEW / SKIP verdicts
- Point out a top match: "This one's a 100% match — AI development for the Navy, due March 31st. TenderFish says PURSUE."
- Scroll through the results list showing match percentages, source tags, deadlines

### [2:00-2:30] Opportunity Detail

**Say:** "Let's drill into our top match."

**Action:** Click on the top-scored opportunity.

**Show:**
- Full detail view: title, agency, deadline, budget, match score
- Summary section
- Blockers section (if any): "It flagged that this requires a security clearance — something our company would need to address"
- Recommended action: "Strong match. Review full solicitation, prepare capability statement, and begin proposal draft."
- "View on SAM.gov" button — this links directly to the live listing

### [2:30-2:45] Closing

**Say:** "TenderFish replaces hours of manual portal browsing with a 2-minute automated scan. It uses TinyFish to do the hard part — navigating real, live government websites — and adds intelligence on top: scoring, blocker detection, and actionable recommendations. This is the seed of a real product for the $700 billion federal procurement market."

**Show:** Click "New Search" to show it's ready for another run.

---

## Exact Input Profile (Copy-Paste Ready)

Pre-seeded in the app. No manual entry needed for the demo.

| Field | Value |
|-------|-------|
| Company Name | Rockwell Intelligence LLC |
| Capabilities | Artificial intelligence, delta-state computing, embedded systems, FPGA development, formal verification, cybersecurity research |
| Keywords | cybersecurity, artificial intelligence |
| Sectors | Defense |
| Geography | United States |
| Certifications | (empty) |
| Opportunity Types | SBIR, STTR, Contract, Grant |
| Exclusions | Construction, janitorial, food services |
| Sources | SAM.gov, Grants.gov, SBIR.gov (all selected) |

## Fallback Plan

| Issue | Fallback |
|-------|----------|
| One source times out | Other sources still show results. Note: "One source took longer but the others returned real results." |
| Zero results from a source | Expected for niche keywords. Note: "No SBIR topics matched this quarter, but we got 15 from SAM.gov." |
| TinyFish API down | Use pre-recorded results from a successful run. Have the database from a previous run ready to swap in. |
| Slow agent (>3 min) | Narrate the progress messages while waiting. The streaming URL is the wow factor while waiting. |

## What to Highlight for Judges

1. **Real live-web execution** — not mock data, not static scraping. The agent navigates SAM.gov's JavaScript-heavy dynamic UI in real-time.
2. **Multi-step workflow** — search, filter, paginate, extract across multiple pages.
3. **Structured output from unstructured web** — normalized opportunities with scores from 3 different portal formats.
4. **Intelligence layer** — scoring, blockers, and recommendations make results actionable, not just informational.
5. **Live visibility** — progress messages and streaming URLs let users watch the agent work.
6. **Real business value** — $700B market, 330K+ potential users, clear path to revenue.
