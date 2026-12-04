"""AI triage service: match a ticket to a runbook entry using a local Ollama model.

The model only proposes. Escalation rules are enforced here in code, and no
fix is ever executed: the result is saved for a human to review and approve.

Flow: (1) the first call proposes the closest runbook entry, or null if none is
about the ticket's main problem; (2) a second call checks that the entry is the
right one. The first call aims to find the match, the second to reject wrong ones:
an 8B model can't do both well in a single call (see eval_report_v2.json vs v3).
"""
import json
import logging
import re
from pathlib import Path
from typing import List, Literal, Optional, Tuple

import httpx
from pydantic import BaseModel, Field, ValidationError

BACKEND_DIR = Path(__file__).resolve().parent
RUNBOOK_PATH = BACKEND_DIR.parent / "data" / "runbook.md"
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.1:8b"
CONFIDENCE_THRESHOLD = 0.6
ESCALATION_MESSAGE = (
    "No runbook entry clearly matches this ticket. Escalate to L3: "
    "this needs a human expert to investigate."
)

# Raw model replies that fail validation go here, so prompt problems can be diagnosed.
log = logging.getLogger("triage")
if not log.handlers:
    _handler = logging.FileHandler(BACKEND_DIR / "triage_debug.log", encoding="utf-8")
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(_handler)
    log.setLevel(logging.INFO)
    log.propagate = False  # Keep debug output out of the API/console logs.

# Example reply shown to the model. Written without looking at any ticket, so the
# held-out test tickets can't leak into the prompt. There is deliberately no
# "no match" example: the model copied its wording onto real matches.
EXAMPLE_MATCH = '{"runbook_id": "RB-01", "level": "L1", "confidence": 0.9, "suggested_fix": "Open transaction SU01, enter the username and click Unlock. Ask the user to reset the password if it was forgotten. Approval is required before unlocking.", "matched_symptom": "my account is locked after too many wrong passwords", "out_of_scope_reason": null}'


class OllamaUnavailable(Exception):
    """Raised when the LLM can't be reached, so the API can return 503."""


class TriageReply(BaseModel):
    """The JSON shape we require from the model. Anything else counts as invalid."""

    runbook_id: Optional[str]
    # Optional: the model often sends null when nothing matches. For a match, the
    # level comes from the runbook entry anyway (see triage_ticket).
    level: Optional[Literal["L1", "L2", "L3"]] = None
    confidence: float = Field(ge=0, le=1)
    suggested_fix: str = ""
    matched_symptom: Optional[str] = None
    out_of_scope_reason: Optional[str] = None


class VerifyReply(BaseModel):
    answer: Literal["yes", "no"]
    reason: str = ""


class TriageResult(BaseModel):
    """What gets saved on the ticket after code-side rules are applied.

    The last three fields explain the decision; they're used by evaluate.py
    and are not stored in the database.
    """

    runbook_id: Optional[str]
    level: str
    confidence: float
    suggested_fix: str
    status: str
    matched_symptom: Optional[str] = None
    out_of_scope_reason: Optional[str] = None
    verifier_reason: Optional[str] = None


def load_runbook() -> str:
    return RUNBOOK_PATH.read_text()


def runbook_ids(runbook: str) -> set:
    # IDs come from headings like "## RB-01 User account locked".
    return set(re.findall(r"^##\s+(RB-\d+)", runbook, flags=re.MULTILINE))


def runbook_sections(runbook: str) -> dict:
    """Map each runbook ID to its full section text (heading through to the next heading)."""
    parts = re.split(r"^(?=##\s+RB-\d+)", runbook, flags=re.MULTILINE)
    sections = {}
    for part in parts:
        m = re.match(r"##\s+(RB-\d+)", part)
        if m:
            sections[m.group(1)] = part.strip()
    return sections


def runbook_level(section: str) -> Optional[str]:
    m = re.search(r"Level:\s*(L[123])", section)
    return m.group(1) if m else None


def build_system_prompt(runbook: str) -> str:
    return f"""You are an SAP L1/L2 support agent. Read the support ticket and the runbook below.

Pick the single best matching runbook ID from the runbook, or null if no entry clearly matches.
Never invent an ID: only use IDs that appear in the runbook.

Rules for deciding:
- Pick the entry whose problem is the ticket's main problem. Extra details, urgency or missing information do not change what the problem is.
- One shared keyword is not a match. If the ticket falls under an entry's "Does NOT cover" line, that entry does not match.
- Answer null if no entry is about the ticket's main problem.
- A separate reviewer will double-check your choice before anything happens.

Return JSON with exactly these keys:
- runbook_id: the matching runbook ID as a string, or null
- level: "L1", "L2" or "L3", or null if runbook_id is null
- confidence: a number from 0 to 1
- suggested_fix: 2-3 plain English sentences based only on the runbook entry ("" if runbook_id is null)
- matched_symptom: the phrase from the ticket that matches the entry's symptoms (null if runbook_id is null)
- out_of_scope_reason: one sentence on why no entry applies (null if runbook_id is set)

Example:
{EXAMPLE_MATCH}

RUNBOOK:
{runbook}"""


