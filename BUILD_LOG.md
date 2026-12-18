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

## Mistakes the agent made that I caught

The judges want to see that I checked the agent's work. Record each real mistake here.

| Task | What the agent got wrong | How I found it | How it was fixed |
| --- | --- | --- | --- |
| | | | |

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

## Progress

One line per task, added as work happens.

| Time | Task | Status |
| --- | --- | --- |
