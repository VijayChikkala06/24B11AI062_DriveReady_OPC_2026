import logging
import os
from typing import Literal

from langchain.agents import create_agent
from langgraph.types import interrupt
from pydantic import BaseModel

from tools import (FollowUp, get_hiring_round, get_resume, model, save_follow_up,
                   search_hr_policy, send_email)

log = logging.getLogger("team")


class SupportRequest(BaseModel):
    action: Literal["answer", "save", "clarify"]
    draft: FollowUp | None = None
    clarification: str = ""


def read_request(message):
    return model().with_structured_output(SupportRequest, method="json_mode").invoke([
        ("system", "Return JSON with action, draft and clarification. Use answer for questions, "
         "reviews or drafting suggestions. Use save only for an explicit request to record an "
         "interview question with a candidate ID (A-D), skill (SQL, Excel, Python) and exact "
         "question. Copy the question verbatim into interview_question. Use candidate_id and skill "
         "for the other draft fields. If a save request lacks details or uses unsupported values, "
         "use clarify with a specific question. For answer or clarify set draft to null."),
        ("human", message),
    ])


def answer_recruiter(message):
    agent = create_agent(model(), tools=[get_resume, get_hiring_round, search_hr_policy],
        system_prompt="Help HR review Junior Data Analyst applicants A-D. Use tools for evidence. "
        "For batch review check capacity and all four resumes, compare required skills first, "
        "then preferred skills. Cite fact IDs for policies. If evidence is absent say unverified. "
        "Refer uncovered policy questions to HR. HR makes the final hiring decision.")
    return agent.invoke({"messages": [("human", message)]})["messages"][-1].content


def support(state):
    message = state["message"]
    request = read_request(message)
    update = {"done": [*state["done"], "support"]}
    if request.action == "answer":
        update["reply"] = answer_recruiter(message)
    elif request.action == "save" and request.draft and request.draft.interview_question.casefold() in message.casefold():
        update["draft"] = request.draft.model_dump()
    else:
        update["reply"] = (request.clarification or "Please supply the candidate, skill and exact question.")
        update["reply"] += " Resubmit the complete request."
    log.info("support: %s", "draft prepared" if "draft" in update else "recruiter answered")
    return update


def marketing(state):
    brief = get_hiring_round.invoke({})
    post = model().invoke([
        ("system", f"Draft a hiring announcement for HR review, under 40 words. Role: {brief['role']}. "
         "Required: SQL and Excel. Preferred: Python. Use only supplied role details. "
         "Omit private candidate data, interview capacity, and invented benefits or deadlines."),
        ("human", state["message"]),
    ]).content
    log.info("marketing: announcement drafted")
    return {"post": post, "reply": "Draft for HR review:\n" + post, "done": [*state["done"], "marketing"]}


def manager_approval(state):
    answer = interrupt({"question": "Approve this interview follow-up?", "draft": state["draft"]})
    approved = str(answer).strip().lower() in {"yes", "y"}
    log.info("manager_approval: %s", "approved" if approved else "declined")
    return {"approved": approved}


def operations(state):
    if state.get("approved") is not True:
        raise ValueError("A manager must approve this draft.")
    draft = FollowUp.model_validate(state["draft"])
    saved_to = save_follow_up(draft)
    receipt = (f"Approved follow-up | Candidate {draft.candidate_id} | {draft.skill}\n"
               f"{draft.interview_question}\nSaved to: {saved_to}")
    send_email(os.getenv("OWNER_EMAIL", ""), f"Follow-up approved: Candidate {draft.candidate_id} | {draft.skill}",
               receipt)  # new on Day 9: the HR manager gets an email copy
    log.info("operations: saved approved follow-up")
    return {"receipt": receipt, "reply": receipt, "done": [*state["done"], "operations"]}


def decline(state):
    log.info("decline: request closed")
    return {"reply": "HR declined the draft.", "done": [*state["done"], "decline"]}
