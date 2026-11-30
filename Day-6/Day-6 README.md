# Day 6 · Recruiter workflows with LangGraph

## Task

Route each incoming HR message to the right part of the recruiting assistant. A review request needs resume evidence, hiring policy and interview capacity. A request to prepare or record an interview question goes to the follow-up specialist. Greetings and unrelated messages receive a short reply.

## Run the notebook

1. Upload **Day-6 Task.ipynb** to Colab, enable **GROQ_API_KEY** in Secrets and authorize the Google account used for the Day 4 recruiting sheet.
2. Sketch the workflow below on paper. Use a diamond for the classification decision. Run the notebook cells in order and compare your arrows with the compiled graph displayed in Colab.
3. Run the streamed examples. The save example explicitly asks to update Candidate D’s SQL question in **Day 4 HR Recruiting Follow-ups**. Open the printed sheet link to check row 11.
4. Save your executed notebook with the graph picture, node updates and routing check results visible.

## Implementation

```mermaid
flowchart TD
    Start([Start]) --> C{Classify recruiter request}
    C -->|review| R[Review evidence or policy]
    C -->|follow_up| F[Prepare or record an interview question]
    C -->|other| O[Explain available help]
    R --> Finish([End])
    F --> Finish
    O --> Finish
```

A TypedDict holds the message, intent, reply and recent conversation. A Pydantic classifier returns one of the three allowed intent labels. A conditional edge selects the corresponding node. The review specialist can read resumes, capacity and the Day 5 policy collection. The follow-up specialist can look up a resume and save a validated record to Sheets. The fallback uses plain Python. The graph keeps up to eight completed exchanges in the current state for each recruiter thread during the session.

## Expected result

The batch review and invitation-policy questions should both reach **review**. For the four sample resumes and two slots, D and B should lead the review pool. The explicit save should reach **follow_up**, and the greeting should reach **other**. Each example prints the actual nodes and reply. The final example reuses the batch thread and asks for the first recommended applicant’s SQL evidence. If D was listed first, the reply should refer to SQL joins for order analysis.

For the Day 7 lab, open the repository in VS Code and check the Python interpreter. HR sets or approves the job criteria and capacity, resolves ties at the cutoff, confirms follow-ups to record and approves the final invitations.

## Files

- **Day-6 Task.ipynb** runs the workflow, draws the compiled graph and displays the streamed branch tests. The drawing uses Graphviz and its `dot` executable in Colab.
- **Day-6 Task.py** runs the same routing workflow locally and prints the graph in Mermaid format. Install `langchain langchain-groq langgraph chromadb gspread`, set `GROQ_API_KEY`, configure gspread desktop OAuth as in Day 4 and run `python "Day-6 Task.py"`. Both versions include the Day 4 facts and can also read `day4_hr_facts.txt`.
