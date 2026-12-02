# Day 8 · A recruiting team with a supervisor

## Task

Give the HR desk one entry point for reviewing applicants, drafting hiring announcements and recording interview questions. The supervisor chooses a specialist. A complete follow-up goes to the HR manager before Operations can save it.

## Run in VS Code

Open the workspace containing Day-7 and Day-8. Put your Groq key after `GROQ_API_KEY=` in `Day-8/.env`. On a fresh clone create this local file. Run these PowerShell commands from the workspace root using the shared interpreter:

```powershell
.\.venv\Scripts\python.exe -m pip install -r Day-8/requirements.txt
.\.venv\Scripts\python.exe Day-8/app.py
```

Enter one request per prompt. The first policy lookup downloads Chroma's embedding model and builds a local index of the 16 recruiting facts. Each new request has a fresh thread. Enter `quit` to exit.

## Implementation

| Role | Job and tools | Reads | Writes | Approval and limits |
| --- | --- | --- | --- | --- |
| Recruitment Marketing | Draft a short role announcement using the hiring brief | HR request and role criteria | Post and reply | HR reviews the draft before publishing. Marketing has no publishing tool. |
| Recruiter Support | Answer HR using resume, capacity and policy lookups. Prepare requested follow-ups. | HR request, four fictional resumes, hiring round and policy passages | Reply or validated draft | Asks for missing fields. HR approves invitations and follow-up records. |
| Recruiting Operations | Save one current interview question per candidate and skill in CSV | Approved draft | Saved row, receipt and reply | Only reachable after manager approval. It uses the checked fields. |

The supervisor first checks which workers have finished. On a new request Groq chooses between Support and Marketing and gives a reason. A completed draft takes the approval route. Each worker reports back. The supervisor ends the request after a reply, receipt or decline. A LangGraph checkpoint keeps the paused draft until the terminal resumes the same thread.

## Expected result

1. Ask `Who approves the final invitations?` Support should cite the HR policy and finish.
2. Enter `Record this for Candidate B, Excel: How did you build the pivot tables?` Review the displayed fields and answer `yes`. Check the receipt and the row in `data/follow_ups.csv`.
3. Submit a different question for the same candidate and skill. Answer `no` and verify the previous row is preserved.
4. Enter `Owner: Draft a hiring post for the Junior Data Analyst role.` Marketing should return a draft with the approved role details.
5. Open `Day-8/team.log` after a run to see the supervisor's reasons, worker steps and approval outcome.

From the workspace root run the offline sign-off suite:

```powershell
cd Day-8
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The suite uses simulated model replies, the compiled graph and temporary CSV files. It also checks an incomplete request and runs the workshop experiment with completion rules disabled. In the experiment a supervisor repeatedly sends the same draft to Support. The trace repeats until the six-step limit raises `GraphRecursionError`. The normal app uses completion rules and a 15-step limit.

## Files

- `app.py` runs the terminal, displays the manager prompt and logs the workflow.
- `team.py` defines the state contract, supervisor and graph.
- `agents.py` implements the three roles, approval and decline.
- `tools.py` provides the model, sample resumes, hiring round, persistent Chroma policy lookup and CSV storage.
- `data/follow_ups.csv` starts with the Day 7 records. Day 8 updates its own copy.
- `tests/test_team.py` exercises the Day 8 workflow. `tests/test.csv` carries forward the earlier recruiter questions.
- `requirements.txt` lists the dependencies. Git ignores the local key, log and generated Chroma index.
