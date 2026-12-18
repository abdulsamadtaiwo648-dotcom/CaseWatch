# CaseWatch

**A detention clock that tells families when the law is broken.**

CaseWatch helps anyone whose relative, friend or client has been arrested in Nigeria. You tell it what you know, or upload the papers you have. It builds a legal timeline, watches the deadlines the law sets, explains in plain language what the law says when one is missed, and drafts the right request for help.

> Built at the Kwara AI Summit 2.0 Hackathon (18–19 December 2026), Govern track: AI for Public Services.

---

## The problem

- About 52,000 of Nigeria's roughly 81,000 inmates (64%) are awaiting trial (Nigerian Correctional Service, February 2026).
- Many families don't know where an arrested relative is held, what their rights are, or when the law is being broken.
- People with no family are the most at risk. Nobody follows up on their case, and some wait years without seeing a court.

Nigeria already has strong laws: the Constitution, the Administration of Criminal Justice Act 2015 (ACJA) and Kwara State's Administration of Criminal Justice Law 2018 (ACJL). The problem is that nobody applies them to each person's case in time.

## What CaseWatch does

1. **Start a case.** A helper describes what happened in their own words, in English or Pidgin, or uploads a document (police bail form, remand order, charge sheet). The AI extracts the key facts: arrest date, place held, charge and court dates. The helper checks and confirms them.
2. **The clock.** CaseWatch builds a timeline of legal deadlines and shows each one as **met**, **due soon** or **passed**.
3. **What the law says.** For each deadline, the AI explains the rule in plain language and quotes the exact section it relies on.
4. **Take action.** When a deadline passes, the AI drafts the right request (to legal aid, the court or a human rights body) with the facts and law filled in. The helper reviews it, sends it and keeps a reference to follow up.

### Who can open a case

Anyone acting for the person who was arrested:

- Family, friends, neighbours or employers
- Law clinic students and Legal Aid lawyers visiting custodial centres
- NGO paralegals
- The person themselves, after release

Lawyers and law clinics can track many cases at once, sorted by how long ago a deadline was broken.

## How the AI is used

| Task | Done by | Why |
| --- | --- | --- |
| Reading a free-text story or an uploaded document into case facts | AI (Gemini) | Stories and papers are messy and unstructured |
| Calculating deadlines and their status | Code (rules engine) | Dates must be exact; the AI never does date maths |
| Explaining a rule in plain language with its section | AI, using only the loaded law texts | The law is hard to read; answers must cite their source |
| Drafting a request for help | AI | Each situation needs a different request |
| Choosing which office to send it to | AI, from a fixed list of offices | Routing depends on the situation |
| Sending anything | The helper | A person always reviews and decides |

The AI never makes legal decisions. Every explanation shows the law section it used and is labelled **guidance, not legal advice**.

## Legal rules

Deadlines live in `rules.json`, not in code, so a lawyer can check and update them without touching the app.

Example rules (to be confirmed with a qualified lawyer before any real use):

| Rule | Source | Meaning |
| --- | --- | --- |
| Court appearance after arrest | Constitution 1999, s.35(4)–(5) | A person arrested must be brought before a court within a reasonable time, as the section defines it |
| Remand order limit | ACJA 2015, s.296 | A remand order lasts at most 14 days unless the court is asked to extend it |
| Kwara equivalents | Kwara ACJL 2018 | Loaded from the state law text |

Law texts used by the AI are stored in `/laws` as plain text, with their sources listed in `laws/SOURCES.md`.

## Privacy and responsible use

- **No government data.** CaseWatch holds only public law texts and the information a helper chooses to enter.
- **Consent.** A helper confirms they are acting with the person's agreement, or as their lawyer.
- **Names stay out of the AI.** Names are replaced with case codes before any text is sent to the AI.
- **Sample data only.** This prototype and its demo use made-up people and cases.
- **Human in control.** The AI drafts; the helper decides and sends.
- **Data protection.** Designed with the Nigeria Data Protection Act 2023 in mind.
- **Not a lawyer.** CaseWatch gives guidance and points people to free legal aid. It does not replace legal advice.

## Tech stack

- **Backend:** Python, FastAPI
- **Database:** SQLite
- **AI:** Google Gemini API (text and document reading)
- **Frontend:** React 19 with TypeScript and Vite 8, in `/frontend`. Styled with Tailwind CSS 4 (the design's own classes). Mobile-first, tested at 360px. Calls the FastAPI backend through `src/api.js`. The older plain HTML page in `static/` is still what FastAPI serves until the React build is switched on.
- **Libraries:** React and React DOM (MIT), Vite (MIT), @vitejs/plugin-react (MIT), Vitest (MIT), Tailwind CSS (MIT), TypeScript (Apache-2.0). Inter font by Rasmus Andersson (SIL Open Font License 1.1). Screen design: the CaseWatch Figma Make file.

## Project structure

```
casewatch/
├── app/
│   ├── main.py          # FastAPI app and routes
│   ├── models.py        # Case and Deadline models
│   ├── rules.py         # Rules engine: deadlines and status
│   ├── ai.py            # Gemini calls: extract, explain, draft, route
│   └── privacy.py       # Name-to-code replacement
├── laws/                # Law texts the AI may quote
│   └── SOURCES.md
├── rules.json           # Legal deadlines
├── static/              # Frontend that runs today (plain HTML/CSS/JS)
├── frontend/            # React (Vite) frontend: src/api.js, src/screens/, src/status.js
├── data/sample_cases.json
├── tests/
├── BUILD_LOG.md         # How the AI agent was directed and checked
├── .env.example
└── README.md
```

## Getting started

```bash
git clone https://github.com/<your-username>/casewatch.git
cd casewatch
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then add your GEMINI_API_KEY
python -m app.seed               # loads the sample cases
uvicorn app.main:app --reload
```

Open http://localhost:8000.

### Environment variables

| Name | Purpose |
| --- | --- |
| `GEMINI_API_KEY` | Key from Google AI Studio |
| `GEMINI_MODEL` | Model ID, copied from AI Studio |

## API

| Method | Endpoint | What it does |
| --- | --- | --- |
| `POST` | `/cases` | Create a case from confirmed facts |
| `POST` | `/cases/extract` | Turn a story or uploaded document into case facts |
| `GET` | `/cases/{id}/clock` | Deadlines with dates and status |
| `GET` | `/cases/{id}/deadlines/{rule}/explain` | Plain-language explanation with the law section |
| `POST` | `/cases/{id}/actions/draft` | Draft a request for the deadline that passed |
| `GET` | `/cases` | A helper's cases, sorted by urgency |

## Running tests

```bash
pytest
```

The rules engine is fully tested, because deadlines must be exact.

## Built with an AI agent

This prototype was built during the hackathon with an AI coding agent. `BUILD_LOG.md` records each task: the prompt given, what the agent produced, how it was tested and what was changed by hand.

- **AI agent used:** Claude Code (Anthropic)
- **Other AI tools:** Google Gemini API (inside the app); _[any planning tools used]_

## Roadmap

- Load the full Kwara ACJL and Penal Code texts, checked by a lawyer
- WhatsApp access for helpers without a smartphone app
- Partnership with law clinics and the Legal Aid Council for custodial centre visits
- Optional connections for agencies that choose to reply to requests through CaseWatch

## Disclaimer

CaseWatch provides general legal information, not legal advice. For advice on a specific case, contact a qualified lawyer or the Legal Aid Council of Nigeria.

## Author

Abdulsamad Taiwo — former Nigerian Correctional Service officer and software developer.

## License

MIT
