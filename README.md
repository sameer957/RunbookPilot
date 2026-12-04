# RunbookPilot

Human-in-the-loop AI triage for SAP support tickets.

A local LLM reads each support ticket and maps it to an entry in a runbook (a guide of known problems and fixes), or escalates it to L3 when nothing fits. A support engineer approves, rejects or takes over every proposal. **No fix is ever executed automatically.** Every decision, by the AI or a person, is written to an audit log.

## How it works

1. **Picker:** the first LLM call sees the ticket and the whole runbook, and proposes the closest entry (or none).
2. **Reviewer:** a second LLM call sees only that one entry and checks whether it is really the right one.
3. **Rules in code:** no match, confidence below 0.6, or no clear "yes" from the reviewer means escalate to L3. The level (L1/L2) comes from the runbook entry, not from the model.
4. **Human decision:** a person approves (`triaged → resolved`), rejects with the correct answer (`triaged → rejected`, saved as feedback), or takes over (`escalated → with_l3`). Invalid status changes return 409.

## Stack

- **Backend:** Python, FastAPI, SQLAlchemy, SQLite
- **LLM:** llama3.1:8b, run locally with [Ollama](https://ollama.com). No ticket data leaves the machine.
- **Frontend:** React, TypeScript, Vite, react-router, Tailwind
- **Data:** `data/runbook.md` (10 entries) and `data/tickets.json` (70 synthetic tickets for two customers, with an answer key used only for evaluation)

## Evaluation

`backend/evaluate.py` runs every ticket through the triage agent and compares the result with the answer key. There are 50 tickets with a runbook entry and 20 that should escalate. T-1056 to T-1070 were held out: they were not used while tuning the prompts.

| Version | Normal accuracy | Escalation recall | False matches |
|---|---|---|---|
| baseline2 (single call) | 94% (47/50) | 70% (14/20) | 6 of 20 |
| v2 (stricter prompt + reviewer) | 2% (1/50) | 100% (20/20) | 0 of 20 |
| v3 (current) | 94% (47/50) | 100% (20/20) | 0 of 20 |

What went wrong in v2:
- The picker copied the wording of a "no match" example onto real matches.
- The reviewer was asked whether an entry "fully resolves" a ticket, which no runbook entry does.

v3 removed the example and asked the reviewer whether the entry is the right one, ignoring extra details. The three tickets v3 still misses are escalated, not given a wrong fix. The full reports are in `data/eval_report_*.json`.

Limits: the data is small and synthetic, and the held-out set contains only tickets that should escalate.

## Run it

Needs Python 3.9+, Node 20+ and Ollama.

```bash
# 1. Model
ollama pull llama3.1:8b

# 2. Backend
cd backend
python3 -m venv venv && venv/bin/pip install -r requirements.txt
venv/bin/python load_tickets.py          # load tickets into SQLite
venv/bin/python -u triage_all.py         # optional: triage every new ticket (~25 s per ticket)
venv/bin/uvicorn main:app --reload       # API on http://localhost:8000 (docs at /docs)

# 3. Frontend (second terminal)
cd frontend
cp .env.example .env
npm install && npm run dev               # http://localhost:5173
```

Other scripts in `backend/`:
- `evaluate.py --label NAME` scores the agent and writes `data/eval_report_NAME.json`.
- `reset_tickets.py [IDs] [--yes]` puts tickets back to `new`. Each reset is recorded in the audit log.

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/tickets?customer=&status=` | List tickets |
| GET | `/tickets/{id}` | One ticket |
| POST | `/tickets/{id}/triage` | Run AI triage (proposal only) |
| POST | `/tickets/{id}/approve` | Record approval: `triaged → resolved` |
| POST | `/tickets/{id}/reject` | `{correct_runbook_id, note}`: `triaged → rejected` |
| POST | `/tickets/{id}/escalate` | L3 takes over: `escalated → with_l3` |
| GET | `/runbooks` | Runbook entries (id, title, module, level) |
| GET | `/audit?ticket_id=&limit=` | Audit log, newest first |
| GET | `/stats` | Counts, auto-triage and escalation %, approval rate, estimated hours saved |

## Not in scope

- No connection to a real SAP system. Fixes are text for an engineer to follow.
- No fine-tuning. The runbook is passed to the model in the prompt.
- No authentication. Customer is a filter, not real tenant isolation.
