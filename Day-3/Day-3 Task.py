import csv
import json
import re
from pathlib import Path
from langchain.agents import create_agent
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_groq import ChatGroq
TEST_PATH = Path(__file__).with_name("tests.csv")


# Load the role, criteria and resume excerpts for the hiring round.
ROUND = {
    "role": "Junior Data Analyst", "required": ["SQL", "Excel"],
    "preferred": ["Python"], "interview_slots": 2,
}
RESUMES = {
    "A": "Created an Excel budget tracker and reconciled monthly expenses.",
    "B": "Wrote SQL queries for sales reports. Built Excel pivot tables for store managers.",
    "C": "Used Python to clean survey data and wrote summaries for the research team.",
    "D": "Wrote SQL joins for order analysis. Built Excel dashboards. Automated report updates with Python.",
}
BUSINESS = "Internal HR recruiting desk"
MODEL = "openai/gpt-oss-20b"
SYSTEM = """You assist the recruiter at {business}.
Review every applicant against the supplied criteria. Count each supported required
skill once. Break ties using supported preferred skills. Report ties at the cutoff.
Use only the supplied evidence. A missing skill is unverified. HR approves interviews.
Use the specified number of slots unless the recruiter asks about a different capacity.
Hiring round: {criteria}
Resume excerpts in arrival order: {resumes}
"""
IMPROVEMENT = "Use the labels 'Candidate A', 'Candidate B', etc. whenever naming applicants."


# Build the LangChain prompt, model and text parser.
def make_prompt(extra_instruction=""):
    return ChatPromptTemplate.from_messages([
        ("system", SYSTEM + "\n" + extra_instruction),
        MessagesPlaceholder("history"),
        ("human", "{question}"),
    ]).partial(business=BUSINESS, criteria=json.dumps(ROUND), resumes=json.dumps(RESUMES))

def make_chain(prompt, temperature):
    model = ChatGroq(model=MODEL, temperature=temperature)
    return prompt | model | StrOutputParser()

baseline_prompt = make_prompt()
chain = make_chain(baseline_prompt, 0.3)
history = []


# Keep the last eight completed recruiter exchanges.
def ask(question: str) -> str:
    answer = chain.invoke({"history": history, "question": question})
    history.extend([("human", question), ("ai", answer)])
    del history[:-16]
    return answer

print(ask("Review the whole batch. Who should I review first for the two interview slots?"))
print(ask("Quote the SQL work of the first applicant you just listed."))


# Turn the ten recruiter questions from Day 2 into a reusable CSV.
recruiter_questions = [
    "Which applicants show evidence for both required skills?",
    "Which two applicants should I review first?",
    "Which SQL work does B describe?",
    "Where does D mention Excel?",
    "What required experience is unverified for A?",
    "Which candidates show Python experience?",
    "Are any applicants tied at the interview cutoff?",
    "Which later application deserves an early review?",
    "What should I ask C to verify their SQL experience?",
    "Who would enter the review pool if we had three slots?",
]
expected = [
    "Candidate B|Candidate D", "Candidate D|Candidate B", "sales reports",
    "Excel dashboards", "SQL", "Candidate C|Candidate D", "no",
    "Candidate D", "SQL", "Candidate A",
]
# A pipe separates multiple required phrases in the same answer.
def write_tests(path):
    with path.open("x", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["question", "must_include"])
        writer.writerows(zip(recruiter_questions, expected))

if not TEST_PATH.exists():
    write_tests(TEST_PATH)
print("Test questions:", TEST_PATH)


# Run every test with fresh history and show the actual pass rate.
def run_tests(review_chain, path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not {"question", "must_include"}.issubset(reader.fieldnames or []):
            raise ValueError("tests.csv needs question and must_include columns.")
        cases = []
        for row in reader:
            question = (row["question"] or "").strip()
            phrases = [phrase.strip() for phrase in (row["must_include"] or "").split("|")]
            if not question or not all(phrases):
                raise ValueError(f"Fill the question and expected phrases on CSV line {reader.line_num}.")
            cases.append((question, phrases))
    if not cases:
        raise ValueError("Add at least one question to tests.csv.")

    results = []
    for question, phrases in cases:
        answer = review_chain.invoke({"history": [], "question": question})
        passed = all(re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
                               answer, re.IGNORECASE) for phrase in phrases)
        results.append((answer, passed))
        print("PASS" if passed else "FAIL", "|", question, "\n", answer)
    print(f"{sum(ok for _, ok in results)}/{len(results)} passed")
    return results


# Compare one prompt change, then repeat the improved prompt twice at temperature 1.0.
improved_prompt = make_prompt(IMPROVEMENT)
warm_chain = make_chain(improved_prompt, 1.0)
runs = {}
for label, review_chain in [
    ("Baseline 0.3", chain),
    ("Improved 0.3", make_chain(improved_prompt, 0.3)),
    ("Warm run 1", warm_chain),
    ("Warm run 2", warm_chain),
]:
    print("\n", label)
    runs[label] = run_tests(review_chain, TEST_PATH)

rates = {}
for label, results in runs.items():
    rates[label] = 100 * sum(ok for _, ok in results) / len(results)
    print(f"{label}: {rates[label]:.0f}%")
print(f"Prompt change: {rates['Improved 0.3'] - rates['Baseline 0.3']:+.0f} percentage points")
pairs = list(zip(runs["Warm run 1"], runs["Warm run 2"]))
print("Changed answers:", sum(a[0] != b[0] for a, b in pairs))
print("Changed pass/fail outcomes:", sum(a[1] != b[1] for a, b in pairs))


# Try the course's agent interface with an empty tool list.
agent = create_agent(
    model=ChatGroq(model=MODEL, temperature=0.3), tools=[],
    system_prompt=improved_prompt.format_messages(history=[], question="")[0].content,
)
result = agent.invoke({"messages": [{"role": "user", "content": "Quote Candidate B's SQL work."}]})
print(result["messages"][-1].content)


# Prepare two lookup functions for Day 4.
def get_resume(candidate_id: str) -> str:
    """Return the supplied resume excerpt for a candidate ID."""
    return RESUMES.get(candidate_id.strip().upper(), "Candidate ID not found.")

def get_interview_capacity() -> int:
    """Return the number of interview slots approved for this round."""
    return ROUND["interview_slots"]

print(get_resume("D"))
print("Interview slots:", get_interview_capacity())
# Plain code: look up the approved slot count.
# One LLM call: draft a follow-up question from one resume excerpt.
# Agent: choose which resume and role tools to consult for a recruiter's request.
