# Day 3 · Recruiter assistant with LangChain in Google Colab

## Task

Rebuild the Day 2 recruiter chat as a LangChain chain. Review all four resumes for two interview slots, remember the suggested order during follow-up questions, and measure how consistently the assistant answers ten recruiter questions.

## Run the notebook

1. Upload **Day-3 Task.ipynb** to Google Colab.
2. Add **GROQ_API_KEY** under **Secrets** and enable notebook access.
3. Run the cells in order. The notebook creates `tests.csv` in the working directory on the first run. Subsequent runs reuse that file so you can edit the questions and expected phrases.
4. Read the four pass rates and the comparison printed by the experiment cell. Save the executed notebook to keep the observed results.

## Implementation

The prompt supplies the hiring round, resume excerpts and review rules. A LangChain message placeholder carries recent chat history. The chain sends the messages to Groq and extracts the reply as text.

Each CSV test starts with empty history. The runner checks every expected phrase, ignoring case. The second run changes one instruction about how to label applicants. Two more runs use that prompt at temperature 1.0. The notebook also demonstrates the agent interface with an empty tool list and defines resume and capacity lookups for Day 4.

## Expected result

D and B both show SQL and Excel experience. D also documents Python, the preferred skill. If the assistant lists D first, the follow-up should quote D’s SQL joins for order analysis. The test summary reports the observed change in pass rate and how many answers changed between the two warm runs. Phrase checks measure wording and can miss a correct paraphrase or accept an incorrect answer containing the expected words. Review the printed answers alongside the scores.

## Files

- **Day-3 Task.ipynb** runs the recruiter chat, experiments and agent example in Colab.
- **Day-3 Task.py** runs the same workflow locally. Install the dependencies with `python -m pip install langchain langchain-groq`, set `GROQ_API_KEY` in the environment, then run `python "Day-3 Task.py"`. The script creates `tests.csv` beside itself.
