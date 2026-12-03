import csv
import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from agents import SupportRequest
from team import Decision, build_team, graph
from tools import FollowUp, get_hiring_round, get_resume, save_follow_up_csv as save_follow_up


class TeamTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(tmp) / "follow_ups.csv"
        self.config = {"configurable": {"thread_id": uuid4().hex}, "recursion_limit": 15}
        self.route = self.enterContext(patch("team.initial_route"))
        self.route.return_value = Decision(next="support", reason="recruiter needs help")
        self.read = self.enterContext(patch("agents.read_request"))
        self.draft = FollowUp(candidate_id="B", skill="SQL", interview_question="How did you check your queries?")
        self.read.return_value = SupportRequest(action="save", draft=self.draft)
        self.enterContext(patch("agents.save_follow_up",
                                side_effect=lambda d: save_follow_up(d, self.path) or "CSV backup"))
        self.email = self.enterContext(patch("agents.send_email", return_value=True))

    def start(self, message=None):
        return graph.invoke({"message": message or "Save for Candidate B, SQL: " + self.draft.interview_question,
                             "done": []}, self.config)

    def test_support_answers_without_approval(self):
        self.read.return_value = SupportRequest(action="answer")
        with patch("agents.answer_recruiter", return_value=get_resume.invoke({"candidate_id": "B"})):
            result = self.start("What SQL evidence does B have?")
        self.assertIn("sales reports", result["reply"])
        self.assertEqual(result["done"], ["support"])
        self.assertFalse(self.path.exists())

    def test_approve_writes_and_issues_receipt(self):
        paused = self.start()
        self.assertEqual(paused["__interrupt__"][0].value["draft"], self.draft.model_dump())
        self.assertFalse(self.path.exists())
        result = graph.invoke(Command(resume="yes"), self.config)
        self.assertEqual(result["done"], ["support", "operations"])
        self.assertIn(self.draft.interview_question, result["receipt"])
        self.assertIn("Saved to: CSV backup", result["receipt"])
        self.email.assert_called_once()
        self.assertIn(self.draft.interview_question, self.email.call_args.args[2])
        with self.path.open(newline="") as source:
            self.assertEqual(list(csv.DictReader(source)), [self.draft.model_dump()])

    def test_decline_preserves_file(self):
        save_follow_up(self.draft, self.path)
        before = self.path.read_bytes()
        self.start()
        result = graph.invoke(Command(resume="no"), self.config)
        self.assertEqual(result["done"], ["support", "decline"])
        self.assertEqual(self.path.read_bytes(), before)
        self.email.assert_not_called()

    def test_marketing_only_drafts(self):
        self.route.return_value = Decision(next="marketing", reason="hiring post requested")
        with patch("agents.model") as model:
            model.return_value.invoke.return_value.content = "Hiring a Junior Data Analyst."
            result = self.start("Owner: Draft a hiring post.")
        self.assertIn(get_hiring_round.invoke({})["role"], result["post"])
        self.assertEqual(result["done"], ["marketing"])
        self.assertFalse(self.path.exists())

    def test_log_records_decisions_and_steps(self):
        with self.assertLogs("team", level="INFO") as log:
            self.start()
            graph.invoke(Command(resume="yes"), self.config)
        trace = "\n".join(log.output)
        for entry in ("supervisor -> support (recruiter needs help)", "support: draft prepared",
                      "supervisor -> manager_approval", "manager_approval: approved",
                      "operations: saved", "supervisor -> FINISH"):
            self.assertIn(entry, trace)

    def test_incomplete_request(self):
        self.read.return_value = SupportRequest(action="clarify", clarification="Which candidate?")
        result = self.start("Save a SQL question.")
        self.assertIn("Which candidate?", result["reply"])
        self.assertNotIn("__interrupt__", result)

    def test_supervisor_without_completion_rules_hits_limit(self):
        def repeat(state):
            logging.getLogger("team").info("supervisor -> support (completion rules disabled)")
            return {"next": "support"}

        experiment = build_team(repeat)
        self.config["recursion_limit"] = 6
        with self.assertLogs("team", level="INFO") as log, self.assertRaises(GraphRecursionError):
            experiment.invoke({"message": "Save for Candidate B, SQL: " + self.draft.interview_question,
                               "done": []}, self.config)
        self.assertGreater(sum("supervisor -> support" in line for line in log.output), 1)
        self.assertFalse(self.path.exists())
