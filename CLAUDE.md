# CaseWatch: instructions for Claude Code

CaseWatch is an AI detention clock for families in Nigeria. It is being built at the Kwara AI Summit 2.0 Hackathon (18–19 December 2026). Read README.md for the full concept.

## Hackathon rules you must follow

- The prototype is built during the hackathon, task by task, as directed by Abdulsamad.
- Use test or sample data only. Never add real names, phone numbers or case details to code, tests, seed data, screenshots or commits.
- Credit every library and tool used. Do not copy code from elsewhere without noting its source and licence.
- Nothing harmful, misleading or unsafe: CaseWatch gives legal information, not legal advice.

## How to work

- Do one task at a time. Before writing code, state your plan in a few lines and wait for approval if the task is large.
- Keep changes small and focused on the task asked.
- Write or update tests for any logic you add, and run them. Report the exact test results.
- If something fails or you are unsure, say so plainly. Never claim something works without running it.
- After each task, commit with a clear message, e.g. `feat: rules engine for legal deadlines`.

## Logging (required after every task)

After each task, append an entry to BUILD_LOG.md using the template in that file:

- **Prompt:** the user's prompt, copied exactly.
- **What the agent produced:** files created or changed, in one or two lines.
- **How it was tested:** the commands you ran and their results.
- **Result:** worked / partly worked / failed.
- **What I changed myself:** leave this as `_[Abdulsamad to fill in]_`. Never fill it in yourself.

If you made a mistake during the task and fixed it, add it to the "Mistakes the agent made" table.

Also add a one-line entry to the Progress section at the end of BUILD_LOG.md: time, task, status.

## Technical rules

- Stack: Python, FastAPI, SQLite, Google Gemini API. Frontend: plain HTML/CSS/JS in `static/` (mobile-first) runs today. DECIDED: move the frontend to React (Vite) in `/frontend`, talking to the FastAPI backend. Not built yet; `static/` stays the running frontend until the React version replaces it. See BUILD_LOG.md, Decision: React frontend.
- Secrets go in `.env` only. Never commit `.env`; keep `.env.example` up to date.
- Legal deadlines live in `rules.json`, never hard-coded.
- The AI never calculates dates. All date maths is in `app/rules.py`, which must be fully tested.
- The AI may only quote law from the texts in `/laws`, and must name the section it used.
- Replace names with case codes before any text is sent to Gemini (`app/privacy.py`).
- Every AI answer shown to users includes: "This is guidance, not legal advice."
- The app must still run without a Gemini key, using clearly labelled sample responses, so the demo never breaks.
