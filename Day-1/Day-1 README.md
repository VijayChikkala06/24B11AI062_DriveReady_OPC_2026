# Day 1 · HR resume review in Google Colab

## Task

Help a recruiter review every application against the same job criteria before filling a limited number of interview slots. In the original scenario, 100 applicants compete for 50 interviews and a strong applicant arrives at position 75. The Day 1 demo uses four synthetic resumes and two slots so the results can be checked by hand.

## Run the notebook

1. Upload **Day-1 Task.ipynb** to Google Colab.
2. Open **Secrets**, add **GROQ_API_KEY**, and enable notebook access.
3. Run the cells from top to bottom through the recruiter follow-up questions. Use the supplied resume excerpts for the first run. For another batch, rerun the inputs, enable the PDF upload switch and select one text-based PDF per applicant.
4. Inspect the evidence and the suggested interview review order. The last four cells cover optional practice with temperature, grounding, memory and tokens.

## Implementation

The recruiter sets the role, required skills, preferred skills and interview capacity. A system prompt gives the model five facts and three rules. The notebook asks one evidence question for each resume and two follow-up questions about the batch. It uses the OpenAI Python SDK to call Groq’s openai/gpt-oss-20b model.

Python checks each returned quote against the resume text, counts supported required and preferred skills, and sorts the full reviewed batch by those two counts. If applicants tie at the cutoff, the output includes everyone with that score for HR to review. Unreadable resumes or unusable model evidence are flagged separately. The recruiter checks whether each quote actually demonstrates the skill and approves invitations.

## Expected result

D arrives fourth and supplies evidence for SQL, Excel and Python. B supplies evidence for SQL and Excel. A shows Excel and C shows Python. With the supplied criteria and two slots, D and B should appear in the suggested review pool. Compare the actual quotes and results from your run to this expectation.

## Files

- **Day-1 Task.ipynb** contains the Colab code, optional PDF uploads and practice cells.
- **Day-1 Task.py** runs the core demo locally using the four sample resumes. Install the openai package, set GROQ_API_KEY in the environment, and run `python "Day-1 Task.py"` from this folder.
