"""TinyFish Web Agent API client.

Uses the SSE streaming endpoint for real-time progress and results.
Endpoint: POST https://agent.tinyfish.ai/v1/automation/run-sse
Auth: X-API-Key header
"""

import json
import os
import re
from typing import Any

import httpx

TINYFISH_API_URL = "https://agent.tinyfish.ai/v1"
TINYFISH_API_KEY = os.getenv("TINYFISH_API_KEY", "")

TIMEOUT = 300  # max seconds — agent navigation can take 2-3 minutes per source


async def submit_task(
    goal: str, url: str, on_progress: Any = None,
) -> dict[str, Any]:
    """Submit a task via SSE and collect the final result.

    Args:
        goal: Natural-language goal for the agent.
        url: Starting URL for the agent to navigate.
        on_progress: Optional callback(event_type, data) for live updates.

    Returns:
        Dict with 'status', 'result', 'streaming_url', 'progress', and optionally 'error'.
    """
    headers = {
        "X-API-Key": TINYFISH_API_KEY,
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    }

    payload = {
        "url": url,
        "goal": goal,
    }

    result: dict[str, Any] = {
        "status": "unknown", "result": None, "error": None,
        "run_id": None, "streaming_url": None, "progress": [],
    }

    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            async with client.stream(
                "POST",
                f"{TINYFISH_API_URL}/automation/run-sse",
                headers=headers,
                json=payload,
            ) as response:
                if response.status_code != 200:
                    body = await response.aread()
                    return {
                        "status": "failed",
                        "error": f"HTTP {response.status_code}: {body.decode()[:500]}",
                        "result": None,
                    }

                # Parse SSE events
                buffer = ""
                async for chunk in response.aiter_text():
                    buffer += chunk
                    while "\n\n" in buffer:
                        event_text, buffer = buffer.split("\n\n", 1)
                        event = _parse_sse_event(event_text)
                        if not event:
                            continue

                        event_type = event.get("type", "")
                        data = event.get("data", {})

                        if event_type == "STARTED":
                            result["run_id"] = data.get("run_id")

                        elif event_type == "STREAMING_URL":
                            result["streaming_url"] = data.get("streaming_url")
                            if on_progress:
                                on_progress("streaming_url", result["streaming_url"])

                        elif event_type == "PROGRESS":
                            purpose = data.get("purpose", "")
                            if purpose:
                                result["progress"].append(purpose)
                            if on_progress:
                                on_progress("progress", purpose)

                        elif event_type == "COMPLETE":
                            result["status"] = data.get("status", "completed").lower()
                            result["result"] = data.get("result")
                            result["error"] = data.get("error")
                            return result

    except httpx.TimeoutException:
        result["status"] = "timeout"
        result["error"] = f"Request timed out after {TIMEOUT}s"
    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)

    return result


def _parse_sse_event(text: str) -> dict | None:
    """Parse a single SSE event block into type + data."""
    event_type = None
    data_lines = []

    for line in text.strip().split("\n"):
        if line.startswith("event:"):
            event_type = line[6:].strip()
        elif line.startswith("data:"):
            data_lines.append(line[5:].strip())

    if not data_lines:
        return None

    data_str = "\n".join(data_lines)
    try:
        data = json.loads(data_str)
    except json.JSONDecodeError:
        data = {"raw": data_str}

    return {"type": event_type or data.get("type", ""), "data": data}


def parse_opportunities(raw_output: Any) -> list[dict]:
    """Extract opportunity dicts from TinyFish output.

    The agent may return JSON array, JSON in markdown, or plain text.
    """
    if not raw_output:
        return []

    if isinstance(raw_output, list):
        return [item for item in raw_output if isinstance(item, dict)]

    if isinstance(raw_output, dict):
        # Check known keys first
        for key in ("results", "opportunities", "data", "items", "output", "result",
                     "search_results", "grants", "solicitations", "topics"):
            if key in raw_output and isinstance(raw_output[key], list):
                return [item for item in raw_output[key] if isinstance(item, dict)]
            # If value is a string, recursively parse it (handles markdown/JSON strings)
            if key in raw_output and isinstance(raw_output[key], str):
                nested = parse_opportunities(raw_output[key])
                if nested:
                    return nested
        # If dict itself looks like an opportunity
        if "title" in raw_output:
            return [raw_output]
        # Fallback: find any list-of-dicts value in the dict
        for val in raw_output.values():
            if isinstance(val, list) and val and isinstance(val[0], dict):
                return [item for item in val if isinstance(item, dict)]
        # Fallback: try string values
        for val in raw_output.values():
            if isinstance(val, str) and len(val) > 20:
                nested = parse_opportunities(val)
                if nested:
                    return nested
        return []

    text = str(raw_output)

    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
        if isinstance(parsed, dict):
            return parse_opportunities(parsed)
    except json.JSONDecodeError:
        pass

    json_blocks = re.findall(r"```(?:json)?\s*\n?([\s\S]*?)\n?```", text)
    for block in json_blocks:
        try:
            parsed = json.loads(block.strip())
            if isinstance(parsed, list):
                return [item for item in parsed if isinstance(item, dict)]
        except json.JSONDecodeError:
            continue

    bracket_match = re.search(r"\[[\s\S]*\]", text)
    if bracket_match:
        try:
            parsed = json.loads(bracket_match.group())
            if isinstance(parsed, list):
                return [item for item in parsed if isinstance(item, dict)]
        except json.JSONDecodeError:
            pass

    return []
