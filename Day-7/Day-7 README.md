# Day 7 · Recruiter hand-offs and HR approval

## Task

Move the interview follow-up workflow into VS Code. Recruiter Support turns an HR request into a draft for the Junior Data Analyst round. Recruiting Operations records the question after the HR manager approves it. The terminal lets one person play both roles for the workshop.

## Run in VS Code

Open the folder containing all the daily projects. Select the Python interpreter at `.venv\Scripts\python.exe` for Day 7 and later days. From the workspace root in PowerShell, run:

```powershell
.\.venv\Scripts\Activate.ps1
cd Day-7
python app.py
```

On a fresh checkout, create the shared environment first with `python -m venv .venv` at the workspace root. Activate it and run `python -m pip install -r Day-7/requirements.txt` before changing directories. In `Day-7/.env`, fill in `GROQ_API_KEY=` with your own key. Create that local file after cloning. Git ignores the key file and virtual environment.

## Implementation

1. Enter a recruiter request with a candidate ID, skill and the exact interview question. Groq extracts the fields and Pydantic checks the hand-off against the Day 4 form. Supported candidates are A through D and supported skills are SQL, Excel and Python.
2. The approval node displays the draft and pauses with `interrupt()`. An in-memory checkpointer keeps the draft under its own thread ID while the app runs.
3. Read the draft as the HR manager and enter `yes` or `no`. The app resumes the same thread with `Command(resume=...)`.
4. Approval routes the draft to Operations. It updates the current question for that candidate and skill, or adds a row for a new pair. Declining ends the request. Enter `quit` to exit.

## Expected result

Try `Record this for Candidate B, Excel: How did you build the pivot tables?` and approve it. Open `data/follow_ups.csv` and check for B's question alongside the Candidate D SQL question imported from Day 4. Try a different question for B and decline it. The first approved question should still be there.

From Day-7, run `python -m unittest discover -s tests -v`. The tests use the real graph, simulated Groq replies and temporary CSV files. They exercise approval, repeat updates, decline and invalid input. The final experiment deliberately appends a row before the interrupt in a scratch graph. It counts one row at the pause and two after a single approval because the node restarts on resume. The working graph writes in the separate Operations node.

## Before Day 8

- **Marketing** drafts role announcements for HR to review.
- **Recruiter Support** helps HR prepare interview questions grounded in candidate evidence.
- **Recruiting Operations** records manager-approved follow-ups for the hiring round.

## Files

- `app.py` runs the recruiter and manager terminal prompts.
- `graph.py` defines the hand-off, checkpoint and approval branches.
- `tools.py` validates the follow-up, connects to Groq and updates the CSV.
- `data/follow_ups.csv` starts with the populated record from the Day 4 recruiting workbook.
- `tests/test.csv` carries forward the ten Day 3 recruiter questions in the mentor's CSV format. `tests/test_approval.py` runs the new Day 7 checks.
- `requirements.txt` lists the packages used by the Day 7 app. `.env` holds the local key and `.gitignore` excludes local secrets.
