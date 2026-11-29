# Day 4 · Recruiter tools and Google Sheets in Colab

## Task

Give the recruiter assistant tools to look up resumes and interview capacity. HR can review all four Junior Data Analyst applications, ask for supporting evidence, and save an interview question for a specific applicant and skill.

## Run the notebook

1. Upload **Day-4 Task.ipynb** to Colab and enable notebook access to **GROQ_API_KEY** in Secrets.
2. Run the cells in order and authorize the Google account that should own the demo spreadsheet. The setup prints the link to **Day 4 HR Recruiting Follow-ups**.
3. Inspect the five structured records. The following agent demo explicitly requests one Google Sheets write for Candidate D and SQL. Open the printed link to check the question.
4. Compare the trace and tool-name experiment outputs. The last cell creates `day4_hr_facts.txt` with 16 facts for Day 5. Download it from Colab’s Files panel to keep it after the session.

## Implementation

The two Day 3 lookup functions are now LangChain tools. The agent can call them during batch review and retain the resulting messages for follow-up questions. A Pydantic model defines the candidate ID, skill and interview question. Five informal HR messages exercise structured extraction. The logging tool uses the same schema and writes the validated fields to Google Sheets. Each candidate and skill pair has a fixed row so a later save updates its current question.

The trace prints messages for one review and counts model responses and requested tool calls. Two separate trials ask the same capacity question with a descriptive tool name and with the name `tool1`.

## Expected result

D and B show both required skills. D also shows Python, the preferred skill. The review should cite the resume evidence and use the two available slots. The five extraction examples should produce five records. The explicit save request should place D’s SQL follow-up in row 11. The two tool-name trials report which tool the model actually selected.

## Files

- **Day-4 Task.ipynb** runs the exercises in Colab with Google account authorization.
- **Day-4 Task.py** runs the same exercises locally. Install `langchain langchain-groq gspread`, set `GROQ_API_KEY`, and configure Google desktop OAuth credentials for gspread with the Sheets and Drive APIs enabled. On Windows, place the OAuth client file at `%APPDATA%\gspread\credentials.json`, then run `python "Day-4 Task.py"`.
