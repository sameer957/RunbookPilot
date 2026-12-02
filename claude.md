# Project: SAP Support Ticket Triage Agent
Demo for a Forward Deployed Engineer job application at Dodge AI.
It simulates an AI agent that triages SAP support tickets (L1/L2/L3), proposes fixes from a runbook, and needs human approval before any action.

## Stack
- backend/: Python 3, FastAPI, SQLite, Ollama locally installed as the LLM
- frontend/: React + TypeScript + Vite
- data/: runbook.md (fix guide), tickets.json (50 fake tickets, 2 customers)

## Rules
- Keep code simple and readable, with short comments explaining why.
- Never auto-execute a fix. Every action needs human approval.
- If no runbook matches, the agent must say "escalate to L3" and not guess.
- Each customer's data stays separate (multi-tenant).