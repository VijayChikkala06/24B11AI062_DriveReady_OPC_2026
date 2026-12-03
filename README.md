# One-Person-Company AI Agents · HR Recruiting Assistant

An AI recruiting assistant built day by day in the DriveReady One-Person-Company Agentic AI workshop.

## The problem

A company shortlists 100 applicants, but the HR manager only has time to interview 50. If interviews follow arrival order and the best applicant is number 75, the company never meets them. This assistant reviews **every** resume against the same approved criteria, scores the evidence and suggests a review order. HR can then plan interviews around the strongest matches. HR always makes the final decision.

The demo uses a small, checkable hiring round:

| Setting | Value |
| --- | --- |
| Role | Junior Data Analyst |
| Required skills | SQL, Excel |
| Preferred skill | Python |
| Interview slots | 2 |
| Applicants | Four fictional resumes, A–D |

The expected result is that **Candidate D** arrives last but shows all three skills, and **Candidate B** shows both required skills. Both should be in the suggested review pool, ahead of A and C.

## Day-by-day summary

| Day | Topic | What the assistant gained | Runs in |
| --- | --- | --- | --- |
| [Day 1](Day-1) | LLMs and the first API call | Reviews each resume with Groq (`openai/gpt-oss-20b`). It returns exact quotes for each skill, checks every quote against the resume, ranks by required then preferred skills and flags ties at the cutoff. | Colab / Python |
| [Day 2](Day-2) | Prompts, memory and Python | A recruiter chat with a structured system prompt, rules and a sliding memory of 8 exchanges. Includes few-shot request classification and JSON evidence records. | Colab / Python |
| [Day 3](Day-3) | LangChain and the first agent | The chat rebuilt as a LangChain chain. Ten recruiter questions in a CSV test suite measure pass rates, the effect of prompt changes and consistency at different temperatures. | Colab / Python |
| [Day 4](Day-4) | Tools, structured output and Google Sheets | Resume and capacity lookups become agent tools. A Pydantic `FollowUp` model validates interview questions, and a tool saves them to a Google Sheet. | Colab / Python |
| [Day 5](Day-5) | Memory and RAG | Hiring policies are indexed in Chroma and the agent answers policy questions with cited fact IDs. Separate memory threads per recruiter. A 15-question sign-off test targets 80%. | Colab / Python |
| [Day 6](Day-6) | Workflows with LangGraph | A graph sends each message to **review**, **follow_up** or **other**, with a specialist agent for each branch. | Colab / Python |
| [Day 7](Day-7) | VS Code, hand-offs and approval | A local project. Recruiter Support drafts a follow-up, the graph pauses with `interrupt()` for the HR manager's yes or no, and Operations saves approved records to CSV. | VS Code terminal |
| [Day 8](Day-8) | An AI team with a supervisor | A supervisor sends work to Recruiter Support, Recruitment Marketing (hiring posts) or Recruiting Operations. Includes manager approval, a step limit, a log file and offline tests. | VS Code terminal |
| [Day 9](Day-9) | Capstone: the real world | The same team on **Telegram**. The HR manager approves with Approve and Decline buttons, approved follow-ups go to **Google Sheets** with a CSV backup, and the manager receives a **Gmail** copy. | Telegram bot |

Each day folder has its own README with setup steps, expected results and a file list.

## How the final system works (Day 9)

```mermaid
flowchart LR
    R[Recruiter phone] --> T[Telegram]
    M[HR manager phone] --> T
    T --> B[bot.py]
    B --> S{Supervisor}
    S --> SUP[Recruiter Support]
    S --> MK[Recruitment Marketing]
    SUP -->|complete follow-up| A[HR manager approval]
    A -->|Approve| OPS[Recruiting Operations]
    A -->|Decline| D[Decline]
    OPS --> GS[(Google Sheet)]
    GS -.if unavailable.-> CSV[(CSV backup)]
    OPS --> E[Gmail copy]
```

- **Evidence first:** claims about candidates must quote the resume. Missing skills are marked *unverified*.
- **Policy answers come from a source:** answers cite retrieved policy facts. Questions the policies don't cover are referred to HR.
- **A person stays in charge:** nothing is recorded until the HR manager approves it. The manager is recognised by Telegram chat ID, not by anything a user types.
- **Approved records aren't lost:** if Google Sheets fails, the record goes to a CSV file and the failure is logged.

## Tech stack

Python 3.11 · Groq (`openai/gpt-oss-20b`) · LangChain · LangGraph · Pydantic · ChromaDB · gspread / Google Sheets · python-telegram-bot · Gmail SMTP · unittest

## Getting started

Days 1–6 are notebooks. Open a `Day-N Task.ipynb` in Google Colab and add `GROQ_API_KEY` under **Secrets**. Days 4–6 also ask you to authorise a Google account.

Days 7–9 run locally from one shared virtual environment at the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r Day-9/requirements.txt
```

Create a `.env` file in each day folder you run:

| Key | Needed for | Where to get it |
| --- | --- | --- |
| `GROQ_API_KEY` | Days 1–9 | console.groq.com → API Keys |
| `TELEGRAM_BOT_TOKEN` | Day 9 | @BotFather in Telegram → `/newbot` |
| `OWNER_CHAT_ID` | Day 9 | Send `/myid` to the bot from the HR manager's phone |
| `SHEET_ID` + `credentials.json` | Day 9 | Google Cloud service account. Share the sheet with its `client_email`. |
| `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`, `OWNER_EMAIL` | Day 9 | Gmail App Password (needs 2-Step Verification) |

Run the Day 9 bot:

```powershell
.\.venv\Scripts\python.exe Day-9/bot.py
```

## Tests

Days 7–9 have offline test suites. They use simulated model replies and fake Google, Gmail and Telegram objects, so no keys are needed:

```powershell
cd Day-9
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

| Day | Tests |
| --- | --- |
| Day 7 | 4 (approval, update, decline, invalid input) |
| Day 8 | 7 (supervisor routing, approval, marketing, step limit) |
| Day 9 | 29 (Day 8 team, Sheets and CSV backup, Gmail, two-phone Telegram flows) |

## Security notes

- `.env`, `credentials.json`, `team.log` and generated indexes are excluded by `.gitignore`. Never commit keys.
- All resumes are fictional sample data.
- Known limit: paused approvals are held in memory, so restarting the bot clears requests that are still waiting. A production version would store checkpoints in a database.

## Roadmap

The capstone continues with Day 10 (reliability and safety: model fallback and defence against tricky messages), Day 11 (testing and documentation) and Day 12 (Demo Day).

---

Built by **Vijay Chikkala** · DriveReady One-Person-Company Agentic AI Workshop 2026
