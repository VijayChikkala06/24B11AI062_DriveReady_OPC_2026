from typing import Literal
from typing_extensions import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from tools import FollowUp, extract_draft, save_follow_up


class RecruitingState(TypedDict, total=False):
    message: str
    draft: dict
    approved: bool
    reply: str


def recruiter_support(state):
    draft = extract_draft(state["message"])
    return {"draft": draft.model_dump()}


def manager_approval(state):
    answer = interrupt({"question": "Approve this interview follow-up?", "draft": state["draft"]})
    return {"approved": str(answer).strip().lower() in {"yes", "y"}}


def after_approval(state) -> Literal["operations", "decline"]:
    return "operations" if state["approved"] else "decline"


def operations(state):
    draft = FollowUp.model_validate(state["draft"])
    save_follow_up(draft)
    return {"reply": f"Saved the approved {draft.skill} follow-up for Candidate {draft.candidate_id}."}


def decline(state):
    return {"reply": "HR declined the draft. The current follow-up record is unchanged."}


builder = StateGraph(RecruitingState)
builder.add_node("recruiter_support", recruiter_support)
builder.add_node("manager_approval", manager_approval)
builder.add_node("operations", operations)
builder.add_node("decline", decline)
builder.add_edge(START, "recruiter_support")
builder.add_edge("recruiter_support", "manager_approval")
builder.add_conditional_edges("manager_approval", after_approval)
builder.add_edge("operations", END)
builder.add_edge("decline", END)
graph = builder.compile(checkpointer=InMemorySaver())
