import logging
from typing import Literal

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from agents import decline, manager_approval, marketing, operations, support
from tools import model

log = logging.getLogger("team")


class TeamState(TypedDict, total=False):
    message: str       # Terminal writes, supervisor and specialists read.
    done: list[str]    # Terminal starts the list, workers append, supervisor checks.
    next: str          # Supervisor writes, conditional edge reads.
    draft: dict        # Support writes, manager and Operations read.
    approved: bool     # Manager writes, approval edge and Operations read.
    post: str          # Marketing writes, HR can review in the final state.
    receipt: str       # Operations writes, HR can inspect after approval.
    reply: str         # Workers write, terminal displays.


class Decision(BaseModel):
    next: Literal["marketing", "support"]
    reason: str = Field(min_length=1)


def initial_route(message):
    return model().with_structured_output(Decision, method="json_mode").invoke([
        ("system", 'Return JSON with "next" and a short "reason" without personal data. '
         'Choose marketing for an HR request to draft a hiring post or role announcement. '
         'Choose support for candidate review, hiring policy, interview questions or anything else.'),
        ("human", message),
    ])


def supervisor(state):
    done = state["done"]
    if "support" in done and state.get("draft") and "approved" not in state:
        route, reason = "manager_approval", "completed draft needs HR approval"
    elif done:
        route, reason = "FINISH", "assigned work is complete"
    else:
        decision = initial_route(state["message"])
        route, reason = decision.next, decision.reason
    log.info("supervisor -> %s (%s)", route, reason)
    return {"next": route}


def build_team(supervise=supervisor):
    builder = StateGraph(TeamState)
    builder.add_node("supervisor", supervise)
    for worker in (marketing, support, manager_approval, operations, decline):
        builder.add_node(worker.__name__, worker)
    builder.add_edge(START, "supervisor")
    builder.add_conditional_edges("supervisor", lambda state: state["next"], {
        "marketing": "marketing", "support": "support",
        "manager_approval": "manager_approval", "FINISH": END,
    })
    builder.add_conditional_edges("manager_approval",
        lambda state: "operations" if state["approved"] else "decline",
        {"operations": "operations", "decline": "decline"})
    for worker in ("marketing", "support", "operations", "decline"):
        builder.add_edge(worker, "supervisor")
    return builder.compile(checkpointer=InMemorySaver())


graph = build_team()
