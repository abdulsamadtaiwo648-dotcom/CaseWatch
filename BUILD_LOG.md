# CaseWatch build log

How I directed, checked and tested the AI agent that helped build CaseWatch at the Kwara AI Summit 2.0 Hackathon (18–19 December 2026).

## Tools

| Tool | What I used it for |
| --- | --- |
| Claude Code (Anthropic) | AI coding agent: writing and testing code, directed task by task |
| Google Gemini API | The AI features inside the app |
| _[Planning tools, if any]_ | _[e.g. planning the concept and pitch]_ |

## How I worked with the agent

1. I split the project into small tasks and gave the agent one at a time.
2. For each task, I said what to build, which files to touch and how it would be tested.
3. I ran the code and tests myself before accepting anything.
4. When something was wrong, I either asked the agent to fix it with a clear explanation or fixed it by hand.
5. I checked every legal rule against the law text myself. The agent was never trusted on the law.

---

## Tasks

Copy this block for each task.

### Task _[number]_: _[short title]_

**Time:** _[e.g. Fri 13:10]_

**Prompt I gave the agent:**

```
[paste the exact prompt]
```

**What the agent produced:** _[one or two lines, e.g. "models.py with a Case model and a seed script"]_

**How I tested it:** _[e.g. ran pytest; tried 3 sample stories; checked the dates by hand]_

**Result:** _[worked / partly worked / failed]_

**What I changed myself:** _[what you fixed or rewrote by hand, and why. Write "nothing" if nothing]_

**Screenshot:** _[file name in /docs/screenshots, if any]_

---

### Task 1: Project skeleton from the README layout

**Time:** Fri 12:01 UTC

**Prompt I gave the agent:**

```
Read CLAUDE.md and README.md. Set up the project structure from the README, with requirements.txt, .gitignore and .env.example. Don't build features yet.
```

**What the agent produced:** `requirements.txt`, `.gitignore`, `.env.example`, `app/` stubs (`main.py` with an empty FastAPI app, plus `models.py`, `rules.py`, `ai.py`, `privacy.py` as docstring-only files), empty `rules.json` and `data/sample_cases.json`, `laws/SOURCES.md` listing the three sources as not yet added, `tests/__init__.py`, `static/.gitkeep`. Commit `f08e497`.

**How I tested it:** Created a venv and ran `pip install -r requirements.txt` (exit 0). Ran `python -c "from app.main import app"` (printed `app ok CaseWatch`). Ran `pytest` (no tests collected). Parsed `rules.json` and `data/sample_cases.json` with `json.load` (ok).

**Result:** worked

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 2: Rules engine for legal deadlines

**Time:** Fri 12:02 UTC

**Prompt I gave the agent:**

```
Build the rules engine in app/rules.py that reads rules.json and returns each deadline's date and status (met, met late, due soon, upcoming, passed). Add rules for Constitution s.35 and ACJA s.296, marked unverified. Write pytest tests with fixed dates and run them.
```

**What the agent produced:** `app/rules.py` (loads `rules.json`, adds calendar months with month-end clamping, returns a `DeadlineResult` per applicable rule with date, status, days left and `verified` flag; takes `today` as a parameter). `rules.json` with three rules, all `verified: false`: Constitution s.35(4)(a) (2 months, custody), s.35(4)(b) (3 months, bail), ACJA s.296 (14 days from remand order). Added a sixth status, `unknown`, for when the anchor date is missing. `tests/test_rules.py` with 24 tests.

**How I tested it:** `.venv/bin/python -m pytest -v`. First run: 12 failed, 12 passed. After the fix below: **24 passed in 0.04s**.

**Result:** worked

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 3: SQLite Case model and sample seed

**Time:** Fri 12:12 UTC

**Prompt I gave the agent:**

```
Add the SQLite Case model and seed 3 made-up sample cases from data/sample_cases.json.
```

**What the agent produced:** `app/models.py` (`Case` dataclass with `facts()` matching the rules engine field names; `cases` table with a `custody_status` check constraint; insert, get and list functions using stdlib `sqlite3`; insert ignores duplicate case codes). `app/seed.py` (loads `data/sample_cases.json` and inserts into `data/casewatch.db`; run as `python -m app.seed`). `data/sample_cases.json` with 3 made-up cases coded SAMPLE-001 to SAMPLE-003 (two custody, one bail; no names). `tests/test_models.py` with 8 tests.

**How I tested it:** `.venv/bin/python -m pytest -v`: **32 passed in 0.08s** (8 new, 24 from the rules engine). `.venv/bin/python -m app.seed` twice: first run "Seeded 3 sample case(s)", second run "Seeded 0 sample case(s)". Listed the stored cases from the real database: SAMPLE-001, SAMPLE-002, SAMPLE-003.

**Result:** worked

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 4: Add ACJA 2015 text to /laws and check the s.296 rule

**Time:** Fri 12:19 UTC

**Prompt I gave the agent:**

```
@"/root/.claude/uploads/d9416b78-8a18-54c4-b6be-398af0c5723e/ddd1aae5-acja-2015-full-ocr.txt" @"/root/.claude/uploads/d9416b78-8a18-54c4-b6be-398af0c5723e/da423724-acja-2015-key-sections.md"
```

**What the agent produced:** `laws/acja-2015-ocr.txt` (full OCR text of the ACJA 2015). `laws/SOURCES.md` updated: ACJA marked as added as OCR text, scope noted as federal courts and FCT only. `rules.json`: the s.296 rule's source now says s.296(1) and federal scope; its note says the Kwara ACJL equivalent still needs checking. The rule stays `verified: false`. The key-sections summary was **not** saved to the repo: its commentary names a person ("Dele's case"), and CLAUDE.md forbids real names in the repo.

**How I tested it:** Searched the OCR text for s.296 and read PDF pages 141–142: s.296(1) (14 days, first instance) and s.296(2) (14-day extension on written application) match the rule. `.venv/bin/python -m pytest -q`: **32 passed in 0.06s**. `rules.json` parses.

**Result:** worked

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 5: Remaining ACJA s.296 steps as rules

**Time:** Fri 12:24 UTC

**Prompt I gave the agent:**

```
add the remaining s.296 steps as rules
```

**What the agent produced:** `app/rules.py`: an anchor can now be `{"rule": id}`, meaning the deadline of an earlier rule, so steps chain; `evaluate()` resolves them in file order. `rules.json`: four new unverified rules: s.296(2) extension (14 days after the first order ends), s.296(4) show-cause hearing (two branches, depending on whether the remand was extended), s.296(5) final extension (14 days from the show-cause hearing), s.296(6) release (at the end of the final extension). Each rule applies only while `still_on_remand` is true. `tests/test_rules.py`: 9 new chain tests with fixed dates.

**How I tested it:** `.venv/bin/python -m pytest -v`: first run 40 passed, 1 failed, which was a wrong assertion in my new test (the custody rule runs for a custody case with no arrest date, which gives `unknown`). Fixed the assertion; re-run: **41 passed in 0.10s**. `rules.json` parses.

**Result:** worked

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 6: ACJA rules written from the key-sections summary, with quotes

**Time:** Fri 12:31 UTC

**Prompt I gave the agent:**

```
Use laws/acja-2015-key-sections.md to write the rules in rules.json, all marked unverified, and quote these sections in the explanations.
```

**What the agent produced:** `laws/acja-2015-key-sections.md` (the summary, with the one sentence naming a person removed). `rules.json`: two new unverified rules from the summary, s.15(2) arrest recorded within 48 hours (2 days) and s.30(1) police bail within 24 hours (1 day, non-capital only, needs `capital_offence: false`). Each ACJA rule now has a `quote` and `quote_source` (section and PDF page). The s.6(2) next-of-kin rule was not written: it has no fixed deadline. The quotes are stored in rules.json for the explanation step; the explanation feature itself is not built yet.

**How I tested it:** Confirmed s.15(2) (line 1558) and s.30(1) (line 1853) in `laws/acja-2015-ocr.txt`. `.venv/bin/python -m pytest -v`: first run 13 failed, because the new s.15(2) rule adds a second result for any case with an arrest date. Fixed by selecting the custody rule by ID in those tests. Added 5 tests; **46 passed in 0.12s**.

**Result:** worked

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 7: Privacy first (names to codes)

**Time:** Fri 12:41 UTC

(The user numbered this "Task 4: Privacy first". Task 4 in this log is already the ACJA text, so it is logged here as Task 7.)

**Prompt I gave the agent:**

```
Task 4: Privacy first
"Create app/privacy.py that replaces names in text with case codes before anything is sent to Gemini, and puts them back afterwards. Write tests proving no name from the sample cases reaches the AI request."
```

**What the agent produced:** `app/privacy.py`: `make_codes()` (name → `[PERSON-n]`, same name same code), `redact()` (full names and name words of 3+ letters, case-insensitive, whole words only), `restore()`, `find_names()`, and `prepare_request()`, which redacts and raises `PrivacyError` if a registered name is still present. `tests/test_privacy.py`: 16 tests. The sample cases contain no names, so the tests attach made-up names to sample-style stories. Gemini is not wired up yet, so the tests check the payload that `prepare_request()` builds. Limit: the guard only checks names that were registered, so the extraction step must register every name.

**How I tested it:** `.venv/bin/python -m pytest -q`: **62 passed in 0.13s** (16 new, 46 earlier).

**Result:** worked

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 8: Read the family's story (POST /cases/extract)

**Time:** Fri 12:48 UTC

(The user numbered this "Task 5: Read the family's story". Task 5 in this log is already the chained s.296 rules, so it is logged here as Task 8.)

**Prompt I gave the agent:**

```
Task 5: Read the family's story
"Add POST /cases/extract. It sends a family's free-text story (English or Pidgin) to Gemini and returns case fields as JSON: arrest date, place held, charge, remand date, court dates. Without a GEMINI_API_KEY, return a labelled sample response. Test it with 3 sample stories, including one in Pidgin."
```

**What the agent produced:** `app/ai.py`: `extract_case_fields()`. Names are replaced with codes (`app/privacy.py`) before the request; the reply must be a JSON object; dates must be valid ISO dates, otherwise they are left empty with a warning; codes are restored in the returned fields. With no `GEMINI_API_KEY`, nothing is sent: the response is labelled `SAMPLE RESPONSE`, and it is the prepared answer for a sample story or all-empty fields for any other story. `app/main.py`: `POST /cases/extract` (body: `story`, `names`); 502 if the reply is not usable, 503 if a key is set but `GEMINI_MODEL` is not. `data/sample_stories.json`: 3 made-up stories, two English, one Pidgin, each with a sample extraction. `tests/test_extract.py`: 21 tests, no network (Gemini client replaced with a stub). `app/privacy.py` fixed (see mistakes).

**How I tested it:** `.venv/bin/python -m pytest -q`: first run **82 passed, 1 failed** (story 2). Fixed; re-run: **83 passed in 0.59s**. Started the server with `uvicorn app.main:app` and posted the Pidgin story: returned the labelled sample with the expected fields. Server stopped.

**Result:** worked (with Gemini not called: no key was set, and the stub covers the call path)

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 9: Optional voice with YarnGPT (Listen and Record)

**Time:** Fri 12:57 UTC

**Prompt I gave the agent:**

```
Add optional voice using the YarnGPT API (docs in docs/yarngpt-api.txt). 1) A Listen button on the explanation screen that uses POST /api/v1/tts/prepare with target_language (yo, ha, ig or pcm) and plays the stream. 2) A Record option on Start a case that uploads audio to POST /api/v1/asr with a fresh Idempotency-Key, polls GET /api/v1/asr/{job_id}, then sends the transcript through privacy.py and the existing extract endpoint. Key in .env as YARNGPT_API_KEY, server-side only. If the key is missing, hide the voice buttons. Test with one short clip to save credits.
```

