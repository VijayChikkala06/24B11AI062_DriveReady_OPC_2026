# Day 2 · Recruiter chat with memory in Google Colab

## Task

HR has four applications for a Junior Data Analyst role and two interview slots. The recruiter can ask for the review order, then refer to someone on that list in a follow-up. The assistant receives the full sample batch and the approved role criteria on every chat turn. HR reviews the evidence and approves invitations.

## Run the notebook

1. Upload **Day-2 Task.ipynb** to Google Colab.
2. Open **Secrets**, add **GROQ_API_KEY**, and enable notebook access.
3. Run the cells from top to bottom. The demo asks for the interview review order, then requests SQL evidence for the first candidate.
4. Set `INTERACTIVE = True` in the interactive chat cell to ask your own questions. Enter `exit` to continue to the exercises.

## Implementation

The role and resume catalogue are Python dictionaries. The system prompt defines the role, facts, rules and response format. The chat keeps the last eight completed exchanges in memory. A separate exercise limits that history to two exchanges so you can observe what happens when an earlier message drops out.

The exercises compare responses with and without the review rules, classify five recruiter requests using three examples, and parse a JSON evidence record. The code checks quoted text against the original resume. A decorated lookup function logs catalogue access. Ten recruiter questions at the end are available for Day 3.

## Expected result

With the sample criteria, D and B both document SQL and Excel. D also documents Python, the preferred skill. Check whether the answer cites those passages and whether the follow-up refers to the same person the assistant listed first.

## Files

- **Day-2 Task.ipynb** contains the Colab code, interactive chat and practice cells.
- **Day-2 Task.py** runs the same demo and exercises locally. Install the SDK with `python -m pip install openai`, set the `GROQ_API_KEY` environment variable, and run `python "Day-2 Task.py"` from this folder.
