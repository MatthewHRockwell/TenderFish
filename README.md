# TenderFish

**Autonomous Procurement Intelligence for the Live Web**

TenderFish uses [TinyFish](https://tinyfish.ai) web agents to autonomously search government procurement portals, extract structured opportunity data, and deliver ranked, actionable results.

## What It Does

1. **You provide** a company profile — keywords, sectors, capabilities, certifications
2. **TenderFish dispatches** AI web agents to SAM.gov, Grants.gov, and SBIR.gov simultaneously
3. **Agents navigate** live websites — searching, filtering, paginating, extracting
4. **Results are scored** against your profile with blocker detection and action recommendations
5. **You get** a prioritized action brief in minutes instead of hours

## Quick Start

### Backend

```bash
cd backend
python -m venv ../.venv
source ../.venv/bin/activate
pip install -r requirements.txt

# Set your TinyFish API key
echo "TINYFISH_API_KEY=your-key-here" > .env

# Run
PYTHONPATH=. uvicorn app.main:app --port 8000
```

### Frontend

```bash
cd frontend
npm install
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
npm run dev -- --port 3001
```

Open `http://localhost:3001` — the form is pre-seeded with a sample company profile.

## Architecture

- **Frontend:** Next.js 16 + React 19 + TypeScript + Tailwind CSS v4
- **Backend:** FastAPI (Python) with async orchestration
- **Database:** SQLite via SQLAlchemy
- **Agent API:** TinyFish SSE streaming with real-time progress + live browser view

See [TECHNICAL_ARCHITECTURE.md](TECHNICAL_ARCHITECTURE.md) for the full system design.

## Submission

- [Business Case](BUSINESS_CASE.md)
- [Technical Architecture](TECHNICAL_ARCHITECTURE.md)
- [Demo Script](DEMO_SCRIPT.md)
- [Planning Package](PLANNING.md)

Built for the TinyFish challenge by [Matthew Rockwell](https://github.com/MatthewHRockwell).
