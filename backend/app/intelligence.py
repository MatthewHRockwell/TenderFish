"""Intelligence layer — scoring, summarization, blockers, and recommendations."""

from datetime import datetime


def score_opportunity(
    opp: dict,
    keywords: list[str],
    sectors: list[str],
    capabilities: str = "",
    certifications: str = "",
) -> tuple[float, str]:
    """Score an opportunity against the company profile.

    Returns (score 0-1, human-readable match reason).
    """
    text = f"{opp.get('title', '')} {opp.get('summary', '')} {opp.get('eligibility', '')} {opp.get('issuing_organization', '')}".lower()

    # Keyword matching (partial match counts too)
    keyword_hits = []
    for kw in keywords:
        if kw.lower() in text:
            keyword_hits.append(kw)

    # Sector matching
    sector_hits = []
    for s in sectors:
        if s.lower() in text:
            sector_hits.append(s)

    # Capability matching
    cap_hits = 0
    if capabilities:
        for cap in capabilities.lower().split(","):
            cap = cap.strip()
            if cap and cap in text:
                cap_hits += 1

    # Deadline proximity bonus (sooner = more urgent = higher score)
    deadline_bonus = 0
    deadline_str = opp.get("deadline", "")
    if deadline_str:
        try:
            # Try common date formats
            for fmt in ["%B %d, %Y", "%b %d, %Y", "%Y-%m-%d", "%m/%d/%Y"]:
                try:
                    dl = datetime.strptime(deadline_str.split(" at ")[0].strip(), fmt)
                    days_until = (dl - datetime.now()).days
                    if 7 <= days_until <= 60:
                        deadline_bonus = 0.1  # sweet spot
                    elif days_until > 60:
                        deadline_bonus = 0.05
                    break
                except ValueError:
                    continue
        except Exception:
            pass

    # Calculate composite score
    total_possible = max(len(keywords) + len(sectors), 1)
    raw_score = (len(keyword_hits) + len(sector_hits) * 1.5 + cap_hits * 0.5 + deadline_bonus) / total_possible
    score = min(round(raw_score, 2), 1.0)

    # Build reason string
    reasons = []
    if keyword_hits:
        reasons.append(f"Keywords: {', '.join(keyword_hits[:3])}")
    if sector_hits:
        reasons.append(f"Sectors: {', '.join(sector_hits[:2])}")
    if cap_hits:
        reasons.append(f"{cap_hits} capability match{'es' if cap_hits > 1 else ''}")
    if deadline_bonus:
        reasons.append("Active deadline")

    reason = " | ".join(reasons) if reasons else "General relevance"
    return score, reason


def detect_blockers(opp: dict, certifications: str = "") -> list[str]:
    """Identify potential blockers for pursuing this opportunity."""
    blockers = []
    text = f"{opp.get('title', '')} {opp.get('summary', '')} {opp.get('eligibility', '')}".lower()

    # Certification requirements
    cert_keywords = {
        "secret clearance": "Requires security clearance",
        "top secret": "Requires TS/SCI clearance",
        "iso 9001": "Requires ISO 9001 certification",
        "cmmc": "Requires CMMC certification",
        "fedramp": "Requires FedRAMP authorization",
        "8(a)": "Set-aside for 8(a) firms",
        "hubzone": "Set-aside for HUBZone firms",
        "sdvosb": "Set-aside for Service-Disabled Veteran-Owned Small Business",
        "wosb": "Set-aside for Women-Owned Small Business",
    }

    for keyword, blocker in cert_keywords.items():
        if keyword in text:
            if certifications and keyword in certifications.lower():
                continue  # We have this cert
            blockers.append(blocker)

    # Login/auth requirements
    if opp.get("login_required"):
        blockers.append("Requires portal registration/login to view full details")

    # Deadline proximity warning
    deadline_str = opp.get("deadline", "")
    if deadline_str:
        try:
            for fmt in ["%B %d, %Y", "%b %d, %Y", "%Y-%m-%d"]:
                try:
                    dl = datetime.strptime(deadline_str.split(" at ")[0].strip(), fmt)
                    days = (dl - datetime.now()).days
                    if days < 7:
                        blockers.append(f"Deadline in {days} days — tight turnaround")
                    break
                except ValueError:
                    continue
        except Exception:
            pass

    return blockers


def recommend_action(opp: dict, match_score: float, blockers: list[str]) -> str:
    """Generate a recommended next action."""
    if match_score >= 0.6 and len(blockers) == 0:
        return "Strong match. Review full solicitation, prepare capability statement, and begin proposal draft."
    elif match_score >= 0.6 and blockers:
        return f"Good match but has blockers ({len(blockers)}). Review blockers first, then decide on bid/no-bid."
    elif match_score >= 0.3:
        return "Moderate match. Review solicitation to assess fit. May be worth a capability statement submission."
    elif match_score > 0:
        return "Weak match. Monitor for future iterations. Consider teaming arrangement if interested."
    else:
        return "Low relevance. Skip unless related to a strategic priority."