(`docs/yarngpt-api.txt` was not in the repo. The user sent the docs URL https://yarngpt.ai/api-docs instead, which was fetched.)

**What the agent produced:** `app/voice.py`: `prepare_tts()` (POST /api/v1/tts/prepare, returns an absolute stream URL), `transcribe()` (POST /api/v1/asr with a fresh 32-character hex Idempotency-Key per upload, then polls with backoff from 1 s to 5 s, with a 120 s limit). The key is read from `YARNGPT_API_KEY` and never returned. `app/main.py`: `GET /voice/status`, `POST /voice/tts`, `POST /voice/transcribe` (10 MB limit; the transcript goes through `extract_case_fields()`, which applies privacy.py). `static/index.html`: a minimal page with Start a case (Record, Read the account) and an explanation panel (Listen). The voice buttons stay hidden until `/voice/status` reports a key. `requirements.txt`: httpx moved to runtime. `.env.example`: `YARNGPT_API_KEY`. `tests/test_voice.py`: 22 tests, with httpx.MockTransport in place of YarnGPT.

**How I tested it:** `.venv/bin/python -m pytest -q`: **108 passed in 0.75s** (22 new). No live YarnGPT call was made: no key is available in this session, and the live test would spend credits. The page was not opened in a browser.

**Result:** partly worked. Server side and mocked tests pass. Live test not run.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 10: The clock (POST /cases and GET /cases/{id}/clock)

**Time:** Fri 14:33 UTC

**Prompt I gave the agent:**

```
The clock

"Next task: Add POST /cases to save a confirmed case, and GET /cases/{id}/clock that returns each deadline from the rules engine with status and days overdue."
```

Decision given before the build: store sample cases only (`is_sample` must be true; anything else gets a 422).

**What the agent produced:** `app/main.py`: `POST /cases` (201 on save, 409 on a duplicate `case_code`, 422 for `is_sample: false`, bad dates or an unknown custody status) and `GET /cases/{id}/clock` (404 for an unknown id; `?today=YYYY-MM-DD` optional, defaults to the server date). Each deadline shows status, deadline date, `days_left` and `days_overdue`. `app/rules.py`: `days_overdue()`. `app/models.py`: `get_case_by_id()`. `tests/test_cases_api.py`: 12 new tests on a temporary database.

**How I tested it:** `python -m pytest -q`: first run **119 passed, 1 failed** (a test expected an empty list for a case with no arrest date; the rules engine correctly returns each applicable rule with status `unknown`). Test corrected, re-run: **120 passed in 0.91s**. No live Gemini call was made.

**Result:** worked.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 11: Explain the law (GET /cases/{id}/deadlines/{rule}/explain)

**Time:** Fri 14:49 UTC

**Prompt I gave the agent:**

```
Explain the law

"Next task: Add GET /cases/{id}/deadlines/{rule}/explain. Gemini explains the deadline in plain English using only text from /laws, quotes the section, and ends with 'This is guidance, not legal advice.' If the law text isn't in /laws, say so instead of answering."
```

Plan approved before the build: "Go ahead".

**What the agent produced:** `app/explain.py`: finds each rule's quote word for word in `laws/acja-2015-ocr.txt` (whitespace ignored). If the source is not in `/laws` (the Constitution s.35 rules), or the quote is not found, it returns a reason and makes no AI call. With a key, Gemini gets the verbatim quote, the section, and the deadline and status already worked out by the rules engine. The reply must name the section, and the server adds the notice to the end. Without a key, the response is a labelled sample that shows the quote only. `app/main.py`: the route, with 404 for an unknown case or a rule that does not apply, 503 if the model is missing, and 502 for an unusable reply. `tests/test_explain.py`: 22 tests with a stubbed Gemini.

**How I tested it:** `python -m pytest -q`: first run **133 passed, 1 failed**. The failure was a test of the extension rule (`acja_s296_2_extension`) through the endpoint. That rule needs a `still_on_remand` fact, which `Case.facts()` never supplies, so the endpoint correctly returned 404. The test now calls `explain_rule` directly. Re-run: **134 passed in 1.05s**. No live Gemini call was made.

**Result:** worked.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 12: Draft the request (POST /cases/{id}/actions/draft)

**Time:** Fri 14:59 UTC

**Prompt I gave the agent:**

```
Draft the request

"Next task: Add POST /cases/{id}/actions/draft. For a passed deadline, Gemini drafts a short request to the right office (Legal Aid Council, the court, or a human rights body) with the facts and law section filled in."
```

Decisions: plan approved on "Rules choose". Then, mid-task, the user wrote "the ai sohuld ave a decision", so the office is chosen by the AI from the fixed list in `app/drafting.py`, and the code refuses any choice outside that list. The `office` field added to `rules.json` was removed again.

**What the agent produced:** `app/drafting.py`: only passed deadlines are drafted for; the law quote is checked against `/laws` with the explain endpoint's check; Gemini chooses one office key and writes the draft; the reply must name the section; placeholders are listed for the family to fill in. Without a key, the response is a labelled template with no office chosen. `app/main.py`: `POST /cases/{id}/actions/draft`, which takes an optional `rule_id` (the first passed deadline is used if none is given). `tests/test_draft.py`: 13 tests with a stubbed Gemini. The National Human Rights Commission name is marked as not yet checked.

**How I tested it:** `python -m pytest -q`: first run **146 passed, 1 failed**. The failure was a test that looked for "[your name]" in the placeholder list, which holds names without brackets. Test corrected. Re-run: **147 passed in 1.17s**. No live Gemini call was made.

**Result:** worked.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 13: Scope note added to ACJA drafts

**Time:** Fri 15:01 UTC

**Prompt I gave the agent:**

```
add the scope note to the draft
```

**What the agent produced:** `app/drafting.py`: an ACJA draft now starts with the note "[Note to you, delete before sending: The Administration of Criminal Justice Act 2015 applies in federal courts and the FCT...]". The note is kept out of the placeholder list. The response also carries a `scope_note` field. Drafts under other laws are unchanged. `tests/test_draft.py`: 3 new tests.

**How I tested it:** `python -m pytest -q`: **150 passed in 1.06s**. No live Gemini call was made for this change.

**Result:** worked.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 12b: Live check of the draft endpoint (Gemini)

**Time:** Fri 15:02 UTC

**Prompt I gave the agent:**

```
run the live draft check
```

**What the agent did:** started the server with `GEMINI_MODEL` removed from the shell, so the value in `.env` (`gemini-3.5-flash-lite`) was used. Created one sample case, `SAMPLE-LIVE-DRAFT-1` (custody, arrest 3 March 2026), and called `POST /cases/{id}/actions/draft?today=2026-03-10` once. The case is in the local database `data/casewatch.db`, which is gitignored. No code changed.

**Result returned:** HTTP 200. Deadline `acja_s15_2_arrest_recorded`: passed on 2026-03-05, 5 days overdue (from the rules engine). Office chosen by the AI: `human_rights` (National Human Rights Commission, marked unverified). Section 15 named. Placeholders: `case number`, `your name`. Notice returned in the `notice` field.

**What the check found:** the draft did not say that the Administration of Criminal Justice Act 2015 applies only in federal courts and the FCT, not in Kwara state courts. Fixed in Task 13 above; this check ran before that fix, so the draft shown here has no scope note.

**How I tested it:** one live Gemini call, as above. Tests were not re-run for this entry (the code was unchanged). The suite at the last code change: 150 passed.

**Result:** worked (the endpoint returned a correct draft; the scope gap was found and fixed).

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

### Task 14: Mobile frontend with four screens

**Time:** Fri 15:06 UTC

**Prompt I gave the agent:**

```
Build it
```

(Plan for this task: "The screens", with the decisions "Build it" approved: saving only sample cases, and the relation stored with the case.)

**What the agent produced:**
- `static/index.html`: rewritten as one page with four screens, switched by URL hash: Start a case (story box, then an editable confirm form with the "Who are you to this person?" choice), The clock (deadlines coloured by status, days overdue in words), What the law says (explanation, quote, scope note, or the reason when the law text is missing), and Take action (editable draft, office, placeholders, Copy button). The Record, Read and Listen voice buttons are kept and shown only when the server has a YarnGPT key. Plain HTML, CSS and JavaScript, no libraries.
- `app/models.py`: `helper_relation` column (one of parent, child, sibling, spouse, friend, lawyer, other), added to existing databases by a migration in `init_db`.
- `app/main.py`: `POST /cases` accepts and returns `helper_relation`.
- `tests/test_frontend_api.py`: 7 tests (relation saved, optional, invalid value refused, every option accepted, old database migrated, screens served on the home page).

**Limits on saving, as agreed:** saving only accepts sample cases (`is_sample` must be true), and the page says so. Place held and charge are shown on the confirm form but not saved, because the case model has no fields for them yet.

**How I tested it:**
- `python -m pytest -q`: first run after the model change **150 passed**. After the frontend tests: **156 passed in 1.20s**.
- Browser check with Playwright, using the bundled Chromium at 390px wide, device scale 2, run against the local server in sample mode (no Gemini or YarnGPT calls). The run goes through all four screens: confirm, save, clock, law and action, plus Copy. Checks: no horizontal scroll on any screen, no page errors. Result: "errors: none". Screenshots were checked by eye for the clock, take-action and confirm screens.
- Bugs found by the browser check, now fixed: the take-action screen tried to draft for a deadline that had not passed (now it picks the first passed deadline, or says none has passed); a favicon request returned 404 (now an empty icon link).

**Not tested:** Record and Listen with a real microphone or YarnGPT; the page with a real Gemini key; a real phone (checked at a 390px emulated viewport only).

**Result:** worked.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 15: Done when: a typed story becomes a finished draft on a phone browser

**Time:** Fri 15:28 UTC

**Prompt I gave the agent:**

```
Done when: you can go from a typed story to a finished draft on your phone's browser.
```

**What the agent did:**
- Ran the server with the live Gemini model from `.env` (`gemini-3.5-flash-lite`), and a Playwright browser at 390px wide, device scale 2, mobile emulation. The story was typed, made up, and named "Ade". Steps: Read the account, check the details, choose "sibling", save, look at the clock, then take action.
- Gemini calls in the run: one extract call and one draft call.

**What the run showed:**
- Extraction read the arrest date (2026-03-03), the place (Divisional Police Station) and the charge (phone theft).
- The clock showed two passed deadlines.
- The draft came from `National Human Rights Commission`, with the scope note at the top, section 15 named and the days overdue (288) correct for 2026-12-18.
- Copy worked. No page errors and no horizontal scroll.

**Bugs found on the first run and fixed:**
1. The auto-choice picked the first passed deadline, which was the Constitution custody rule. Its law text is not in `/laws`, so the endpoint returned no draft and the page stayed empty. Fix: the auto-choice now skips passed deadlines with no law text. If none has law text, the endpoint says so. The page shows that reason. Tests: `test_auto_choice_skips_a_passed_deadline_with_no_law_text` and a unit test for `choose_rule`.
2. A Gemini 503 ("high demand") on the extract call returned a server error with a stack trace. Fix: the extract, explain and draft calls now turn any service error into a readable 502 ("The AI service did not answer. It may be busy. Wait a minute and try again."). Test: `test_ai_outage_is_a_readable_502_not_a_server_error`.

**Still open, seen in the draft:**
- The draft uses `[PERSON-1]` for the detained person. The placeholder list does not mention it, so the helper must know to replace it with the person's name.
- The draft asks the helper to fill in the date of arrest, even though the case has it. The model does not use the facts it was given.

**How I tested it:** `python -m pytest -q`: **159 passed in 1.34s**. Browser run as above, after both fixes: "errors: none", "horizontal scroll: false".

**Result:** worked, with the two open points above.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Decision: React frontend (planned, not built)

**Time:** Fri 15:31 UTC

**Prompt I gave the agent:**

```
Update CLAUDE.md and README.md: the frontend is now React (Vite) in /frontend, talking to the FastAPI backend. Log this decision in BUILD_LOG.md.
```

**Follow-up from the user:** "Record the decision", after the agent found that `/frontend` did not exist in the repository.

**The decision:** the frontend moves to React with Vite, in `/frontend`, talking to the FastAPI backend.

**Status:** planned, not built. The repository has no `/frontend` folder when this is written. The plain HTML/CSS/JS frontend in `static/` is what runs today, and it stays in place until a React version replaces it.

**What the agent changed:** `CLAUDE.md` (stack line) and `README.md` (tech stack line and the project tree) now say the React frontend is decided but not built, and that `static/` is the current frontend. No application code changed.

**How I tested it:** not applicable; documentation only. `python -m pytest -q` was not re-run for this change.

**Result:** decision recorded; code not started.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Task 16: React frontend in /frontend, with "Save as sent" on the server

**Time:** Fri 15:37 UTC

**Prompt I gave the agent:**

```
Mobile-first, works at 360px wide, large text, buttons at least 44px tall. (Full spec: status chips, start a case, clock, law, action, the guidance notice on every AI screen, src/api.js, the Vite proxy for /cases and /voice, no keys in the frontend, sample mode with no keys.)
```

Plan approved, then: "Yes, store on server" (for "Save as sent"). The question on "met late" was not answered, so the recommended orange was used and is flagged here.

**What the agent produced:**
- `frontend/`: a Vite 8 and React 19 app. `vite.config.js` proxies `/cases` and `/voice` to port 8000. `src/api.js` is the only place that calls the backend. `src/status.js` maps statuses to words and colours. Screens in `src/screens/`: Start (relation choice, story box, Record only when voice is enabled, "Read my story", confirm form with missing fields highlighted), Clock (days in custody, a banner, a vertical timeline), Law (explanation, quote box, Listen with a language picker), Action (office, editable draft, Copy, Save as sent). The notice ends every screen.
- `app/rules.py`: `days_in_custody()`. Null on bail or with no arrest date. The clock response carries it as `days_in_custody`.
- `app/models.py` and `app/main.py`: a `sent_requests` table, `POST /cases/{id}/actions/sent` (404 for an unknown case, 422 for an office not on the list or empty text), and `GET /cases/{id}/sent`.
- `.gitignore`: `frontend/node_modules/` and `frontend/dist/`.
- `README.md` and `CLAUDE.md`: updated to describe the React frontend as built. Libraries credited, all MIT: React, React DOM, Vite, @vitejs/plugin-react, Vitest.

**Choices the agent made, to be checked:**
- Status chips: the four in the spec, plus "Met late" in orange (as recommended) and "Upcoming" in blue. The rules engine's "unknown" is shown as "Not started" in grey.
- FastAPI still serves the plain page in `static/`. The React build is not yet the page the server serves. Switching it is a separate step.

**How I tested it:**
- `python -m pytest -q`: first run after the backend change **159 passed**; after the new tests **166 passed in 1.38s**.
- `npx vitest run`: **13 passed** (`api.test.js` 6, `status.test.js` 7).
- `npx vite build`: compiled.
- Browser check at 360px (390 not used), device scale 2, through the Vite dev server with the proxy to FastAPI, no keys set (sample mode). The sample story was used. Checked: no horizontal scroll on any screen, no button or control under 44px, no page errors. Shown: days in custody 290, banner "2 deadlines have passed", chips "Met, Passed, Passed". "Save as sent" stored a record. Copy worked. The clock screenshot was checked by eye.

**Not tested:** the typed-story path with a live Gemini key on the React page; Record and Listen; a real phone.

**Result:** worked, with the two choices above to check.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Task 17: TypeScript frontend built from the Figma Make design

**Time:** Fri 20:11 UTC

**Prompts I gave the agent (exact):**

```
typescript and put all te missing part and desing but dont use it to ditrupt or disorganise te design
```

```
all backend api must connetc to te frontend
```

**Source:** the Figma Make file `g2SlUHKrOjL1qNjliRrl2R` (CaseWatch Detention App), read through the Figma tools: `src/App.tsx`, `src/index.css`, `package.json`. The design's layout, classes, icons and copy are kept. The design's own logic is replaced.

**What the agent produced:**
- `frontend/`: React 19 and TypeScript, Vite 8, Tailwind CSS 4. Screens in `src/screens/` (Start, Confirm, Clock, Law, Action, My cases). Shared layout in `src/components/` (sidebar, header, bottom bar, footer, step bar, status chip, icons, clock art). `src/App.tsx` only holds shared state and routing. `src/api.ts` is the only place that calls the backend. `src/lib/milestones.ts` ties the six clock steps to rules.json rules. `src/lib/status.ts` maps the engine's statuses to the design's labels.
- Missing parts put into the design (the screens keep their layout): capital-offence and remand questions, and dates for arrest recorded, police bail or court, second review, show-cause, arraignment and release. My cases lists saved cases from the server.
- `app/models.py`, `app/main.py`: the new facts stored on the case, with a migration for existing databases. `GET /cases` lists saved cases. The relation choices now include the design's (family, friend, lawyer, ngo, myself).
- `app/rules.py`: days in custody (from an earlier step, unchanged here).
- `data/sample_stories.json`: the design's sample story added as a fourth sample, with no arrest date, so the confirm form shows that field as not found. `tests/test_extract.py` counts updated to four.
- `.gitignore`, `README.md`: updated for TypeScript, Tailwind and the credits (MIT libraries; Inter under the SIL Open Font License).

**How the design's logic was replaced:** the timed "reading" animation is the real extract call; the statuses come from the clock (no date maths in the browser); the letter comes from the draft endpoint; the plain-language law copy in five languages is not used, because it was not from `/laws`; the explanation and quote come from the explain endpoint; browser speech is replaced by the YarnGPT routes; "Save as sent" is stored on the server; the sample case list is replaced by the server's list.

**Decisions taken:**
- "Met" and "upcoming" show as "On time". "Met late" shows as "Passed", with the words "Met late".
- "Arrest recorded" with no record date shows "Unknown: ask the police station". The rules engine still reports it as passed. The engine is unchanged.
- The remand step with no remand order date shows "Not started: we need the remand order date", and counts 14 days from the remand order date once it is given.
- The Release rule (`acja_s296_6_release`) has no step in the design, so it is not shown on the clock.
- The time of arrest is not stored; only the date is (the API stores dates).
- The design's "WhatsApp" share is kept. "Upload a paper" reads `.txt` files only; other files are attached for display, and the app cannot read them.

**Backend routes and frontend calls (checked):** 10 routes in `app/main.py` (`/cases` GET and POST, `/cases/extract`, `/cases/{id}/clock`, `/cases/{id}/deadlines/{rule}/explain`, `/cases/{id}/actions/draft`, `/cases/{id}/actions/sent`, `/cases/{id}/sent`, `/voice/status`, `/voice/tts`, `/voice/transcribe`). `frontend/src/routes.test.ts` checks that the paths called from `src/api.ts` match these exactly, and that every function in `api.ts` is used by a screen or component.

**How I tested it:**
- `python -m pytest -q`: **175 passed in 1.86s** (after the new fact and list tests, the relation list and the sample story).
- `npx tsc --noEmit`: no errors.
- `npx vitest run`: **14 passed** (4 files: api, status mapping, milestone rules, route coverage).
- `npm run build`: type check and build pass.
- Browser at 360px through the Vite dev server with the proxy to FastAPI, sample mode (no keys): the sample flow (story, confirm, clock, law, action) and My cases. Checked: no horizontal scroll, no control under 44px, no page errors; "Record voice" hidden (voice disabled). Shown: "Held for 291 days", the banner "1 deadline passed — 289 days overdue", "Unknown: ask the police station" on the arrest step, the server's letter with the scope note.
- A fix found by the screenshot review: steps with no date showed "Date not confirmed" then the reason on the same line. Fixed; type check and tests re-run.

**Not tested:** a live Gemini key on the TypeScript pages; YarnGPT Record and Listen; a real phone; the release step.

**Result:** worked, with the points above to check.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 18: Typed story on the TypeScript pages, with the live Gemini key

**Time:** Fri 20:22 UTC

**Prompt I gave the agent:**

```
run the typed-story check with the live Gemini key
```

**What the agent did:** started the backend with `GEMINI_MODEL` from `.env` (`gemini-3.5-flash-lite`) and the Vite dev server. A Playwright browser at 360px, device scale 2, mobile emulation. The story was typed and had no names in it. Steps: relation "Friend", Read my story, confirm, save, clock, Read the law, take action. Live Gemini calls: one extract, two explain requests (one per page load), and draft requests. The saved case is `id 10` in the local database (a sample case).

**What the live run showed:**
- Extraction read the arrest date (2026-03-03), the place (Divisional Police Station) and the charge (phone theft). The page highlighted the remand and court dates as not found.
- The clock showed "Held for 290 days" and the six steps.
- The law screen showed the verbatim quote from `/laws`: section 15(2), "The process of recording in subsection (1) of this section shall be concluded within a reasonable time of the arrest of the suspect, but not exceeding 48 hours.", in about seven seconds.
- The draft came from the National Human Rights Commission (chosen by the AI), with the scope note at the top and "Under Section 15" in the text.

**Problems found and handled:**
1. **Bug, fixed in this task:** loading a screen by its address, or reloading it, opened the Start screen. The app read the URL hash only when it changed. It now reads the hash on first load as well.
2. **Open, not fixed:** the Start screen has no names field, and the extract call sends an empty list. A name typed in the story would reach Gemini unreplaced, which breaks CLAUDE.md's rule that names are replaced with codes first. This run used a story with no names. The fix needs a names field on the Start screen, which is a change to the design, so it is left for a decision.
3. **Observed, not fixed:** the draft said "[PERSON-1]" for the detained person, although no name was typed. The model invented a code. The helper has to replace it with a name.

**How I tested it:** `python -m pytest -q`: **175 passed in 1.72s**. `npx vitest run`: **14 passed**. `npx tsc --noEmit`: no errors. The live check above, run after the hash fix.

**Result:** worked, with the open names problem (item 2) and the invented placeholder (item 3).

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 19: The backend serves the React build

**Time:** Fri 20:42 UTC

**Prompt I gave the agent:**

```
switch the backend to serve the React build
```

**What the agent produced:** `app/main.py`: the page at `/` is now `frontend/dist` (the React build) when it exists. Otherwise it falls back to the older page in `static/`. `tests/test_frontend_api.py` and `tests/test_voice.py`: the two page tests now check the file being served (the React build when it exists, otherwise the older page), instead of text from the older page. The React build was rebuilt with `npm run build`.

**How I tested it:** `python -m pytest -q`: first run **173 passed, 2 failed** (the two page tests, which checked the older page's text). After the test change: **175 passed in 2.37s**. Then the backend on port 8000: `/` returns the React build, its assets load (200), `/voice/status` responds. A browser check at 360px on port 8000 showed the Start screen with no page errors (screenshot sent to the user).

**Result:** worked. To see the new design on the backend address, run `npm run build` in `frontend/` before starting the backend. Without the build, the older page is served.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 20: Fix the open items from the PR description

**Time:** Fri 20:55 UTC

**Prompt I gave the agent:**

```
fix all wat is meant to fix
```

**What was fixed:**
1. **Names are sent for redaction.** The Start screen has a names field, and its names go with the story and with a recording. The page says that names not listed are not removed. A name not written in the field can still reach Gemini, so this is a partial fix.
2. **Release step.** The clock has a seventh step, from the release rule. When the rule does not apply, it says "Not started: we need to know if the person is still on remand" or "Not started: no release date on the record."
3. **Arrest time.** An optional time of arrest (HH:MM) is on the confirm form and is stored with the case. The rules still use dates, so no deadline changes.
4. **Invented person codes in drafts.** No person codes are sent to the drafter, so a `[PERSON-n]` in a reply is invented. It is now replaced with "[name of person held]".

**Still open, and why:**
- **Vercel:** the repo has no Vercel configuration, and the project settings are not available here. The settings are needed before this can be fixed.
- **Constitution s.35 law text:** not in `/laws`. It needs a plain-text copy.
- **Kwara ACJL 2018:** not in `/laws`. It needs the text, and a lawyer to check it.
- **Lawyer review:** every rule is still marked unverified.
- **Record and Listen:** not tested live, because that spends YarnGPT credits.
- **A real phone:** not tested.

**How I tested it:**
- `python -m pytest -q`: **178 passed in 2.04s** (the drafter test and the arrest-time tests were added).
- `npx tsc --noEmit`: no errors. `npx vitest run`: **16 passed** (the release step tests were added).
- `npm run build`: passes. The backend on port 8000, sample mode: the names field and the time field are present, the clock shows seven steps, and there are no page errors.

**Result:** partly worked. Four items fixed, the rest needs input from you or a lawyer.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 21: Run the backend on Vercel

**Time:** Fri 21:10 UTC

**Prompt I gave the agent:**

```
run ist on vercel
```

**What the agent produced:** `api/index.py`: the Vercel function entry, which runs the FastAPI app. `vercel.json`: builds the React app from `frontend/` into `frontend/dist`, sends `/cases` and `/voice` to the function (60 s limit), and serves everything else as the static site. `app/models.py`: on Vercel the database is `/tmp/casewatch.db`, because the project folder is read-only there, and it is not kept between deployments.

**How it was tested:** `python -m pytest -q`: **178 passed in 2.47s**. `vercel.json` parses. With `VERCEL` set, the database path is `/tmp/casewatch.db`. `api/index.py` imports the app. The Vercel deployment itself has not been tested, because the agent cannot reach Vercel from here.

**Needed in the Vercel project (not done by the agent):**
1. Settings, Root Directory: set to the repository root (`.`), not `frontend`.
2. Environment variables: `GEMINI_API_KEY`, `GEMINI_MODEL` (`gemini-3.5-flash-lite`), and `YARNGPT_API_KEY` if voice is wanted. These are kept out of git.

**Result:** prepared, not yet deployed. Known limits: the saved-case database is not kept between deployments, and a cold start can take a few seconds.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 22: Vercel services config (app and frontend)

**Time:** Fri 21:23 UTC

**Prompt I gave the agent:** a request to configure the repository as a Vercel project with multiple services, with a suggested `vercel.json` to treat as a starting point, and asking for confirmation of the service names, public paths and bindings.

**What the agent produced:** `vercel.json` with two services. `app` (root `.`, framework `fastapi`, entrypoint `api/index.py`, 60 s limit) and `frontend` (root `frontend`, framework `vite`, output `dist`). Public routes: `/cases` and `/voice` go to `app`; everything else goes to `frontend`.

**Bindings:** none. The React app runs in the browser and calls relative paths (`/cases/...`), which the rewrites route. Bindings only apply to server-side calls between functions. The search for hardcoded hosts (`localhost`, `127.0.0.1`, port 8000) in `frontend/src` and `app/` found none.

**How it was tested:** `python -m pytest -q`: **178 passed**. `vercel.json` parses (two services, five rewrites). `npx tsc --noEmit` and `npm run build`: pass. Not tested on Vercel: the schema for services keys (in particular `maxDuration` inside a service) was not checked against Vercel's schema from here.

**Result:** worked locally. Needs confirmation of the service names and routes, and a Vercel deployment test.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 24: Saved cases after Save (GET /cases includes samples; frontend keeps the saved case)

**Time:** Fri 22:20 UTC
### Task 26: "Arrest recorded" is unknown without a record date (fix for bug 2)

**Time:** Fri 22:30 UTC
### Task 29: Case codes KW-NNNN (bug 5), and the full flow on a phone-sized screen

**Time:** Fri 22:18 UTC
### Task 25: Bugs found while testing the live site (not yet fixed)

**Time:** Fri 22:04 UTC

**Found by:** the user, testing the Vercel site. Logged as open bugs. No fix in this entry.
### Task 23: Log the work after Task 22 (PRs, Vercel fixes, default model)

**Time:** Fri 22:02 UTC

**Prompt I gave the agent:**

```
After POST /cases succeeds, GET /cases returns [] and the UI shows 'No case yet'. Make GET /cases include sample cases. Also, SQLite on Vercel doesn't persist between requests, so either move to a hosted database (e.g. Vercel Postgres or Turso) or keep the demo's sample cases in the frontend state as a fallback.
```

**Cause:** on Vercel each request can run on a new instance with an empty `/tmp` database. The case saved by POST is on one instance and GET /cases reads another. The app then cleared the case, which showed "No case yet".

**What the agent produced:**
- `app/main.py`: `GET /cases` adds the three samples from `data/sample_cases.json` to the database if they are missing, so the list is never empty.
- `frontend/src/App.tsx`: a case saved in this session is kept if the server's list does not show it. If the case is really gone, the clock shows "This case is not on the server any more. Start a case again." instead of "No case yet".
- `tests/test_case_facts.py`: the list test now expects the samples, and new tests check the empty-database case.

**Not done:** a hosted database (Turso or Vercel Postgres). It needs an account and a connection setting, which the agent cannot create. Until then, a case saved on Vercel can disappear on the next request.

**How it was tested:** `python -m pytest -q`: **180 passed in 2.04s**. `npx vitest run`: **16 passed**. `npx tsc --noEmit` and `npm run build`: pass. The built app in `frontend/dist` is updated and committed.

**Result:** partly worked. The list shows the samples. A saved case stays on screen, but on Vercel it is not kept on the server.
Rules with no completion date that a family can't know (like 'Arrest recorded' s.15(2)) should return status 'unknown' with the message 'Ask the police station', not 'passed'.

fix
```

**What the agent produced:**
- `rules.json`: the arrest-recorded rule has `"if_not_recorded": "unknown"` and `"unknown_message": "Ask the police station"`.
- `app/rules.py`: a rule with that flag and no record date returns status `unknown` and a `message`. `DeadlineResult` has a `message` field.
- `app/main.py`: each deadline in the clock response carries `message`.
- `frontend/src`: the clock shows "Unknown: ask the police station" from that message. The screen-side override from Task 17 is removed, because the engine now decides.
- Tests updated: the rule, the clock, the seeded cases, and the drafting tests.

**A finding while doing this, not fixed:** the drafting tests needed a passed deadline. Only the arrest-recorded deadline had been used for drafts, and it is now unknown. Checking every rule's quote word for word against `laws/acja-2015-ocr.txt` (not just the first 60 characters, as the earlier check did) found that only the arrest-recorded quote matches. The police bail, remand, extension, show-cause, final extension and release quotes do not match. So no deadline can be drafted or explained for those steps until their quotes are checked against the PDF (the OCR text is garbled inside some sentences). The drafting tests now stub the law check for ACJA rules, to test the flow. The real refusal is still tested.

**How it was tested:** `python -m pytest -q`: **178 passed**. `npx vitest run`: **16 passed**. `npx tsc --noEmit` and `npm run build`: pass.

**Result:** worked for the bug (status `unknown`, message "Ask the police station"). Open: drafting and explanations for six ACJA steps need their quotes checked.
Generate case codes like KW-0001.
Test the full flow on a phone-sized screen after deploying.
```

**What the agent produced:**
- `app/models.py`: `next_case_code()` gives the next `KW-NNNN` after the highest existing one. Sample codes (`SAMPLE-...`) do not count.
- `app/main.py`: `POST /cases` takes an optional `case_code`. If none is sent, the server gives the next code. A code sent by the client is kept.
- `frontend/src`: the confirm form no longer sends its own `SAMPLE-<timestamp>` code.
- `tests/test_case_codes.py`: the first code is KW-0001; codes count up; sample codes do not affect the sequence; a sent code is kept; the format goes past 9999 (KW-10000).

**Full flow on a phone-sized screen (360px, sample mode, local server):** the flow ran from the Start screen through the sample story, the confirm form, save, the clock (case code KW-0001, seven steps), the law screen, and take action. No page errors, no horizontal scroll, no control under 44px.

**Not done:**
- **"After deploying":** the agent cannot reach the Vercel site from here (the network blocks it), so the flow was run locally, not on Vercel. It must be run again on the deployed site.
- **Draft on this branch:** this branch is based on `main`, which does not yet have PR #12. So "Arrest recorded" still shows as passed here and drafts from it. With PR #12 merged, it shows as unknown.

**How it was tested:**
- `python -m pytest -q`: **183 passed**.
- `npx tsc --noEmit`: no errors. `npx vitest run`: **16 passed**. `npm run build`: passes, and `frontend/dist` is rebuilt.
- The full flow at 360px, as above.

**Result:** worked for the case codes. The flow works locally; not yet checked on Vercel.
1. A saved case disappears. I confirmed a case, and the server saved it and calculated its clock, but the screen then said "No case yet" and My cases was empty. The case list call (`GET /cases`) came back empty right after the save, while the clock call for case 1 worked fine. Two likely causes:

* The list hides sample cases, and every demo case is saved as a sample.
* Vercel doesn't keep SQLite data. Each request can hit a fresh server with its own temporary database, so saved cases vanish. This will also bite you during the live demo.

2. "Arrest recorded within 48 hours" shows Passed, 2 days overdue, even though nobody entered a record date. Same issue as before, in reverse: a family can't know this, so with no date it should show "Unknown: ask the police station", not Passed.
Should fix
3. "Monday night" wasn't turned into a date. Gemini left the arrest date empty because it doesn't know today's date. Send today's date with the request so it can work out "Monday" = 14 Dec.
4. "Tanke" was put in "Place held". In the story, Tanke is where he was arrested, not where he's held. Add a separate "place of arrest" field, or tell Gemini to leave "place held" empty unless the story says where the person is now.
5. The case code reads "SAMPLE-1797631271469". Use a short code like KW-0142 so it looks right on stage.

log tis as a bug i found wile testing
```

**Bugs, as reported:**

| # | Bug | Expected | Status |
| --- | --- | --- | --- |
| 1a | A saved case does not appear in My cases; `GET /cases` returns an empty list right after the save. The clock call for the same case works. | The saved case is listed. | Open. Cause: `GET /cases` on `main` lists only the database's cases, and the list may come from a different server instance. PR #10 adds the samples to the list and keeps a just-saved case on screen, but does not fix storage. |
| 1b | Saved cases are lost between requests on Vercel: the database is in `/tmp`, and each request can reach a new instance. | Cases persist. | Open. Needs a hosted database (Turso or Vercel Postgres). Not started. |
| 2 | "Arrest recorded within 48 hours" shows Passed, 2 days overdue, with no record date entered. | With no record date, shows "Unknown: ask the police station". | Open. The rule for this exists in `frontend/src/lib/milestones.ts` (Task 17). The reported result suggests it is not applied on the live site. Needs checking against the deployed build. |
| 3 | "Monday night" was not turned into a date, so the arrest date was left empty. The request does not include today's date. | The date is worked out from today's date (for example, Monday = 14 December). | Open. |
| 4 | "Tanke" (where the man was arrested) was put in "Place held". | Arrest location and place held are separate, or "Place held" stays empty unless the story says where the person is now. | Open. |
| 5 | The case code is `SAMPLE-` followed by a long timestamp. | A short code such as `KW-0142`. | Open. |

**Result:** five bugs and one follow-up recorded, all open. Nothing was changed in the code in this entry.

**What the agent changed myself:** none.
yes, add task 23
```

Earlier prompts in this task, copied exactly, in the order they were given:

```
i cant see it i want to create a pr
```

```
it is still not fixed on vercel
```

```
fix all wat is meant to fix
```

```
the frontend is not connected to te backend it still uses te previous interface
```

```
merge PR #4
```

```
pull request description
```

```
extended escrioption for merge
```

```
open pr
```

```
run ist on vercel
```

```
merge PR #5
```

```
productino and review
```

```
merge PR #7
```

```
GEMINI_MODEL is not set
```

```
GEMINI_MODEL is not set


still te same
```

```
merge PR #8
```

```
all is working now
```

```
do you recorrd all te process
```

**What the agent did, in order:**
- **Pull requests:** created PR #3 (serve the React build), #4 (fixes from the open items, plus the committed React build), #5 (run the backend on Vercel), #6 (Vercel services config), #7 (remove `maxDuration` from the app service), #8 (default Gemini model).
- **Merges:** the agent merged PR #4, #7 and #8, on your instruction. PR #3 (20:46 UTC), PR #5 (21:22 UTC) and PR #6 (21:25 UTC) were merged by you. The agent did not merge any of them.
- **Fixes after Task 22:**
  - `frontend/dist` was gitignored, so a fresh checkout served the older page. The built app is now committed (`0f093c0`) and the ignore rule is removed.
  - Vercel rejected `maxDuration` inside a service. Removed in PR #7.
  - On Vercel, `GEMINI_MODEL` did not reach the server, so every AI call failed with "GEMINI_MODEL is not set". The code now uses `gemini-3.5-flash-lite` when the variable is missing (PR #8). Setting `GEMINI_MODEL` still overrides it.
- **Vercel project (set by you, not the agent):** the project `casewatch` was created from the repository, with the Services preset; the three environment variables (`GEMINI_API_KEY`, `GEMINI_MODEL`, `YARNGPT_API_KEY`) were added for Production and Preview.

**How it was tested:**
- `python -m pytest -q` (before PR #8): **178 passed**. The three tests that expected a 503 for a missing model now check the default model.
- `npx tsc --noEmit`, `npx vitest run` (16 tests) and `npm run build`: passed before PR #7.
- One live Gemini check of the extract endpoint with the default model: HTTP 200, arrest date read correctly.
- The Vercel deployment was checked by you on the deployed site ("all is working now").

**Not recorded earlier and now recorded here:** the PR merges, the commit that adds the React build, the `maxDuration` fix and the default model. The saved-case database on Vercel is still kept in `/tmp` and is lost on each redeploy.

**Result:** worked. The site runs on Vercel, with the remaining limits listed above.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 30: Postgres storage for the case database (Vercel Postgres)

**Time:** Fri 22:41 UTC

**Prompt I gave the agent:**

```
vercel
```

(The user had asked whether the database must be hosted separately. The answer given was that Vercel Postgres or Turso, which are hosted outside the function, keep cases between requests. The user chose Vercel.)

**What the agent produced:**
- `app/models.py`: when `POSTGRES_URL` (set by Vercel Postgres) or `DATABASE_URL` is set, the same storage code uses Postgres. Without it, SQLite is used, as before. A small wrapper turns the `?` and `:name` placeholders into Postgres form and runs the schema statement by statement. SQL that works in both (`ON CONFLICT ... DO NOTHING`, `RETURNING id`) is used.
- `requirements.txt`: `psycopg[binary]`.
- `tests/conftest.py`: when Postgres is used, each test starts with empty tables.
- `tests/test_models.py`: the custody-status test accepts either database's error. Two tests that build an old SQLite file are skipped on Postgres (the SQLite path is still tested without `POSTGRES_URL`).

**Set up on Vercel (by the user, not done by the agent):** in the Vercel project, open Storage, create a Postgres database, and connect it to the project. Vercel adds `POSTGRES_URL` to the project's environment variables. Then redeploy.

**How it was tested:**
- `python -m pytest -q` on SQLite: **183 passed**.
- `POSTGRES_URL=... python -m pytest -q` against a local PostgreSQL 16 server: **181 passed, 2 skipped** (the two SQLite-only migration tests).
- Persistence: a case saved through the API (`KW-0001`), then the server stopped and started again, then `GET /cases` returned the case. This is the behaviour that was missing on Vercel.

**Not tested:** the deployed Vercel database itself (it does not exist yet), and an old-schema migration on Postgres (the SQLite migration tests are skipped there). The local test database was created in this sandbox and is not part of the project.

**Result:** worked locally against PostgreSQL 16. Needs the Vercel Postgres database to be created and connected, then a redeploy.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Voice choice for Listen: the family picks a YarnGPT voice

**Time:** Thu 23:45 UTC

**Prompt I gave the agent:**

```
wait let first fix te ai voice i want te user to be able to select a voice of tere coice
```

**What the agent produced:**
- `app/voice.py`: `list_voices()` gets the voices from YarnGPT with the server's key and returns `{id, name, default}`. Items without a usable id are left out. `prepare_tts()` sends the chosen `voice` only when one is given, so YarnGPT's default is used otherwise.
- `app/main.py`: `GET /voice/voices` (503 without a key, no key in the reply). `POST /voice/tts` takes an optional `voice`.
- `frontend/src/api.ts`: `listVoices()`; `textToSpeech(text, lang, voice?)`.
- `frontend/src/screens/LawScreen.tsx`: a "Voice" dropdown beside "Listen in", shown only when the server returns voices. "Default voice" is the first choice. If the list fails to load, Listen still works with the default.
- `tests/test_voice.py`: the list is returned without the key; both list shapes work; unsafe ids are left out; the chosen voice is sent; no voice is sent when none is chosen; an unsafe voice id gives 422 and makes no request.
- `frontend/src/api.test.ts`: the list call, the chosen voice sent, and no voice sent when none is chosen.

**Not confirmed:** YarnGPT's voice list is not in its public docs. The voice field name (`voice`) comes from the docs. The list's response shape is an assumption, so the code accepts the two likely shapes. Check the first live call to `/voice/voices` and adjust if needed.

**How it was tested:**
- `python -m pytest -q` (SQLite): **190 passed**.
- Local PostgreSQL 16: **188 passed, 2 skipped**. The run first failed because a leftover `case_access` table from another branch was in the local test database; I dropped that table.
- `npx tsc --noEmit`, `npx vitest run` (**19 passed**), `npm run build`: pass.
- No real YarnGPT call was made, so no credits were spent.

**Result:** worked in tests. Not tried with the live YarnGPT key yet.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Remember the family's Listen language

**Time:** Thu 23:55 UTC

**Prompt I gave the agent:**

```
firast let te user be able to select tere prefarrable language
```

**What the agent produced:**
- `frontend/src/lib/language.ts`: the four Listen languages (Pidgin, Yorùbá, Hausa, Igbo), and save and load of the chosen language in this browser's localStorage. A blocked or unsupported value falls back to Pidgin.
- `frontend/src/screens/LawScreen.tsx`: the "Listen in" choice starts from the saved language, and each change is saved.
- `frontend/src/lib/language.test.ts`: default, remembered choice, unsupported value, and blocked storage.

**Interpretation:** I took "preferable language" to mean the language for Listen, which already had a selector that reset each visit. English is not offered for Listen, because YarnGPT supports only the four languages above. Changing the language of the whole app is not part of this.

**How it was tested:** `npx vitest run`: **23 passed**. `npx tsc --noEmit` and `npm run build`: pass. Not checked in a browser.

**Result:** worked in tests.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Record in any language: an English version beside the transcript

**Time:** Fri 00:05 UTC

**Prompt I gave the agent:**

```
and wen tey press record as well so tey can pspeak any language tey understand
```

**What the agent produced:**
- `app/voice.py`: each recording asks YarnGPT for an English translation (`target_language` = `en`). The poll waits for the translation to finish. If it fails, the original transcript is still returned, with the reason.
- `app/main.py`: `POST /voice/transcribe` returns `translation` (the English text, its status, and any message) next to the transcript. Gemini still reads the original transcript, after names are removed, as before.
- `frontend/src/screens/StartScreen.tsx`: under the story box, "English version, to check" appears when there is a translation.
- `tests/test_voice.py`: the request asks for English; the poll waits for a pending translation; a failed translation keeps the original; no target means no translation; the route returns the English text.

**What the docs say, and the limit:** YarnGPT cannot be told which language is spoken. Its speech-to-text has no language choice or hint. `target_language` only translates the transcript, and the docs say audio in an unlisted language is transcribed badly. So "any language" depends on YarnGPT's transcription of that language. The family can see and edit the transcript in its own language.

**Privacy note:** the translation is another request to YarnGPT with the transcript text. The transcript was already sent to YarnGPT with the audio, so no new recipient is added. Names may be translated or spelled differently, so the names in the English text are not removed before it is shown.

**How it was tested:**
- `python -m pytest -q` (SQLite): **195 passed**.
- Local PostgreSQL 16: **193 passed, 2 skipped**. The Postgres server had stopped and was restarted.
- `npx vitest run` (**23 passed**), `npx tsc --noEmit`, `npm run build`: pass.
- No real YarnGPT call was made, so no credits were spent.

**Result:** worked in tests. Not tried with a real recording in Yoruba, Hausa or Igbo.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Task 27: Send today's date with the story (weekdays become dates)

**Time:** Fri 22:45 UTC

**Prompt I gave the agent:**

```
Send today's date to Gemini in /cases/extract so relative dates like 'Monday night' become real dates. Add a test.
```

**What the agent produced:**
- `app/ai.py`: `extract_case_fields` takes an optional `today` (default: the server's date) and sends "Today's date is YYYY-MM-DD (weekday)." with the story. The instructions tell the model to use the most recent such weekday before today when the account names a weekday without a date.
- `tests/test_extract.py`: a test that today's date is sent and the arrest date comes back as the stub gives it; a test that the weekday rule is in the instructions.

**A conflict to decide:** CLAUDE.md says the AI never calculates dates, and all date maths is in `app/rules.py`. Resolving "Monday" is date maths, so this breaks that rule. It was built as asked. The alternative is to resolve weekdays in code, from the story, and keep the model out of it.

**How it was tested:**
- `python -m pytest -q`: **180 passed in 2.08s** (two new tests).
- One live Gemini call with the sample story "Police arrest my brother Monday night for Tanke. Dem never carry am go court.": HTTP 200, source `gemini`, arrest date **2026-12-14**.

**Result:** worked. Open: the conflict with CLAUDE.md above.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 28: Place of arrest kept apart from place held (bug 4)

**Time:** Fri 23:05 UTC

**Prompt I gave the agent:**

```
Don't fill place_held from where the arrest happened; add place_of_arrest. Add a test with the sample story.
```

**What the agent produced:**
- `app/ai.py`: a new `place_of_arrest` field. The instructions say `place_held` is only where the person is held now, "Not the place of arrest."
- `data/sample_stories.json`: the design's sample story gives `place_of_arrest` "Tanke" and `place_held` null. Its names list is now empty: "Tanke" is a place in that story, not a name, and listing it would have redacted the place.
- `frontend/src`: the confirm screen shows "Place of arrest (from the account)" as information, not saved yet, like place and charge.
- `tests/test_extract.py`: tests with the sample story (no key, and a stubbed Gemini reply) check that the place of arrest is "Tanke" and the place held is empty; a test checks the instructions separate the two.

**How it was tested:**
- `python -m pytest -q`: **183 passed**.
- `npx tsc --noEmit`: no errors. `npx vitest run`: **16 passed**. `npm run build`: passes, and `frontend/dist` is rebuilt.
- One live Gemini call with the sample story: HTTP 200, `place_of_arrest` "Tanke", `place_held` null, `arrest_date` 2026-12-14.

**Result:** worked (bug 4).

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 27: Send today's date with the story (weekdays become dates)

**Time:** Fri 22:45 UTC

**Prompt I gave the agent:**

```
Send today's date to Gemini in /cases/extract so relative dates like 'Monday night' become real dates. Add a test.
```

**What the agent produced:**
- `app/ai.py`: `extract_case_fields` takes an optional `today` (default: the server's date) and sends "Today's date is YYYY-MM-DD (weekday)." with the story. The instructions tell the model to use the most recent such weekday before today when the account names a weekday without a date.
- `tests/test_extract.py`: a test that today's date is sent and the arrest date comes back as the stub gives it; a test that the weekday rule is in the instructions.

**A conflict to decide:** CLAUDE.md says the AI never calculates dates, and all date maths is in `app/rules.py`. Resolving "Monday" is date maths, so this breaks that rule. It was built as asked. The alternative is to resolve weekdays in code, from the story, and keep the model out of it.

**How it was tested:**
- `python -m pytest -q`: **180 passed in 2.08s** (two new tests).
- One live Gemini call with the sample story "Police arrest my brother Monday night for Tanke. Dem never carry am go court.": HTTP 200, source `gemini`, arrest date **2026-12-14**.

**Result:** worked. Open: the conflict with CLAUDE.md above.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

### Task 28: Place of arrest kept apart from place held (bug 4)

**Time:** Fri 23:05 UTC

**Prompt I gave the agent:**

```
Don't fill place_held from where the arrest happened; add place_of_arrest. Add a test with the sample story.
```

**What the agent produced:**
- `app/ai.py`: a new `place_of_arrest` field. The instructions say `place_held` is only where the person is held now, "Not the place of arrest."
- `data/sample_stories.json`: the design's sample story gives `place_of_arrest` "Tanke" and `place_held` null. Its names list is now empty: "Tanke" is a place in that story, not a name, and listing it would have redacted the place.
- `frontend/src`: the confirm screen shows "Place of arrest (from the account)" as information, not saved yet, like place and charge.
- `tests/test_extract.py`: tests with the sample story (no key, and a stubbed Gemini reply) check that the place of arrest is "Tanke" and the place held is empty; a test checks the instructions separate the two.

**How it was tested:**
- `python -m pytest -q`: **183 passed**.
- `npx tsc --noEmit`: no errors. `npx vitest run`: **16 passed**. `npm run build`: passes, and `frontend/dist` is rebuilt.
- One live Gemini call with the sample story: HTTP 200, `place_of_arrest` "Tanke", `place_held` null, `arrest_date` 2026-12-14.

**Result:** worked (bug 4).

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

---

## Bugs found by testing

Bugs found when the live site was tested by hand, and the fixes for them. Each bug has its own entry.

### Bug 1: a saved case must be visible only to the device that owns it

**Time:** Thu 23:12 UTC

**Prompt I gave the agent:**

```
Fix these bugs found in live testing: 1. GET /cases must return only cases owned by this device's helper key (see the case code + PIN plan). Never return all cases. 2. Check whether SQLite resets on Vercel cold starts. If it does, move to Turso or Vercel Postgres. 3. Send today's date (Africa/Lagos) to Gemini so 'Monday night' becomes a real date. 4. Add place_of_arrest, and don't copy the arrest place into place_held. 5. Use Africa/Lagos for 'today' in the clock. 6. Only show 'Clinic workspace' when the helper is a lawyer or NGO. Add a test for each, and log them in BUILD_LOG.md under 'Bugs found by testing'.
```

Then, for item 1 only: `start from 1 it is for opening case on antote device and te device key is created by te code not semt to tee ai`

(This entry covers item 1. Items 2 to 6 are listed below and are not done in this entry.)

**What the agent produced:**
- `app/access.py` (new): a device key is hashed with SHA-256 before it is stored; a case PIN (4 to 6 digits) is stored as a salted PBKDF2-SHA256 hash (200,000 rounds).
- `app/models.py`: a `case_access` table (case, device hash, time added), and `owner_hash` and `pin_hash` columns on `cases`. Samples have no owner and are visible to every device.
- `app/main.py`: every case route needs the `X-Device-Key` header (at least 16 characters, otherwise 401). `GET /cases` returns only the samples and the cases this device owns or has opened. Any other case gets 404. `POST /cases` requires a PIN and makes the sending device the owner. New `POST /cases/open` takes a case code and PIN; a wrong code or PIN gets the same 404, so codes cannot be tried one by one.
- `frontend/src/api.ts`: a random device key is made once and kept in the browser's localStorage. It is sent as `X-Device-Key` on every request. It is never sent to the AI (the AI calls use only the story text and names). New `openCase()`.
- `frontend/src/screens/ConfirmScreen.tsx`: a PIN field (4 to 6 digits) is required before saving. The PIN is never shown again after saving.
- `frontend/src/screens/CasesScreen.tsx`: an "Open a case saved on another phone" form (case code and PIN).
- `tests/test_device_access.py` (new, 11 tests): one device cannot see or read another device's case; samples are visible to all; no key gives 401; a short key gives 401; the right code and PIN open a case; a wrong PIN or unknown code gives 404 and grants nothing; a PIN that is not 4 to 6 digits gives 422; a case without a PIN gives 422; the PIN and device key are stored as hashes; neither appears in the JSON.
- Existing tests now send the device key and a PIN (`test_case_codes.py`, `test_case_facts.py`, `test_cases_api.py`, `test_draft.py`, `test_explain.py`, `test_frontend_api.py`, `test_sent_and_custody.py`).
- `frontend/src/api.test.ts`: the header is sent on every call, and `openCase` posts to `/cases/open` without a device key in the body.
- `tests/conftest.py`: the Postgres clean-up also empties `case_access`, which references `cases`.

**How it was tested:**
- `python -m pytest -q` on SQLite: **194 passed**.
- `POSTGRES_URL=postgresql://casewatch:casewatch-test@127.0.0.1:5432/casewatch_test python -m pytest -q` against local PostgreSQL 16: **192 passed, 2 skipped** (the two SQLite-only migration tests).
- `npx tsc --noEmit` and `npx vitest run` in `frontend/`: **18 passed** (4 files).
- `npm run build`: passes; `frontend/dist` rebuilt.

**Not tested:** in a real browser on two phones, and on the deployed Vercel site (which needs this branch merged and deployed). The device key is kept in localStorage, so a family who clears site data loses access to their own cases unless they open them again with the code and PIN.

**Result:** worked locally (both databases, plus the frontend tests). Not yet checked in a browser.

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none saved to the repository_

### Bug 3: today's date (Africa/Lagos) goes to Gemini

**Time:** Thu 23:20 UTC

**Prompt I gave the agent:**

```
Fix these bugs found in live testing: 1. GET /cases must return only cases owned by this device's helper key (see the case code + PIN plan). Never return all cases. 2. Check whether SQLite resets on Vercel cold starts. If it does, move to Turso or Vercel Postgres. 3. Send today's date (Africa/Lagos) to Gemini so 'Monday night' becomes a real date. 4. Add place_of_arrest, and don't copy the arrest place into place_held. 5. Use Africa/Lagos for 'today' in the clock. 6. Only show 'Clinic workspace' when the helper is a lawyer or NGO. Add a test for each, and log them in BUILD_LOG.md under 'Bugs found by testing'.
```

**What the agent produced:**
- `app/rules.py`: `lagos_today()` gives today's date in Africa/Lagos. All date maths stays in this file.
- `app/ai.py`: when no date is given, the date sent to Gemini is `rules.lagos_today()`. Bug 3 itself (sending the date) was already in PR #13; this change makes that date the Lagos date.
- `requirements.txt`: `tzdata`, so the zone name works on Vercel.
- `tests/test_lagos_today.py` (new): times either side of UTC midnight give the Lagos date; a time in another zone is converted.
- `tests/test_extract.py`: the date sent to Gemini is the Lagos date when none is given.

**How it was tested:**
- `python -m pytest -q` (SQLite): **206 passed**.
- Local PostgreSQL 16: **204 passed, 2 skipped**.
- A live Gemini call was not made in this entry.

**Result:** worked (in tests). Open: the conflict with CLAUDE.md. "Monday night" becoming a date is the AI resolving a date, which CLAUDE.md does not allow. The result is shown on the confirm screen for the family to check.

**What I changed myself:** _[Abdulsamad to fill in]_

### Bug 5: "today" in the clock is the Lagos date

**Time:** Thu 23:20 UTC

**Prompt I gave the agent:** the same prompt as Bug 3.

**What the agent produced:**
- `app/main.py`: the clock, explain and draft routes use `rules.lagos_today()` when no `today` is given. The server's date was used before, which is UTC on Vercel.
- `tests/test_cases_api.py`: the default-date test now checks the Lagos date, using a fixed date.
- `tests/test_lagos_today.py`: see Bug 3.

**How it was tested:** the same runs as Bug 3 (206 SQLite, 204 Postgres, 2 skipped).

**Result:** worked (in tests).

**What I changed myself:** _[Abdulsamad to fill in]_

### Bug 6: "Clinic workspace" only for a lawyer or NGO

**Time:** Thu 23:20 UTC

**Prompt I gave the agent:** the same prompt as Bug 3.

**What the agent produced:**
- `frontend/src/lib/clinic.ts`: `isClinicHelper()` is true only for `lawyer` and `ngo`.
- `frontend/src/screens/CasesScreen.tsx`: the "Clinic workspace" label is shown only when at least one listed case has a lawyer or NGO helper. Before, it was always shown.
- `frontend/src/lib/clinic.test.ts` (new): true for lawyer and NGO; false for every other relation, and when unknown.

**Interpretation:** the helper is chosen per case on the Start screen, and there is no per-device helper. So the label follows the cases in the list. If the label should follow the helper on this device instead, that needs a choice of helper that is saved on the device.

**How it was tested:** `npx vitest run`: **20 passed**. `npm run build` passes.

**Result:** worked (in tests). Not checked in a browser.

**What I changed myself:** _[Abdulsamad to fill in]_

### Bug 2: still open

The SQLite file is in `/tmp` on Vercel, so it resets. Postgres storage is in place (Task 30). The Vercel project still needs its Postgres database connected, then a redeploy.

### Bug 4 (place of arrest)

Done in Task 28 (PR #13, not yet merged). This branch includes it.


---

### Day phrases become dates, and the place fields are saved

**Time:** Fri 00:30 UTC

**Prompt I gave the agent:**

```
fix te voice to be able to capture days as date like last week monday tis week monday yesterday and fix te place eld as well and alos te searc were people can searc for tere case if maybe tey lost tere device too add it the
```

This entry covers the first two parts. The search for a lost device is not built yet (see below).

**What the agent produced:**
- `app/rules.py`: `resolve_day_phrase()` turns "today", "yesterday", "last night", "two days ago", "this week Monday", "last week Monday", "last Tuesday", "Monday night" and "Monday wey pass" into dates, counting from today in Africa/Lagos. Weeks start on Monday. A weekday on its own means the most recent one before today. `find_arrest_day()` looks first in sentences that mention an arrest, so "court on Thursday" does not replace the arrest day.
- `app/ai.py`: the model no longer works out weekdays or receives today's date (CLAUDE.md: the AI never calculates dates). If it gives no arrest date, the code fills it from a day phrase in the story and adds a warning to check it. This applies on the sample path too.
- Place fields: "Place of arrest" is now an input on the confirm screen and is saved. It was shown as information only. "Place held" was not saved at all; it is now saved as its own field. The two are kept apart.
- Tests: `tests/test_day_phrases.py` (resolution, weeks, year end, unknown phrases, arrest sentence preference), `tests/test_place_of_arrest.py` (save, return, kept apart, optional, length), and the extraction tests were rewritten for the new rule.

**Also merged into this branch:** PR #13 (`claude/extract-today`) and `claude/today-lagos-clinic` (which includes PR #17, device access, and the Lagos date). Conflicts were in `BUILD_LOG.md`, `frontend/dist`, `app/models.py` and `frontend/src/api.test.ts`. Both sides were kept. The merge left duplicate lines in `app/models.py` and a missing closing line in `api.test.ts`; both were fixed by hand.

**How it was tested:**
- `python -m pytest -q` (SQLite): **253 passed**.
- Local PostgreSQL 16: **251 passed, 2 skipped**.
- `npx vitest run`: **27 passed**. `npx tsc --noEmit` and `npm run build`: pass.
- No live Gemini or YarnGPT call was made.

**Not done:** the lost-device search. There are several ways to build it and each has a privacy and security trade-off (see the question in the reply).

**Result:** worked in tests. Not checked in a browser.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Forgotten code or PIN: show them once, and say what happens if both are lost

**Time:** Fri 00:45 UTC

**Prompt I gave the agent:**

```
for te sms leave it as demo for te forget pin do it and for te private key make it srare able
```

**What the agent produced:**
- `frontend/src/screens/ConfirmScreen.tsx`: after saving, a "Write these down" screen shows the case code and the PIN once, with a note that a lost PIN cannot be recovered and that losing both means the case cannot be opened on a new phone. The family continues with "I have written them down".
- `frontend/src/screens/CasesScreen.tsx`: the open-a-case form has a "Forgot the code or the PIN?" note.
- SMS recovery: left as a demo, as asked. No phone number is stored and no SMS is sent. Nothing was built for it.
- Private key: not changed in this entry. Making it secure needs changes to how every request is signed and checked. A plan was given, and it waits for approval.

**How it was tested:** `npx tsc --noEmit`: no errors. `npx vitest run`: **27 passed**. `npm run build`: passes. Not checked in a browser.

**Result:** worked in tests (frontend only). No server change in this entry.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Offices to contact: courts, Correctional Service and police in Kwara

**Time:** Fri 01:10 UTC

**Prompt I gave the agent:**

```
b  (option b: the agent looks up official sources for the contact list)
```

**What the agent produced:**
- `data/contacts.json`: three offices, each with a source link and the date checked: Kwara State High Court, Ilorin; Kwara State Police Command headquarters, Ilorin; Oke-Kura Custodial Centre (medium security), Old Ilorin.
- `app/main.py`: `GET /contacts` returns the list. No key is needed.
- `frontend/src/screens/ActionScreen.tsx`: an "Offices to contact" section, with addresses, the source, and a "Call" link only when a phone number is confirmed.
- `tests/test_contacts.py`: every office has a source and a check date; phones are empty or in a real format; ids are unique; the route works without a key.

**What was not found, and why no phone numbers are in the file:** web searches found no verified phone number for any of the three offices. Two sources give different addresses for the High Court, so both are noted. The Correctional Service command headquarters was not found. Numbers were not guessed. Each phone needs someone to call the office and confirm it before it is added.

**How it was tested:** `python -m pytest -q` (SQLite): **259 passed**. Local PostgreSQL: **257 passed, 2 skipped**. `npx vitest run`: **27 passed**. `npx tsc --noEmit` and `npm run build`: pass.

**Result:** worked in tests. Phones and the High Court address still need checking.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### The whole website in Igbo, Hausa and Yorùbá (with English)

**Time:** Fri 02:00 UTC

**Prompt I gave the agent:**

```
Families choose Igbo, Hausa or Yoruba or English from the header, and the choice is kept on the device. It's separate from the Listen choice. Every screen moves into translation files, with English as the source. The AI explanations are translated too. Law quotes stay word for word in English, and the code checks that before showing a translation. My translations will be marked for a native-speaker check. Families shouldn't rely on them until a fluent speaker has reviewed them. start
```

**What the agent produced:**
- `frontend/src/i18n/`: the language choice (saved on the device, English by default), the translator with `{values}`, a language context, and one translation file per part of the site: shared (`messages.ts`), start and flow (`flow.ts`), confirm (`confirm.ts`), clock and status labels (`clock.ts`), law and Listen (`law.ts`), action and offices (`action.ts`), cases (`cases.ts`).
- Header: a language picker. Every screen, the navigation, the step bar, the footer, the status labels, the six clock steps and their summaries, the dates' wording and the errors on screen read their text from these files.
- Explanations: `GET /cases/{id}/deadlines/{rule}/explain?lang=` asks Gemini for the explanation in the chosen language. Every phrase in double quotes in the translation must be found word for word in `/laws`. If a phrase is not found, the English explanation is shown with a note in that language. The notice "This is guidance, not legal advice." is kept in English in every language.
- Tests: `src/i18n/messages.test.ts` checks that each translation has every English text, keeps the same `{placeholders}`, and has no empty text. `tests/test_explain.py` adds five tests for the translated explanation, including a translation that changes a law quote (falls back to English) and an unknown language (422).

**Not translated (still English):**
- The letter drafted for an office. It is sent to a court or an agency, so it stays in English.
- The notes that come with the office contacts and the backend's warnings and labels, such as the scope note for the Act and the "unverified" note on a rule. They are in `data/contacts.json` and `app/`.
- Month names: dates keep English abbreviations (Mar, Jun) in every language.

**All Igbo, Hausa and Yorùbá texts are drafts written without a native-speaker review.** They are marked in each file. Families should not rely on them until a fluent speaker has checked them.

**How it was tested:**
- `python -m pytest -q` (SQLite): **264 passed**. Local PostgreSQL 16: **262 passed, 2 skipped**.
- `npx vitest run`: **41 passed** (13 of them check the translations). `npx tsc --noEmit` and `npm run build`: pass.
- Not checked in a browser, and no live Gemini call was made.

**Result:** worked in tests. Needs a browser check and a native-speaker review.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Complaint chat: anyone can describe a complaint and be pointed to the right office

**Time:** Fri 03:00 UTC

**Prompt I gave the agent:**

```
Yes, build it this way: 1. Save nothing. The chat clears when the page closes. Log no complaint text on the server. 2. Look up official sources for each office and add only contacts you can confirm, with the source URL in the code. Include Kwara offices: the Kwara State Chief Judge, the Kwara Ministry of Justice / Attorney-General, the Kwara State Police Command, and Legal Aid Council Kwara. Mark anything unconfirmed as unconfirmed. 3. Add the emergency number only from an official source. 4. If the complaint involves someone held by police or in custody, show an 'Open a detention clock' button that starts a case with the story filled in. 5. The chat can draft a complaint letter for the chosen office, but must never say it has sent or filed anything. 6. Tests: names are replaced before Gemini; nothing is stored; the disclaimer is always shown; the custody case shows the clock button. Keep it small. Log it in BUILD_LOG.md as a new task.
```

**What the agent produced:**
- `data/complaint_offices.json`: six offices with what they handle, how to complain, the address or email where one was found, the source URL, and the date checked. Status is `unconfirmed` for all six: no phone number is listed for any of them, because none was confirmed on an official page. The Police Complaints Response Unit link comes from a secondary source, and the file says so. The emergency number is 112, from the NCC (`ncc.gov.ng`). The NCC says 112 is still being rolled out, so the file says coverage in each state is not confirmed. An NHRC entry was removed: no source was checked for it.
- `app/complaints.py`: the chat and the letter drafts. Names are replaced before anything goes to Gemini. The AI may name only offices from the file, by id. It is given no law text, so it cannot name a law. Replies and letters carry the notice. Letters always start with "DRAFT, NOT SENT". Nothing is written to the database, a file or a log.
- `app/main.py`: `GET /complaints/offices`, `POST /complaints/chat` (the page sends the earlier messages with each turn), `POST /complaints/letter`.
- `frontend/src/components/ComplaintChat.tsx`: a "Make a complaint" button on every screen. The panel keeps the chat only while it is open. Each office shows its status, source and date checked. The "Open a detention clock with this story" button appears only when the person may be held, and it fills the start screen with their messages and names.
- `frontend/src/lib/complaints.ts`: the rule for showing the clock button, and the splitting of names and messages.
- Translations of the chat text in all four languages (drafts, marked for native review).

**What was not confirmed:** every office is marked unconfirmed, so no phone numbers are shown. The Kwara Chief Judge, the Kwara Police Command and the Kwara Ministry of Justice have no official contact page found. Coverage of 112 in Kwara is not confirmed. The Police Complaints Response Unit page was not opened.

**How it was tested:**
- `python -m pytest -q` (SQLite): **285 passed**. Local PostgreSQL 16: **283 passed, 2 skipped**.
- The complaint tests (21) cover names replaced before Gemini in the message, the chat history and a letter (the check compares the whole payload); nothing stored (the database is not called, and no file is written); the disclaimer on every reply and letter, with and without a key; the custody flag from the words and from the model; invented offices dropped; every office has a source and an unconfirmed office has no phone; letters always marked as not sent; unknown office and language refused.
- `npx vitest run`: **45 passed** (4 of them check the clock-button rule). `npx tsc --noEmit` and `npm run build`: pass.
- Not checked in a browser, and no live Gemini call was made.

**Result:** worked in tests. Needs a browser check and the offices' contacts confirmed by phone or on their official pages.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Bug: the live test story gave four fields as "Not sure" or empty

**Time:** Fri 04:00 UTC

**Prompt I gave the agent:**

```
Live test with the Tunde sample story: extraction missed 4 fields. Fix the Gemini prompt and schema so that: 1. arrest_time is extracted ('around 10pm' → 22:00); 2. the first court appearance ('took him to the Magistrate Court on 4 December') fills police_bail_or_court_date, kept separate from the next court date; 3. 'he is still inside' → still_on_remand = yes; 4. 'nobody has asked the court to extend the remand' → remand_extended = no. Keep 'Not sure' only when the story really doesn't say. Add this story as a test fixture with the expected fields, and make sure the next court date is never used as the first court appearance. Log it in BUILD_LOG.md under 'Bugs found by testing'.
```

**The story was not put in the repository.** The live-test story names a real family, a real officer and a real arrest. CLAUDE.md says real names and case details must not go into code, tests or seed data. The fixture (`sample-story-5` in `data/sample_stories.json`) has the same facts with made-up names and places: "Ope Example", "Segun Example", "Sgt. Test", "Market junction", "Market Road police division", "Old Town". A test checks that the real names are not in it.

**What the agent produced:**
- `app/ai.py`: ten fields instead of six. New: `arrest_time` (HH:MM, checked), `police_bail_or_court_date` (the FIRST court appearance), `still_on_remand` and `remand_extended` (yes or no, checked). The prompt gives a rule for each. "Use null only when the account does not say." The model is sent a response schema naming every field, and yes/no fields accept only "yes" or "no".
- Safeguard: if the first court date is on or after the next court date, the first one is left empty with a warning, so the next date is never used as the first.
- `data/sample_stories.json`: the four existing samples get the new fields (empty). The fixture is added with the expected fields.
- `frontend/src/App.tsx` and `types.ts`: the new fields are copied into the confirm form. A yes/no answer the story does not give stays "Not sure".
- Tests (`tests/test_extract.py`): the fixture gives every expected field through the model path and the sample path; the first and next court dates stay separate; the next date given as the first is dropped; the prompt has each new rule; the schema is sent; an invalid time, a made-up yes/no value, and a null answer are handled.

**How it was tested:**
- `python -m pytest -q` (SQLite): **300 passed**. Local PostgreSQL 16: **298 passed, 2 skipped**.
- `npx vitest run`: **45 passed**. `npx tsc --noEmit` and `npm run build`: pass.
- Not run against the live Gemini model. The model-side tests use a stub that returns the expected fields. So the live behaviour is not proved: the prompt and schema must be checked on the live site with a made-up story.

**Result:** worked in tests. The live model still needs a check.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Bug: Listen does not work on the live site

**Time:** Fri 05:00 UTC

**Prompt I gave the agent:**

```
The Listen button doesn't work on the live site. Check the /voice request in production: confirm the YarnGPT key is read from the environment, log the status code YarnGPT returns (without logging the key), and show the user a clear message if it fails ('Voice isn't available right now'). If it times out, use the /tts/prepare streaming ticket so audio starts quickly. Add a test with YarnGPT mocked. Log it in BUILD_LOG.md.
```

**What I could and could not check:** the live site cannot be reached from this sandbox, and the sandbox has no YarnGPT key. So the production request was not seen. The code was checked instead.

- The key is read from `YARNGPT_API_KEY` in the environment on every request (`app/voice.py`). A test confirms that a key changed in the environment is the one sent.
- The Listen flow already uses the `/tts/prepare` ticket: the server gets a ticket, and the audio element plays `stream_url`. That was kept.

**What the agent produced:**
- `app/voice.py`: `/tts/prepare` has a 12-second timeout. A timeout returns 504 with "Voice took too long to answer." Any other failure logs the HTTP status and YarnGPT's error code (for example `HTTP 402 (QUOTA_EXCEEDED)`). The key is never logged. `VoiceError` keeps the code.
- `frontend/src/screens/LawScreen.tsx`: a failed Listen, or audio that will not load, shows "Voice isn't available right now." The technical reason stays out of the family's view.
- `frontend/src/i18n/law.ts`: the message in all four languages (drafts for review).
- `tests/test_voice.py`: a timeout gives 504 and no key; a 402 is logged with its status and code and without the key; a timeout is logged without the key; the key is read from the environment; a missing key gives 503.

**How it was tested:**
- `python -m pytest -q` (SQLite): **314 passed**. Local PostgreSQL 16: **312 passed, 2 skipped**.
- `npx vitest run`: **45 passed**. `npm run build`: passes.
- All YarnGPT calls are mocked. No real call was made.

**Result:** the code paths are tested. The live cause is still unknown. The production logs will now show the status and code of any failure, so the next Listen attempt will show what YarnGPT returned.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Bug: YarnGPT requires a voice on every Listen request (found by calling the API directly)

**Time:** Fri 07:00 UTC

**Prompt I gave the agent:**

```
Listen fails on the live site: our /voice/tts returns 422 'request validation failed (INVALID_INPUT)' from YarnGPT, for every language. Found the Listen bug with a direct test. YarnGPT /tts/prepare returns 422 with details.errors: [{type: 'missing', loc: ['body','voice'], msg: 'Field required'}]. The voice field is required on the live API, even though the docs say it's optional. Fix: always send a voice. For 'Default voice', fetch GET /api/v1/voices and use the voice marked default: true. If none is marked, use the first voice in the list. Cache the list so we don't fetch it on every click. Update the mocked test so the body always includes voice. Deploy and test Listen on the live site. In BUILD_LOG.md, log that I found the cause by calling the API directly from PowerShell.
```

**How the cause was found:** the owner called YarnGPT's `/api/v1/tts/prepare` directly from PowerShell, with the key from the environment. The reply was `422` with `details.errors: [{type: 'missing', loc: ['body','voice'], msg: 'Field required'}]`. So the `voice` field is required on the live API, even though the public docs say it is optional. This is the cause of the `INVALID_INPUT` error on the live site.

**What the agent produced:**
- `app/voice.py`:
  - Every request to `/tts/prepare` includes a `voice`. For Default voice, the voice marked `default: true` is used. If none is marked, the first voice in the list is used. If the list is empty, the answer is 503.
  - The voice list from `GET /api/v1/voices` is cached for one hour, so each Listen click does not fetch it again.
  - A timeout while fetching the list gives the same clear 504 as a prepare timeout, and it is logged.
  - The voice ID check now accepts an empty voice as "not chosen".
- `tests/test_voice.py` (YarnGPT mocked):
  - The body always includes `voice`, and for Default voice it is the marked default (`umar` in the fake list).
  - When no voice is marked, the first is used.
  - The voice list is requested once across three clicks.
  - The timeout tests serve the voice list too.
  - The key and request checks look at the prepare request only.

**Not done by the agent:** deploying and testing Listen on the live site. The agent cannot reach the live site or deploy. That check is for the owner after the PR is merged.

**How it was tested:**
- `python -m pytest -q` (SQLite): **314 passed**. Local PostgreSQL 16: **312 passed, 2 skipped**.
- `npx vitest run`: **45 passed**. `npm run build`: passes.
- All YarnGPT calls mocked. No real call was made.

**Result:** the fix is tested with the mocked API. It is not yet shown to work on the live service.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Feature: "Coming up" alarm for the deadline due within 48 hours

**Time:** Fri 09:00 UTC
### Bug: case codes were guessable (KW-0001, KW-0002, ...)

**Time:** Fri 08:00 UTC

**Prompt I gave the agent:**

```
Find the next deadline due within 48 hours. Show a 'Coming up' alarm at the top of the clock: what ends, when, and the one action to take. Gemini writes it in the chosen language, using only the law text in /laws.
```

**What the agent produced:**
- `app/rules.py`: `next_within_48_hours()` picks the earliest deadline that is due soon or upcoming and ends today or tomorrow. Deadlines are whole dates, so "within 48 hours" means today or tomorrow. A deadline on the day after tomorrow can be up to 72 hours away, so it is not included. Met, passed and unknown deadlines are never picked.
- `app/coming_up.py`: Gemini writes two short sentences, "what" and "action", in the chosen language. It is given the deadline date and the rule's law quote from `/laws`. The date is taken from the rules, not from the AI. Any phrase the AI puts in double quotes must match the `/laws` text word for word. If the law text is not in `/laws`, or the reply cannot be checked, the alarm shows the date and the generic action ("Ask legal aid about this date today."), with no AI text. Without a key, the alarm is labelled as a sample.
- `app/main.py`: `GET /cases/{id}/coming-up?lang=` (only for the owner's device; 404 otherwise). It returns `coming_up: null` when no deadline ends in that window.
- `frontend/src/screens/ClockScreen.tsx`: the alarm sits at the top of the clock. It shows what ends, the date, whether it ends today or tomorrow, and the one action. It is translated into the four site languages (drafts for review).

**Found while testing:** the remand rule's quote (`acja_s296_remand_14_days`) is not found word for word in `/laws`. This is one of the quotes already marked as not yet checked. So for that rule the alarm shows only the date and the generic action. The tests put the law text into the index for their own run only; the real `/laws` file is not changed.

**How it was tested:**
- `tests/test_coming_up.py` (11 tests, Gemini stubbed): the earliest of today or tomorrow is chosen; two or more days away, passed, met and unknown are not chosen; no alarm when nothing is due in the window; the alarm carries the rule's date and days left; a case with no verified law text shows only the date and the generic action; a verified law text without a key gives a labelled sample; Gemini's words come back in the chosen language and the law text is what the AI is given; invented words fall back to the generic action; a reply missing a part falls back; another device gets 404; an unknown language is refused.
- `python -m pytest -q` (SQLite): **330 passed**. Local PostgreSQL 16: **329 passed, 2 skipped**.
- `npx vitest run`: **45 passed**. `npx tsc --noEmit` and `npm run build`: pass. `pyflakes` is clean.
- Not run against the live Gemini model, and not checked in a browser.

**Result:** worked in tests. The live model still needs checking.
Random case codes. KW-0001 can be guessed now that codes and PINs open cases. It's a short fix: "Make case codes random and non-sequential (format KW-XXXX-XX, no O/0 or I/1), keep existing codes working, add a test."
```

**What the agent produced:**
- `app/models.py`: `random_case_code()` makes codes such as `KW-7FQ3-X2`, using `secrets`. The alphabet leaves out O, 0, I and 1. `next_case_code()` tries a random code until it finds one no stored case uses, up to 10 times, and raises an error rather than reuse a code.
- Older `KW-NNNN` codes are not changed. The open route still matches them exactly, and a test checks that `KW-0001` still opens its case.
- `frontend/src/screens/CasesScreen.tsx`: the open-case placeholder shows `KW-XXXX-XX`.
- `tests/test_case_codes.py`: the new format; codes are not sequential; the alphabet has no O, 0, I or 1; a collision is retried; the server gives up rather than reuse a code; an older code still opens; a code the client sends is kept.

**How it was tested:**
- `python -m pytest -q` (SQLite): **321 passed**. Local PostgreSQL 16: **320 passed, 2 skipped**.
- `npx vitest run`: **45 passed**. `npx tsc --noEmit` and `npm run build`: pass.
- `pyflakes` on `app` and `tests`: clean.

**Result:** worked in tests. Codes that were already issued keep working.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Bug: a new case still gets KW-0002 on the live site

**Time:** Fri 10:00 UTC

**Prompt I gave the agent:**

```
Live test after deploy: a new case still gets KW-0002, so codes are still sequential in production. Find where case_code is created for new cases in the live path (including the Postgres/Neon path, not only SQLite), and use a cryptographically random code (secrets module), format KW-XXXX-XX, alphabet without O/0/I/1, retrying on a collision. Add a test that creates 20 cases and checks no two codes are sequential. Log it in BUILD_LOG.md.
```

**Cause:** the random-code change (PR #29) had been written, but it was never merged. `main` still had the sequential `next_case_code()`, so production kept giving KW-0002.

**Where codes are created in the live path:** `POST /cases` in `app/main.py` calls `models.next_case_code(conn)` when no code is sent. `next_case_code` runs the same SQL on SQLite and on Postgres (Neon), with the wrapper that turns `?` into `%s`. Both paths use the same function, and the Postgres path is covered by the test run.

**What the agent produced:**
- PR #29 is merged into `main` after this entry. It contains:
  - `random_case_code()` in `app/models.py`: makes codes such as `KW-7FQ3-X2` with `secrets.choice`. The alphabet has no O, 0, I or 1.
  - `next_case_code()`: tries a random code until none of the stored cases uses it. It tries up to 10 times and raises an error rather than reuse a code.
- `tests/test_case_codes.py`:
  - creating 20 cases gives 20 different codes, all in the format, none sequential (checked by reading each code as a base-36 number);
  - the code is made with the `secrets` module (the test wraps `secrets.choice` and checks the alphabet it is given);
  - a collision is retried; the server gives up rather than reuse a code;
  - an older `KW-0001` still opens its case.

**How it was tested:**
- `python -m pytest -q` (SQLite): **323 passed**. Local PostgreSQL 16: **322 passed, 2 skipped**.
- `pyflakes` is clean.
- The Postgres run covers the Neon path. Not run on Neon itself.

**Result:** worked in tests. Production needs a redeploy from `main`, and then a new case should get a random code.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Feature: Remand alarm: deadlines within 48 hours, counted from 00:00 Lagos

**Time:** Sat 10:59 UTC

**Prompt I gave the agent:**

```
Build the Remand Alarm feature end to end.

1. For each case, check every deadline from rules.json. If any deadline is within 48 hours from now, mark it as 'Coming up'.
2. On the case clock screen, show a yellow 'Coming up' alert for deadlines within 48 hours, above the red 'Passed' alerts. The alert says what deadline is approaching and when, in plain language written by Gemini in the user's chosen language (Pidgin, Yoruba, Hausa, Igbo, or English).
3. The alert includes a draft request letter for that specific deadline (e.g. 'Application for arraignment before the 14-day remand limit expires on [date]').
4. Add an endpoint GET /alarms/check that scans all cases and returns which ones have deadlines coming up within 48 hours. This is what a future SMS notification would call.
5. For the demo: change the sample case so the remand_order_date is 2026-12-07 (12 days ago). That way the 14-day first remand review deadline (2026-12-21) is 2 days from now, and the alarm fires.
6. Write tests: a case with a deadline in 47 hours triggers the alarm, a case with a deadline in 49 hours does not, a case with a passed deadline shows 'Passed' not 'Coming up'.
7. Log everything in BUILD_LOG.md.
```

Answer to the open question (what "within 48 hours" counts from):

```
(00:00, Lagos)
```

Then:

```
once you are done merge all openn pr
```

**Correction to an earlier answer:** I said the remand deadline was 46 hours away from 10:00 on 19 December. That was wrong. The deadline is 00:00 on 21 December, Lagos time, so from 10:00 on 19 December it is **38 hours** away.

**What the agent produced:**
- `app/rules.py`: deadlines are counted in hours from 00:00 Africa/Lagos on the deadline date. `coming_up(results, now)` keeps deadlines that have not passed and are 48 hours or less away, soonest first. Met and unknown deadlines are never listed.
- `app/coming_up.py`: for each one, the date, the hours left, and one action. Gemini writes the words in the chosen language, and every quoted phrase must appear in the law text in `/laws`. If the law text is not there (the remand rule's quote is not word-for-word in `/laws`), the alarm shows the date and a general action only. Each alarm also has a draft request letter, marked as a draft and not sent, with placeholders.
- `app/main.py`:
  - `GET /cases/{case_id}/coming-up?now=&lang=`: device-scoped, returns a list.
  - `GET /alarms/check?now=`: for the future SMS step. It needs the header `X-Alarm-Token` equal to the `ALARM_CHECK_TOKEN` setting (503 if the setting is missing, 401 if the token is wrong). It returns only case codes and deadline dates and hours, with no names, no letters and no AI.
- `data/sample_cases.json`: SAMPLE-001 `remand_order_date` is now 2026-12-07. The old review date (2026-09-15) was before it, so it was cleared; the court date (2026-10-15) is unchanged.
- `app/seed.py`: the demo sample rows in the database get the new remand date.
- `vercel.json`: `/alarms` is sent to the backend.
- `frontend/src/api.ts`: `getComingUp` returns a list, with `hours_left` and `letter`.
- `frontend/src/screens/ClockScreen.tsx`: a yellow "Coming up" alert for each deadline, above the red Passed alerts. It shows the hours left, the action and the draft letter with a Copy button.
- `frontend/src/i18n/coming.ts`: new strings in all four languages (drafts for native review).
- `frontend/src/routes.test.ts`: `/alarms/check` is the only backend route the browser does not call, because it needs a secret token. The test lists it as an exception with the reason.
- `tests/test_coming_up.py` (rewritten for hours) and `tests/test_models.py` (sample remand status is now "due soon").

**How it was tested:**
- Deadline in 47 hours (from 01:00 on 19 December): triggers the alarm. Deadline in 49 hours (from 23:00 on 18 December): no alarm. Passed (10:00 on 21 December): shown as Passed, not Coming up.
- `python -m pytest -q` (SQLite): **342 passed, 1 skipped**.
- `POSTGRES_URL=... python -m pytest -q` (local PostgreSQL 16): **341 passed, 2 skipped**.
- `python -m pyflakes app tests`: clean.
- `cd frontend && npx tsc --noEmit`: clean. `npx vitest run`: **45 passed**. `npm run build`: built, and `frontend/dist` is rebuilt.

**Result:** worked in tests. Not checked on the live site, and the Gemini wording has not been checked against a real key.

**What I changed myself:** _[Abdulsamad to fill in]_

---

### Fix: findings from the code review (alarm window, SMS check, voice, PIN, rate limits)

**Time:** Sat 11:16 UTC

**Prompt I gave the agent:**

```
fix all
```

**Note on the first finding:** the owner was asked whether the deadline should end at 00:00 on the day or stay open until the day ends. No answer came, so the agent kept the warning up for the whole deadline day. That matches the clock, which shows a deadline as "due soon" on that day. This can be changed back in one place: `deadline_day_ends()` in `app/rules.py`.

**What the agent produced:**
- **Deadline-day mismatch (confirmed by running it):** the alarm stopped at 00:00 on the deadline day while the clock still said "due soon". The alarm now stays up until 00:00 the next day, and shows "ends today" on the day. `app/rules.py`, `app/coming_up.py`, `frontend/src/screens/ClockScreen.tsx`.
- **`/alarms/check` returned case codes:** it now returns the internal case id. The code is half of the open-case login, so the SMS service no longer receives it. `app/main.py`.
- **Voice and complaint routes spent money without limits:** `/voice/tts` and `/voice/transcribe` now need the device key (the page always sends it). New per-client limits (in-memory, per server instance) on `/cases/extract`, `/voice/tts`, `/voice/transcribe`, `/complaints/chat` and `/complaints/letter`, answered with 429. `app/ratelimit.py`, `app/main.py`.
- **Hours shown as 0 for 30 minutes:** the hours are now rounded up, so half an hour shows as 1. Negative values are never shown. `app/coming_up.py`.
- **Alerts from the previous case flashed on a case switch:** cleared when the case changes. `frontend/src/screens/ClockScreen.tsx`.
- **A lock that had run out re-locked on one wrong PIN:** the failure count is reset when a lock expires, so the case gets a fresh set of five tries. `app/main.py`.
- **Date for the alarm followed the offset given, not Lagos time:** the date is now the Lagos date. `app/main.py`.
- **Not changed:** the PIN lock is per case, so someone who knows the case code can lock the family out for 15 minutes. Fixing that needs a per-device lock, which means a schema change. This needs a decision.

**How it was tested:**
- `python -m pytest -q` (SQLite): **350 passed, 1 skipped**.
- `POSTGRES_URL=... python -m pytest -q` (local PostgreSQL 16): **349 passed, 2 skipped**.
- `python -m pyflakes app tests`: clean.
- `cd frontend && npx tsc --noEmit`: clean. `npx vitest run`: **45 passed**. `npm run build`: built.
- New tests: the alert on the deadline day and its end; rounding; the Lagos date for a UTC-5 time; a lock that has run out; 429 after ten complaint letters; voice routes refused without a device key; the limiter's window.
- Not run: live Gemini and YarnGPT calls.

**Result:** worked in tests. Not deployed. The rate limits count per server instance, so on Vercel they are a brake, not an exact quota.

**What I changed myself:** _[Abdulsamad to fill in]_

---

## Mistakes the agent made that I caught

The judges want to see that I checked the agent's work. Record each real mistake here.

| Task | What the agent got wrong | How I found it | How it was fixed |
| --- | --- | --- | --- |
| 2 | The ACJA s.296 rule had empty `applies_when`, so it ran for every case. Any case with no remand order got an extra `unknown` result. 12 tests failed. | Pytest output on the first run | Added a `"*"` condition meaning "fact must be present", set the ACJA rule to require `remand_order_date`, and re-ran: 24 passed. |
| 5 | The s.296(5) rule's note said it applies only after an extension, but its `applies_when` only checks `still_on_remand`. The law applies it after any show-cause hearing. | Re-reading the rule against the key-sections summary in task 6 | Note rewritten to match the rule and the law. |
| 6 | Adding the s.15(2) rule gave a second result for every case with an arrest date, so 13 tests that unpacked a single result failed. I also miscounted the expected ACJA rules (9, not 8). | Pytest output on the first run; count assertion failure | Custody tests now select the custody rule by ID; count corrected to 8. Re-run: 46 passed. |
| 4 | The Task 4 prompt in this log was a paraphrase ("Read the uploaded ACJA 2015 files…"), not the message copied exactly as CLAUDE.md requires. | Re-checking the log entries against CLAUDE.md after Task 6 | Prompt field replaced with the exact @-mentions the user sent. |
| 5 | The new test `test_no_chain_rules_when_no_longer_on_remand` expected only the first-order rule. The custody rule also ran (custody case, no arrest date, so `unknown`). First run: 1 failed. | Pytest output on the first run | Test now checks that no chained s.296 rule ID appears. Re-run: 41 passed. |
| 6 | A regex used to add the `_custody()` helper also rewrote three remand tests (lines 143, 152, 158) that should not change. | Grep of the changed lines before running the suite | Those three lines reverted to `evaluate(...)`. Re-run: 46 passed. |
| 7 | Before the first run, two tests were wrong: a muddled restore assertion, and a guard test that expected a raise where redaction was actually correct. | Re-reading the test file before running it | Restore test checks full names come back and no codes remain. Guard test now breaks redaction on purpose with monkeypatch to prove the guard raises. |
| 8 | **Privacy bug in task 7's `redact()`:** names were replaced one at a time, so a shared surname was replaced inside another person's full name. "Grace Eze" was redacted first, leaving "Chidi [PERSON-1]" in place of "Chidi Eze". | The story 2 test (two people named Eze) failed on the first run | `redact()` now replaces all full names first, then single name words. Regression test added in `tests/test_privacy.py`. |
| 8 | The test helper that matched the stub's reply to a sample story used plain string replacement, so story 2 (where "Chidi" appears alone) did not match. The stub returned an empty reply. | Failing test output showed `{'arrest_date': None}` for story 2 | Helper now uses the same `redact()` as the app. |
| 12 | A test looked for "[your name]" in the placeholder list, but placeholders are listed without their brackets. 1 failed. | Pytest output on the first run | Test now checks for "your name". Re-run: 147 passed. |
| 11 | The test for the extension rule (`acja_s296_2_extension`) called the endpoint with a plain case. That rule needs `still_on_remand`, which no stored case supplies, so the endpoint returned 404 and the test failed. | Pytest output on the first run | The test calls `explain_rule` directly with a made-up result for that rule. Re-run: 134 passed. The missing `still_on_remand` fact is a gap, not fixed here. |
| 10 | The test for a case with no arrest date expected an empty deadline list. The rules engine correctly lists each applicable rule with status `unknown`. 1 failed. | Pytest output on the first run | Test now asserts that the rules are listed with status `unknown` and no deadline date. Re-run: 120 passed. |

| Bug 1 | `tests/test_case_facts.py`: the list test expected only its own cases, but samples are shared with every device, so 3 sample cases appeared too. | Pytest output on the first run | Test compares only the `SAMPLE-LIST-*` codes. Re-run: 194 passed. |
| Bug 1 | The Postgres clean-up did not empty `case_access`, which references `cases`, so the truncate would fail on Postgres. | Read the schema before the Postgres run | Added `case_access` to the truncate. Re-run on Postgres: 192 passed, 2 skipped. |
| Bug 1 | The hash test called `models.connect()` without a path. Its default path was fixed when the module loaded, so the test read another database. 1 failed. | Pytest output on the first run | Passes `models.DB_PATH`. Re-run: 194 passed. |
| Bug 1 | `import os` was placed above the module docstring, so the docstring was no longer one. | Reading the file | Moved below the docstring. |
| Bug 1 | `deviceKey` was exported from `api.ts`, which made the route-coverage test fail (an exported function with no screen using it). | `npx vitest run` | Made the function private again. Re-run: 18 passed. |
| Bug 3 | The branch for bugs 3, 5 and 6 was first made from `claude/extract-today`, which does not have the device-access work. The first edit matched the wrong number of lines. | Grep output did not match the expected count | Rebuilt the branch on `claude/case-device-access`, merged in PR #13's branch, and resolved the conflicts in `BUILD_LOG.md` and `frontend/dist`. |
| Bug 1 | The frontend test mock in `src/api.test.ts` had a type error. Vitest did not report it; `npm run build` did, because it type-checks test files too. | `npm run build` after the change | Mock arguments typed. The same fix is needed on PR #17's branch. |
| Bug 5 | `test_clock_defaults_today_to_the_server_date` checked the server's date, which this change removes. | Pytest, first run after the change | Test now checks the Lagos date with a fixed date. |
| Complaint chat | `INSTRUCTIONS.format(...)` read the JSON example in the prompt as placeholders, so the first chat call failed. | Pytest, first run | Plain text replacement for the two placeholders. |
| Complaint chat | The name test joined the payload's characters, so the check could never fail. | Reading the test before the run | Compares the whole payload. Checked that the redaction removes the name. |
| Complaint chat | The sample letter's label replaced the "not sent" label. The sample chat reply had no notice. | Pytest, first run | The draft label always comes first; the notice is added to sample replies. |
| Complaint chat | Offices were loaded with `useState` instead of `useEffect`. | Reading the component | Changed to an effect with a cleanup. |

## Testing summary

| Part | How it was tested | Status |
| --- | --- | --- |
| Rules engine (deadlines) | Unit tests with known dates | |
| Story and document extraction | 3+ sample stories and 1 sample document | |
| Law explanations | Checked that every quoted section exists in `/laws` | |
| Request drafting | Read each draft for wrong facts or invented law | |
| Privacy (names to codes) | Checked that no name reaches the AI request | |

## Sample data

All people and cases in this project are made up. No real personal data was used in the code, demo, video or slides.

## For the slide: three best examples

Pick the three entries that best show directing, checking and fixing the agent.

1. _[Prompt → test → fix]_
2. _[Prompt → test → fix]_
3. _[A mistake caught and corrected]_

### Task 31: Supabase MCP server added to the project

**Time:** Mon 19:47 UTC

**Prompt I gave the agent:**

```
1. Add MCP server
Add the MCP server to your project config using the command line.
Code:
File: Code
claude mcp add --scope project --transport http supabase "https://mcp.supabase.com/mcp?project_ref=zhebmnhddwepkhsjkouf&features=docs%2Caccount%2Cdatabase%2Cdebugging%2Cdevelopment%2Cfunctions%2Cbranching%2Cfeedback%2Cnotebooks"

2. Authenticate
After configuring the MCP server, you need to authenticate. Run this in a regular terminal, not an IDE extension.
Details:
Select the supabase server, then Authenticate to begin the flow.
Code:
File: Code
claude /mcp

3. Install Agent Skills (optional)
Agent Skills give AI coding tools ready-made instructions, scripts, and resources for working with Supabase more accurately and efficiently.
Code:
File: Code
npx skills add supabase/agent-skills
```

**What the agent produced:** `.mcp.json` at project scope with a `supabase` HTTP server entry (project ref in the URL, no token). Step 3 (agent skills) not run.

**How I tested it:** Ran `claude mcp add` (succeeded, wrote `.mcp.json`); `claude mcp list` shows `supabase` as "Pending approval" (not yet authenticated). Other servers (arcads, resend, figma) fail to connect because the container proxy blocks their hosts; unrelated to this change.

**Result:** partly worked (config added; authentication not done, because it must run in a regular terminal)

**What I changed myself:** _[Abdulsamad to fill in]_

**Screenshot:** _none_

---

## Progress

One line per task, added as work happens.

| Time | Task | Status |
| --- | --- | --- |
| Fri 12:01 UTC | Task 1: project skeleton from README layout | worked |
| Fri 12:02 UTC | Task 2: rules engine for legal deadlines (24 tests passing) | worked |
| Fri 12:12 UTC | Task 3: SQLite Case model and sample seed (32 tests passing) | worked |
| Fri 12:19 UTC | Task 4: ACJA 2015 text added to /laws; s.296 rule checked (still unverified) | worked |
| Fri 12:24 UTC | Task 5: remaining s.296 steps added as chained rules (41 tests passing) | worked |
| Fri 12:31 UTC | Task 6: ACJA rules from key-sections summary, with quotes (46 tests passing) | worked |
| Fri 12:41 UTC | Task 7: privacy first, names to codes (62 tests passing) | worked |
| Fri 12:48 UTC | Task 8: POST /cases/extract with sample fallback (83 tests passing) | worked |
| Fri 12:57 UTC | Task 9: YarnGPT voice, Listen and Record (108 tests passing; live test not run) | partly worked |
| Fri 14:33 UTC | Task 10: The clock, POST /cases and GET /cases/{id}/clock, samples only (120 tests passing) | worked |
| Fri 22:20 UTC | Task 24: GET /cases includes samples; saved case kept in the frontend if the list lacks it (180 tests passing); hosted database not done | partly worked |
| Fri 22:30 UTC | Task 26: arrest recorded is unknown with the message 'Ask the police station' when no record date (bug 2); 6 of 7 ACJA quotes are not verbatim in /laws (178 Python, 16 frontend tests passing) | worked (quotes open) |
| Fri 22:18 UTC | Task 29: case codes KW-NNNN (bug 5); full flow at 360px run locally (183 Python, 16 frontend tests passing); not yet run on Vercel | partly worked |
| Fri 22:41 UTC | Task 30: Postgres storage (POSTGRES_URL); 183 SQLite and 181 (+2 skipped) Postgres tests passing; case survives a restart locally; Vercel Postgres still to be created | worked (needs Vercel database) |
| Fri 22:02 UTC | Task 23: log of the work after Task 22 (PRs #3 to #8, the committed React build, Vercel fixes, default Gemini model); Vercel site working | worked |
| Fri 20:42 UTC | Task 19: backend serves the React build at / (175 Python tests passing; checked in browser on port 8000) | worked |
| Fri 20:22 UTC | Task 18: typed story on the TypeScript pages with the live Gemini key; fixed direct links and reloads (175 Python, 14 frontend tests passing) | worked (names gap open) |
| Fri 20:11 UTC | Task 17: TypeScript frontend from the Figma Make design, every backend route connected (175 Python, 14 frontend tests passing; browser check at 360px in sample mode) | worked |
| Fri 15:37 UTC | Task 16: React (Vite) frontend in /frontend, 360px checks, Save as sent on server, days in custody (166 Python and 13 frontend tests passing) | worked |
| Fri 15:31 UTC | Decision: React (Vite) frontend in /frontend, planned; docs updated, not built | decided |
| Fri 15:28 UTC | Task 15: typed story to finished draft on a phone-sized browser, live Gemini (159 tests passing; two bugs fixed) | worked |
| Fri 15:06 UTC | Task 14: mobile frontend, four screens, relation stored, samples-only saving (156 tests passing; browser check at 390px) | worked |
| Fri 15:02 UTC | Task 12b: live draft check, Gemini gemini-3.5-flash-lite, one call (found missing ACJA scope note, fixed in Task 13) | worked |
| Fri 15:01 UTC | Task 13: ACJA scope note added to drafts (150 tests passing) | worked |
| Fri 14:59 UTC | Task 12: Draft the request, POST /cases/{id}/actions/draft, AI chooses office from fixed list (147 tests passing; live Gemini not run) | worked |
| Fri 14:49 UTC | Task 11: Explain the law, GET /cases/{id}/deadlines/{rule}/explain, quotes checked against /laws (134 tests passing; live Gemini not run) | worked |
| Thu 23:45 UTC | Voice choice for Listen: the family picks a YarnGPT voice (190 SQLite, 188 Postgres with 2 skipped, 19 frontend tests passing; live YarnGPT not called) | worked in tests (live voice list not checked) |
| Thu 23:55 UTC | Remember the family's Listen language in this browser (23 frontend tests passing) | worked in tests |
| Fri 00:05 UTC | Record in any language: English version of each recording beside the transcript (195 SQLite, 193 Postgres with 2 skipped, 23 frontend tests passing; live YarnGPT not called) | worked in tests (real recording not tried) |
| Fri 22:45 UTC | Task 27: today's date sent with the story; weekdays resolve (Monday night gave 2026-12-14 live; 180 tests passing). Conflicts with CLAUDE.md 'AI never calculates dates' | worked |
| Fri 23:05 UTC | Task 28: place of arrest kept apart from place held (bug 4); sample story tested (183 Python, 16 frontend tests passing; live check OK) | worked |
| Thu 23:12 UTC | Bug 1: per-device case access, device key header, PIN on save, open a case with code and PIN (194 SQLite, 192 Postgres with 2 skipped, 18 frontend tests passing); not yet checked in a browser | worked (browser check and Bugs 2 to 6 still to do) |
| Fri 22:45 UTC | Task 27: today's date sent with the story; weekdays resolve (Monday night gave 2026-12-14 live; 180 tests passing). Conflicts with CLAUDE.md 'AI never calculates dates' | worked |
| Fri 23:05 UTC | Task 28: place of arrest kept apart from place held (bug 4); sample story tested (183 Python, 16 frontend tests passing; live check OK) | worked |
| Thu 23:20 UTC | Bugs 3, 5 and 6: Lagos date to Gemini and in the clock; Clinic workspace only for lawyer or NGO (206 SQLite, 204 Postgres with 2 skipped, 20 frontend tests passing) | worked (Bug 2 still open; no browser check) |
| Fri 00:30 UTC | Day phrases become dates in code (yesterday, last week Monday, this week Monday); place of arrest and place held are saved; merged PR #13, Lagos-date and device branches (253 SQLite, 251 Postgres with 2 skipped, 27 frontend tests passing) | worked in tests; lost-device search not built |
| Fri 00:45 UTC | Forgotten code or PIN: shown once after saving, and a note on the open form; SMS left as demo; private key plan given (27 frontend tests passing) | worked in tests (frontend only) |
| Fri 01:10 UTC | Offices to contact: three offices with sources, GET /contacts, shown on the action screen; no phone numbers invented (259 SQLite, 257 Postgres with 2 skipped, 27 frontend tests passing) | worked in tests; phones to confirm |
| Fri 02:00 UTC | Whole site in Igbo, Hausa, Yorùbá and English: language picker, every screen, explanations translated with a check on the law quotes (264 SQLite, 262 Postgres with 2 skipped, 41 frontend tests passing) | worked in tests; drafts need native review; browser check still to do |
| Fri 03:00 UTC | Complaint chat: anyone can describe a complaint; nothing stored; sourced offices (all unconfirmed); emergency 112 from the NCC; clock button for custody; letter drafts never sent (285 SQLite, 283 Postgres with 2 skipped, 45 frontend tests passing) | worked in tests; offices need confirming; browser check to do |
| Fri 04:00 UTC | Live test story: extraction now gives arrest time, the first court date, still on remand, and remand extended; the next court date is never used as the first; the real story is not in the repo, a made-up fixture is (300 SQLite, 298 Postgres with 2 skipped, 45 frontend passing) | worked in tests; live model not yet checked |
| Fri 05:00 UTC | Listen: timeout gives a clear 504; failures log status and code, never the key; the page shows 'Voice isn't available right now' (314 SQLite, 312 Postgres with 2 skipped, 45 frontend passing; YarnGPT mocked) | worked in tests; live cause not yet seen |
| Fri 07:00 UTC | Listen: always send a voice (default: marked default, else first); cache the voice list for an hour; cause found by calling YarnGPT directly from PowerShell (314 SQLite, 312 Postgres with 2 skipped, 45 frontend passing; YarnGPT mocked) | worked in tests; live test by the owner still to do |
| Fri 09:00 UTC | 'Coming up' alarm: the one deadline ending today or tomorrow, with what it is and the one action; Gemini writes it in the chosen language from the law text only; generic action when the law text is not in /laws (330 SQLite, 329 Postgres with 2 skipped, 45 frontend passing) | worked in tests; live model not yet checked |
| Fri 08:00 UTC | Random case codes KW-XXXX-XX (no O, 0, I, 1); older KW-NNNN codes keep working; collisions retried (321 SQLite, 320 Postgres with 2 skipped, 45 frontend passing) | worked in tests |
| Fri 10:00 UTC | New case codes on the live site were still KW-0002: the random-code change had not been merged. Merged it; added a 20-case test and a secrets test (323 SQLite, 322 Postgres with 2 skipped) | worked in tests; redeploy and a live check still needed |
| Sat 10:59 UTC | Remand alarm: deadlines within 48 hours from 00:00 Lagos, list per case, draft letter, token-protected /alarms/check (342 SQLite, 341 Postgres with 2 skipped, 45 frontend passing) | worked in tests; live model not yet checked |
| Sat 11:16 UTC | Review fixes: deadline-day alert, SMS check by id, voice device key and rate limits, PIN lock reset, Lagos date (350 SQLite, 349 Postgres with 2 skipped, 45 frontend passing) | worked in tests; not deployed |
| Mon 19:47 UTC | Task 31: Supabase MCP server added to .mcp.json (project scope); authentication still to do in a regular terminal | partly worked |
