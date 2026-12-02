"""AI triage service: match a ticket to a runbook entry using a local Ollama model.

The model only proposes. Escalation rules are enforced here in code, and no
fix is ever executed: the result is saved for a human to review and approve.
"""
import json
import re
from pathlib import Path
from typing import Literal, Optional

import httpx
from pydantic import BaseModel, Field, ValidationError

RUNBOOK_PATH = Path(__file__).resolve().parent.parent / "data" / "runbook.md"
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.1:8b"
CONFIDENCE_THRESHOLD = 0.6
ESCALATION_MESSAGE = (
    "No runbook entry clearly matches this ticket. Escalate to L3: "
    "this needs a human expert to investigate."
)


class OllamaUnavailable(Exception):
    """Raised when the LLM can't be reached, so the API can return 503."""


class TriageReply(BaseModel):
    """The JSON shape we require from the model. Anything else counts as invalid."""

    runbook_id: Optional[str]
    level: Literal["L1", "L2", "L3"]
    confidence: float = Field(ge=0, le=1)
    suggested_fix: str


class TriageResult(BaseModel):
    """What gets saved on the ticket after code-side rules are applied."""

    runbook_id: Optional[str]
    level: str
    confidence: float
    suggested_fix: str
    status: str


def load_runbook() -> str:
    return RUNBOOK_PATH.read_text()


def runbook_ids(runbook: str) -> set:
    # IDs come from headings like "## RB-01 User account locked".
    return set(re.findall(r"^##\s+(RB-\d+)", runbook, flags=re.MULTILINE))


def build_system_prompt(runbook: str) -> str:
    return f"""You are an SAP L1/L2 support agent. Read the support ticket and the runbook below.

Pick the single best matching runbook ID from the runbook, or null if no entry clearly matches.
Never invent an ID: only use IDs that appear in the runbook.

Return JSON with exactly these keys:
- runbook_id: the matching runbook ID as a string, or null
- level: "L1", "L2" or "L3"
- confidence: a number from 0 to 1
- suggested_fix: 2-3 plain English sentences based only on the runbook

Example:
{{"runbook_id": "RB-01", "level": "L1", "confidence": 0.9, "suggested_fix": "Open SU01 and unlock the user. Ask the user to reset their password if they forgot it."}}

RUNBOOK:
{runbook}"""


def call_ollama(system_prompt: str, title: str, description: str) -> str:
    """Send one chat request and return the model's raw text reply."""
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            # Only the title and description are sent: the model never sees expected_* fields.
            {"role": "user", "content": f"Ticket title: {title}\nTicket description: {description}"},
        ],
        "format": "json",
        "stream": False,
        "options": {"temperature": 0},  # Same ticket in, same answer out.
    }
    try:
        # Long timeout: a local 8B model can take a while on the first (cold) call.
        response = httpx.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
    except httpx.ConnectError as e:
        raise OllamaUnavailable(f"Cannot reach Ollama at {OLLAMA_URL}. Is it running?") from e
    except httpx.TimeoutException as e:
        raise OllamaUnavailable("Ollama did not respond in time.") from e
    except httpx.HTTPStatusError as e:
        # For example, a 404 here usually means the model has not been pulled.
        raise OllamaUnavailable(
            f"Ollama returned HTTP {e.response.status_code}: {e.response.text[:200]}"
        ) from e
    return response.json()["message"]["content"]


def parse_reply(raw: str, valid_ids: set) -> Optional[TriageReply]:
    """Return a validated reply, or None if the JSON is bad or the ID is made up."""
    try:
        reply = TriageReply.model_validate(json.loads(raw))
    except (json.JSONDecodeError, ValidationError):
        return None
    if reply.runbook_id is not None and reply.runbook_id not in valid_ids:
        return None  # Hallucinated ID: treat like invalid output.
    return reply


def triage_ticket(title: str, description: str) -> TriageResult:
    runbook = load_runbook()
    valid_ids = runbook_ids(runbook)
    system_prompt = build_system_prompt(runbook)

    # Try twice: small models sometimes produce bad JSON or a made-up ID once.
    reply = None
    for _ in range(2):
        reply = parse_reply(call_ollama(system_prompt, title, description), valid_ids)
        if reply is not None:
            break
    if reply is None:
        # Still no usable answer: fall back to "no match", which escalates below.
        reply = TriageReply(runbook_id=None, level="L3", confidence=0.0, suggested_fix="")

    # Escalation rule lives in code, not the prompt, so the model can't talk its way past it.
    if reply.runbook_id is None or reply.confidence < CONFIDENCE_THRESHOLD:
        return TriageResult(
            # Clear any low-confidence guess: when nothing clearly matches we escalate, not guess.
            runbook_id=None,
            level="L3",
            confidence=reply.confidence,
            suggested_fix=ESCALATION_MESSAGE,
            status="escalated",
        )
    return TriageResult(
        runbook_id=reply.runbook_id,
        level=reply.level,
        confidence=reply.confidence,
        suggested_fix=reply.suggested_fix,
        status="triaged",
    )
