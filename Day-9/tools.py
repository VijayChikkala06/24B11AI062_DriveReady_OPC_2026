from functools import lru_cache
import csv
import logging
import os
import smtplib
import tempfile
from email.message import EmailMessage
from pathlib import Path
from typing import Literal

import chromadb
import gspread
from langchain_core.tools import tool
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from pydantic import BaseModel, ConfigDict, Field

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "follow_ups.csv"
CREDENTIALS_FILE = BASE / "credentials.json"
load_dotenv(BASE / ".env")
log = logging.getLogger("team")


class FollowUp(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    candidate_id: Literal["A", "B", "C", "D"]
    skill: Literal["SQL", "Excel", "Python"]
    interview_question: str = Field(min_length=5)


# Day 8 storage, kept as the backup when Google Sheets is unavailable.
def save_follow_up_csv(draft: FollowUp, path: Path = DATA_FILE):
    # Keep the Day 4 convention of one current question per candidate and skill.
    fields = list(FollowUp.model_fields)
    records = {}
    if path.exists():
        with path.open(newline="", encoding="utf-8-sig") as source:
            reader = csv.DictReader(source)
            if reader.fieldnames != fields:
                raise ValueError("Check the follow-up CSV column names.")
            for row in reader:
                record = FollowUp.model_validate(row)
                records[record.candidate_id, record.skill] = record
    records[draft.candidate_id, draft.skill] = draft
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w",
                                     newline="", encoding="utf-8") as output:
        temporary = Path(output.name)
    try:
        with temporary.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=fields)
            writer.writeheader()
            writer.writerows(record.model_dump() for record in records.values())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


# Day 9 adapter: the robot (service account) opens the recruiting sheet shared with it.
@lru_cache
def follow_up_sheet():
    sheet_id = os.getenv("SHEET_ID", "").strip()
    if not sheet_id:
        raise ValueError("Set SHEET_ID in Day-9/.env.")
    if not CREDENTIALS_FILE.is_file():
        raise FileNotFoundError("Put the service account key at Day-9/credentials.json.")
    client = gspread.service_account(filename=str(CREDENTIALS_FILE))
    return client.open_by_key(sheet_id).sheet1


def save_follow_up_sheet(draft: FollowUp, worksheet) -> None:
    # Same rule as the CSV: update the current question for a candidate and skill, else add a row.
    fields = list(FollowUp.model_fields)
    values = [draft.candidate_id, draft.skill, draft.interview_question]
    rows = worksheet.get_all_values()
    if not rows or not any(cell.strip() for cell in rows[0]):
        worksheet.update(range_name="A1:C1", values=[fields], value_input_option="RAW")
        rows = [fields]
    elif [cell.strip() for cell in rows[0][:3]] != fields:
        raise ValueError(f"Check the sheet headings. Expected {fields}.")
    # RAW stores text exactly as typed, so a question starting with "=" is never run as a formula.
    for number, row in enumerate(rows[1:], start=2):
        if [cell.strip() for cell in row[:2]] == values[:2]:
            worksheet.update(range_name=f"A{number}:C{number}", values=[values], value_input_option="RAW")
            return
    worksheet.append_row(values, value_input_option="RAW", table_range="A1:C1")


def save_follow_up(draft: FollowUp, backup: Path = DATA_FILE) -> str:
    """Save an approved follow-up and return where it was stored. Never lose an approved record."""
    try:
        save_follow_up_sheet(draft, follow_up_sheet())
        log.info("sheets: follow-up saved for Candidate %s, %s", draft.candidate_id, draft.skill)
        return "Google Sheet"
    except Exception:
        log.exception("Sheets failed; saved to CSV instead")
        save_follow_up_csv(draft, backup)
        return "CSV backup"


def send_email(to: str, subject: str, body: str) -> bool:
    """Email a copy with a Gmail App Password. A failure is logged and never stops the team."""
    sender = os.getenv("GMAIL_ADDRESS", "").strip()
    password = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "")
    if not (sender and password and to.strip()):
        log.warning("gmail: skipped, set GMAIL_ADDRESS, GMAIL_APP_PASSWORD and OWNER_EMAIL")
        return False
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = sender, to.strip(), subject
    msg.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
            server.login(sender, password)
            server.send_message(msg)
        log.info("gmail: sent '%s'", subject)
        return True
    except Exception:
        log.exception("Email failed")       # the follow-up is already saved
        return False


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
FACTS = [
    "The hiring round is for a Junior Data Analyst.",
    "SQL is a required skill.", "Excel is a required skill.", "Python is a preferred skill.",
    "The sample batch has four applicants.", "HR has approved two interview slots.",
    "Every application is reviewed before the interview pool is proposed.",
    "Resume arrival order does not determine review priority.",
    "Required skill coverage determines initial review order.",
    "Preferred skill coverage breaks ties in required skill coverage.",
    "HR reviews any tie at the final interview slot.",
    "An absent resume detail is treated as unverified.",
    "Recruiters can request the original resume excerpt by candidate ID.",
    "HR approves the final invitations.",
    "A saved follow-up identifies a candidate, a skill and an interview question.",
    "The demo sheet keeps one current follow-up per candidate and skill.",
]


@lru_cache
def model():
    if not os.getenv("GROQ_API_KEY", "").strip():
        raise ValueError("Set GROQ_API_KEY in Day-9/.env.")
    return ChatGroq(model="openai/gpt-oss-20b", temperature=0, timeout=45, max_retries=2)


@tool
def get_resume(candidate_id: str) -> str:
    """Look up the original sample resume by candidate ID A, B, C or D."""
    return RESUMES.get(candidate_id.strip().upper(), "Unknown candidate ID.")


@tool
def get_hiring_round() -> dict:
    """Look up the role, required and preferred skills, and approved interview capacity."""
    return ROUND.copy()


@lru_cache
def policy_collection():
    client = chromadb.PersistentClient(path=str(BASE / "data" / "chroma"))
    collection = client.get_or_create_collection(name="hr_review_policies")
    collection.upsert(ids=[f"fact-{i}" for i in range(1, len(FACTS) + 1)], documents=FACTS)
    return collection


@tool
def search_hr_policy(question: str) -> str:
    """Search the recruiting policy collection for approval, cutoff and evidence rules."""
    matches = policy_collection().query(query_texts=[question], n_results=3)
    return "\n".join(f"[{key}] {doc}" for key, doc in zip(matches["ids"][0], matches["documents"][0]))
