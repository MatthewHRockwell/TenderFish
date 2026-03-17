"""Goal construction for each target source.

Each function builds a natural-language goal string that tells the
TinyFish agent exactly what to do on a specific procurement portal.
"""


def build_sam_gov_goal(
    keywords: list[str],
    geography: str = "",
    sectors: list[str] | None = None,
    max_results: int = 15,
) -> tuple[str, str]:
    """Build goal for SAM.gov contract opportunities.

    Returns (goal_text, start_url).
    """
    keyword_str = ", ".join(keywords) if keywords else "technology services"
    geo_filter = f" Filter results to geography: {geography}." if geography else ""
    sector_hint = f" Focus on sectors: {', '.join(sectors)}." if sectors else ""

    goal = f"""Go to SAM.gov and search for active contract opportunities.

Search for: {keyword_str}
{geo_filter}{sector_hint}

Navigate the search results. For each opportunity on the first 2-3 pages of results (up to {max_results} opportunities), extract:
- title: the opportunity title
- solicitation_number: the solicitation/notice ID
- issuing_organization: the agency or department
- deadline: the response deadline date
- posted_date: when it was posted
- type: the notice type (solicitation, presolicitation, etc.)
- set_aside: any set-aside codes (8(a), HUBZone, SDVOSB, etc.)
- naics: NAICS code if shown
- url: the link to the full opportunity
- summary: a 1-2 sentence description of what's being procured

Return the results as a JSON array of objects.
If you encounter a CAPTCHA or are blocked, return whatever results you have so far.
If search returns no results, return an empty array with a note explaining why."""

    url = "https://sam.gov/search/?index=opp&sort=-modifiedDate&sfm%5Bstatus%5D%5Bis_active%5D=true"
    return goal, url


def build_grants_gov_goal(
    keywords: list[str],
    geography: str = "",
    sectors: list[str] | None = None,
    max_results: int = 15,
) -> tuple[str, str]:
    """Build goal for Grants.gov federal grants."""
    keyword_str = ", ".join(keywords) if keywords else "technology innovation"

    goal = f"""Go to Grants.gov and search for open grant opportunities.

Search for: {keyword_str}

Look at the search results. For each grant on the first 2-3 pages (up to {max_results} grants), extract:
- title: the grant opportunity title
- opportunity_number: the funding opportunity number
- issuing_organization: the federal agency
- deadline: the application deadline (close date)
- posted_date: when it was posted
- award_ceiling: maximum award amount if shown
- award_floor: minimum award amount if shown
- category: the funding category
- eligibility: who is eligible to apply
- url: link to the grant detail page
- summary: 1-2 sentence description

Return results as a JSON array.
If blocked or no results found, return partial data with an explanation."""

    url = "https://www.grants.gov/search-grants"
    return goal, url


def build_sbir_gov_goal(
    keywords: list[str],
    sectors: list[str] | None = None,
    max_results: int = 15,
) -> tuple[str, str]:
    """Build goal for SBIR.gov solicitations."""
    keyword_str = ", ".join(keywords) if keywords else "software technology"

    goal = f"""Go to SBIR.gov and search for current open SBIR/STTR solicitation topics.

Search for topics related to: {keyword_str}

For each topic found (up to {max_results}), extract:
- title: the topic title
- topic_number: the topic number/ID
- issuing_organization: the sponsoring agency (DoD, NSF, NASA, etc.)
- program: SBIR or STTR
- phase: Phase I, Phase II, etc.
- deadline: the proposal deadline
- url: link to the topic detail
- description: 1-2 sentence summary of what's being sought
- award_amount: typical award amount if shown

Return results as a JSON array.
If no current open topics match, return an empty array."""

    url = "https://www.sbir.gov/sbirsearch/topic/current"
    return goal, url


SOURCE_GOAL_BUILDERS = {
    "sam_gov": build_sam_gov_goal,
    "grants_gov": build_grants_gov_goal,
    "sbir_gov": build_sbir_gov_goal,
}
