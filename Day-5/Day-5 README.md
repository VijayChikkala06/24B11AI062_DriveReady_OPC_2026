# Day 5 · Recruiter memory and policy search in Google Colab

## Task

Help an HR recruiter look up an approved policy and continue a previous resume review. Each recruiter has a separate conversation. Both use the same hiring policies and the Day 4 tools for resume evidence, interview capacity and recording follow-ups.

## Run the notebook

1. Upload **Day-5 Task.ipynb** to Colab, enable the **GROQ_API_KEY** secret and authorize the Google account used for the Day 4 demo sheet.
2. Run the cells in order. The notebook includes the 16 Day 4 facts and ten Day 3 test cases. To use your own versions, upload **day4_hr_facts.txt** and **tests.csv** to the Colab working directory before running. Put one fact on each line. The first Chroma query may download its embedding model.
3. Read the passages returned for the cutoff question. Check the two recruiter conversations and the response to the relocation question.
4. Run the sign-off cell and save its output in the notebook. The default suite contains 15 questions and the workshop target is 80%, or 12 passes. The combined cases are written to **day5_tests.csv**.

## Implementation

Chroma indexes each fact as one document. The policy tool returns the three closest passages with fact IDs. The agent uses these passages for policy questions and the original resume excerpts for candidate-specific claims. An in-memory LangGraph checkpointer keeps the message history for each thread during the current session. Restarting the runtime clears that memory.

The Sheets tool uses Day 4’s validated record and row mapping. Each sign-off question runs in a fresh thread. The test checks the expected phrases and prints the full answer so a recruiter can inspect the evidence.

## Expected result

Ravi’s thread should recall Candidate D and the SQL joins for order analysis. The second thread should have no recruiter name until Mira introduces herself. For invitation approval, the agent should retrieve the passage assigning that decision to HR. For a relocation allowance or vacation entitlement, it should answer “I'll check with HR.” The printed pass rate comes from the actual run.

For the Day 6 workflow sketch, draw the path for a recruiter asking who resolves a cutoff tie. Receive the question → search the policy facts → check whether a passage answers it → cite the passage or refer the question to HR → retain the exchange in that recruiter’s thread.

## Files

- **Day-5 Task.ipynb** runs the exercise in Colab.
- **Day-5 Task.py** runs the same workflow locally. Install `langchain langchain-groq langgraph chromadb gspread`, set `GROQ_API_KEY`, and use the same gspread desktop OAuth setup as Day 4. Run `python "Day-5 Task.py"`. The script also checks the neighboring Day-4 and Day-3 folders for the earlier facts and tests.
