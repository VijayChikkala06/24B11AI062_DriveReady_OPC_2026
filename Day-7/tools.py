import csv
import os
import tempfile
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from pydantic import BaseModel, ConfigDict, Field

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "follow_ups.csv"


class FollowUp(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    candidate_id: Literal["A", "B", "C", "D"]
    skill: Literal["SQL", "Excel", "Python"]
    interview_question: str = Field(min_length=5)


def extract_draft(message: str) -> FollowUp:
    load_dotenv(BASE / ".env")
    if not os.getenv("GROQ_API_KEY", "").strip():
        raise ValueError("Add your GROQ_API_KEY to Day-7/.env and retry.")
    model = ChatGroq(model="openai/gpt-oss-20b", temperature=0)
    response = model.bind(response_format={"type": "json_object"}).invoke([
        ("system", "Extract one interview follow-up explicitly requested by HR. Return JSON "
         "with candidate_id (A-D), skill (SQL, Excel or Python) and interview_question. "
         "Copy the interview question verbatim. Use null for missing or unsupported values. "
         "Never infer an ID or a skill from the question."),
        ("human", message),
    ])
    draft = FollowUp.model_validate_json(response.content)
    if draft.interview_question.casefold() not in message.casefold():
        raise ValueError("Include the exact interview question in your request.")
    return draft


def save_follow_up(draft: FollowUp, path: Path = DATA_FILE):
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
