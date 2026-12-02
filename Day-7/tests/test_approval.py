import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, END, StateGraph
from langgraph.types import Command, interrupt
from pydantic import ValidationError

from graph import RecruitingState, graph
from tools import FollowUp, save_follow_up


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "follow_ups.csv"
        self.draft = FollowUp(candidate_id="B", skill="Excel",
                              interview_question="How did you build the pivot tables?")
        self.config = {"configurable": {"thread_id": uuid4().hex}}
        self.model = self.enterContext(patch("tools.ChatGroq"))
        self.model.return_value.bind.return_value.invoke.return_value.content = self.draft.model_dump_json()
        self.enterContext(patch.dict("os.environ", GROQ_API_KEY="offline-test"))
        self.enterContext(patch("graph.save_follow_up", side_effect=lambda d: save_follow_up(d, self.path)))

    def pause(self):
        result = graph.invoke({"message": "Candidate B, Excel: " + self.draft.interview_question}, self.config)
        self.assertEqual(result["__interrupt__"][0].value["draft"], self.draft.model_dump())

    def test_approval_creates_then_updates_one_record(self):
        self.pause()
        self.assertFalse(self.path.exists())
        graph.invoke(Command(resume="yes"), self.config)
        self.draft.interview_question = "Which fields did you group?"
        self.model.return_value.bind.return_value.invoke.return_value.content = self.draft.model_dump_json()
        self.config = {"configurable": {"thread_id": uuid4().hex}}
        self.pause()
        graph.invoke(Command(resume="yes"), self.config)
        with self.path.open(newline="") as source:
            self.assertEqual(list(csv.DictReader(source)), [self.draft.model_dump()])

    def test_decline_preserves_existing_csv(self):
        save_follow_up(self.draft, self.path)
        before = self.path.read_bytes()
        self.pause()
        result = graph.invoke(Command(resume="no"), self.config)
        self.assertFalse(result["approved"])
        self.assertEqual(before, self.path.read_bytes())

    def test_invalid_draft_stops_before_approval(self):
        self.model.return_value.bind.return_value.invoke.return_value.content = '{"candidate_id":"Z","skill":"SQL"}'
        with self.assertRaises(ValidationError):
            self.pause()
        self.assertFalse(self.path.exists())

    def test_write_before_interrupt_runs_twice(self):
        # Deliberately broken workshop experiment using an isolated scratch file.
        def unsafe_approval(state):
            with self.path.open("a", newline="") as output:
                csv.writer(output).writerow(self.draft.model_dump().values())
            return {"approved": interrupt("Approve?") == "yes"}

        demo = StateGraph(RecruitingState)
        demo.add_node("unsafe", unsafe_approval)
        demo.add_edge(START, "unsafe")
        demo.add_edge("unsafe", END)
        experiment = demo.compile(checkpointer=InMemorySaver())
        experiment.invoke({"message": "Example"}, self.config)
        self.assertEqual(len(self.path.read_text().splitlines()), 1)
        experiment.invoke(Command(resume="yes"), self.config)
        self.assertEqual(len(self.path.read_text().splitlines()), 2)