def ticket_text(title: str, description: str) -> str:
    # Only the title and description are sent: the model never sees expected_* fields.
    return f"Ticket title: {title}\nTicket description: {description}"


def call_ollama(messages: List[dict]) -> str:
    """Send one chat request and return the model's raw text reply."""
    payload = {
        "model": MODEL,
        "messages": messages,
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


def load_json(raw: str):
    """Parse JSON, tolerating extra text around the object (e.g. 'Here is the answer: {...}')."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start == -1 or end <= start:
            raise
        return json.loads(raw[start : end + 1])


def parse_reply(raw: str, valid_ids: set) -> Tuple[Optional[TriageReply], str]:
    """Return (reply, "") if valid, or (None, reason) so the retry can tell the model what was wrong."""
    try:
        reply = TriageReply.model_validate(load_json(raw))
    except json.JSONDecodeError:
        return None, "the reply was not valid JSON"
    except ValidationError as e:
        problems = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
        return None, problems
    if reply.runbook_id is not None:
        if reply.runbook_id not in valid_ids:
            return None, f"runbook_id {reply.runbook_id} does not exist in the runbook"
        if not (reply.matched_symptom or "").strip():
            # A match must be backed by evidence from the ticket.
            return None, "matched_symptom is required when runbook_id is set"
    return reply, ""


def verify_match(title: str, description: str, section: str) -> Tuple[bool, str]:
    """Second opinion on a proposed match. Anything other than a clear 'yes' counts as no.

    The guidance tells it to ignore side details: without it, the model rejected
    correct entries over things like urgency or extra context in the ticket.
    """
    messages = [
        {
            "role": "system",
            "content": (
                "You are a careful SAP support reviewer. You check whether a runbook entry "
                "is the right one for a support ticket. Reply in JSON with exactly these keys: "
                '"answer" ("yes" or "no") and "reason" (one line).'
            ),
        },
        {
            "role": "user",
            "content": (
                f"{ticket_text(title, description)}\n\nRUNBOOK ENTRY:\n{section}\n\n"
                "Is this runbook entry the right one for this ticket? Answer yes if the ticket's "
                "main problem is the problem this entry handles, even if the ticket adds extra "
                "details, urgency, or leaves information out. Answer no only if the main problem "
                "is a different one, for example one listed under \"Does NOT cover\". "
                "Answer yes or no with a one-line reason."
            ),
        },
    ]
    raw = call_ollama(messages)
    try:
        reply = VerifyReply.model_validate(load_json(raw))
    except (json.JSONDecodeError, ValidationError) as e:
        log.warning("verifier reply invalid | ticket=%r | error=%s | raw=%r", title, e, raw)
        return False, "Verifier reply was invalid, so the match was not confirmed."
    return reply.answer == "yes", reply.reason


def escalate(reply: TriageReply, verifier_reason: Optional[str] = None) -> TriageResult:
    return TriageResult(
        # Clear any guess: when nothing clearly matches we escalate, not guess.
        runbook_id=None,
        level="L3",
        confidence=reply.confidence,
        suggested_fix=ESCALATION_MESSAGE,
        status="escalated",
        matched_symptom=reply.matched_symptom,
        out_of_scope_reason=reply.out_of_scope_reason,
        verifier_reason=verifier_reason,
    )


def triage_ticket(title: str, description: str) -> TriageResult:
    runbook = load_runbook()
    valid_ids = runbook_ids(runbook)
    messages = [
        {"role": "system", "content": build_system_prompt(runbook)},
        {"role": "user", "content": ticket_text(title, description)},
    ]

    # Try twice. The retry shows the model its own bad reply and what was wrong:
    # at temperature 0, resending the identical request would return the identical reply.
    reply = None
    for attempt in (1, 2):
        raw = call_ollama(messages)
        reply, problem = parse_reply(raw, valid_ids)
        if reply is not None:
            break
        log.warning("triage reply invalid | ticket=%r | attempt=%d | error=%s | raw=%r",
                    title, attempt, problem, raw)
        messages = messages + [
            {"role": "assistant", "content": raw},
            {"role": "user", "content": f"Your reply was invalid: {problem}. "
                                        "Reply again with JSON in the required format."},
        ]
    if reply is None:
        # Still no usable answer: fall back to "no match", which escalates.
        return escalate(TriageReply(runbook_id=None, confidence=0.0))

    # Escalation rules live in code, not the prompt, so the model can't talk its way past them.
    if reply.runbook_id is None or reply.confidence < CONFIDENCE_THRESHOLD:
        return escalate(reply)

    section = runbook_sections(runbook)[reply.runbook_id]
    confirmed, verifier_reason = verify_match(title, description, section)
    if not confirmed:
        return escalate(reply, verifier_reason)

    return TriageResult(
        runbook_id=reply.runbook_id,
        # The runbook defines the level for each entry, so it wins over the model's guess.
        level=runbook_level(section) or reply.level or "L3",
        confidence=reply.confidence,
        suggested_fix=reply.suggested_fix,
        status="triaged",
        matched_symptom=reply.matched_symptom,
        verifier_reason=verifier_reason,
    )
