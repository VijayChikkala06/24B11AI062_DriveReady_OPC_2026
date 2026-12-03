import csv
import smtplib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import tools
from tools import FollowUp, save_follow_up, save_follow_up_sheet, send_email

HEADERS = ["candidate_id", "skill", "interview_question"]


class FakeWorksheet:
    """Stands in for a gspread worksheet and records every write."""

    def __init__(self, rows=None, fail=False):
        self.rows = [list(row) for row in (rows or [])]
        self.fail = fail
        self.options = []

    def get_all_values(self):
        if self.fail:
            raise ConnectionError("Sheets is down")
        return [list(row) for row in self.rows]

    def update(self, range_name, values, value_input_option):
        self.options.append(value_input_option)
        number = int(range_name.split(":")[0][1:])
        while len(self.rows) < number:
            self.rows.append(["", "", ""])
        self.rows[number - 1] = list(values[0])

    def append_row(self, values, value_input_option, table_range):
        self.options.append(value_input_option)
        self.rows.append(list(values))


class SheetAdapterTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.backup = Path(tmp) / "follow_ups.csv"
        self.draft = FollowUp(candidate_id="B", skill="Excel", interview_question="How did you build the pivot tables?")

    def test_empty_sheet_gets_headings_then_row(self):
        sheet = FakeWorksheet()
        save_follow_up_sheet(self.draft, sheet)
        self.assertEqual(sheet.rows, [HEADERS, ["B", "Excel", "How did you build the pivot tables?"]])

    def test_same_candidate_and_skill_updates_in_place(self):
        sheet = FakeWorksheet([HEADERS, ["D", "SQL", "How did you validate the joins?"], ["B", "Excel", "Old question?"]])
        save_follow_up_sheet(self.draft, sheet)
        self.assertEqual(len(sheet.rows), 3)
        self.assertEqual(sheet.rows[2], ["B", "Excel", "How did you build the pivot tables?"])
        self.assertEqual(sheet.rows[1][0], "D")

    def test_day4_sheet_with_blank_rows_is_supported(self):
        sheet = FakeWorksheet([HEADERS] + [["", "", ""]] * 8 + [["D", "SQL", "How did you validate the joins?"]])
        save_follow_up_sheet(FollowUp(candidate_id="D", skill="SQL", interview_question="Why that join?"), sheet)
        self.assertEqual(sheet.rows[9], ["D", "SQL", "Why that join?"])

    def test_text_is_written_raw_so_formulas_never_run(self):
        sheet = FakeWorksheet([HEADERS])
        save_follow_up_sheet(FollowUp(candidate_id="A", skill="SQL", interview_question='=IMPORTXML("x")?'), sheet)
        self.assertEqual(set(sheet.options), {"RAW"})

    def test_sheet_success_does_not_touch_csv(self):
        sheet = FakeWorksheet([HEADERS])
        with patch("tools.follow_up_sheet", return_value=sheet):
            self.assertEqual(save_follow_up(self.draft, self.backup), "Google Sheet")
        self.assertFalse(self.backup.exists())

    def test_sheet_down_falls_back_to_csv_and_logs(self):
        with patch("tools.follow_up_sheet", return_value=FakeWorksheet(fail=True)), \
                self.assertLogs("team", level="ERROR") as log:
            self.assertEqual(save_follow_up(self.draft, self.backup), "CSV backup")
        self.assertIn("Sheets failed; saved to CSV instead", "\n".join(log.output))
        with self.backup.open(newline="") as source:
            self.assertEqual(list(csv.DictReader(source)), [self.draft.model_dump()])

    def test_unshared_or_missing_sheet_falls_back_to_csv(self):
        with patch("tools.follow_up_sheet", side_effect=FileNotFoundError("no credentials.json")), \
                self.assertLogs("team", level="ERROR"):
            self.assertEqual(save_follow_up(self.draft, self.backup), "CSV backup")
        self.assertTrue(self.backup.exists())

    def test_wrong_headings_fall_back_to_csv(self):
        sheet = FakeWorksheet([["name", "item", "qty"]])
        with patch("tools.follow_up_sheet", return_value=sheet), self.assertLogs("team", level="ERROR"):
            self.assertEqual(save_follow_up(self.draft, self.backup), "CSV backup")
        self.assertEqual(sheet.rows, [["name", "item", "qty"]])

    def test_missing_sheet_settings_raise_a_clear_error(self):
        tools.follow_up_sheet.cache_clear()
        self.addCleanup(tools.follow_up_sheet.cache_clear)
        with patch.dict("os.environ", {"SHEET_ID": ""}):
            with self.assertRaisesRegex(ValueError, "SHEET_ID"):
                tools.follow_up_sheet()


class EmailTests(unittest.TestCase):
    settings = {"GMAIL_ADDRESS": "desk@example.com", "GMAIL_APP_PASSWORD": "abcd efgh ijkl mnop"}

    def test_missing_settings_skip_without_connecting(self):
        with patch.dict("os.environ", {"GMAIL_ADDRESS": "", "GMAIL_APP_PASSWORD": ""}), \
                patch("tools.smtplib.SMTP_SSL") as smtp, self.assertLogs("team", level="WARNING"):
            self.assertFalse(send_email("manager@example.com", "Subject", "Body"))
        smtp.assert_not_called()

    def test_sends_with_app_password_over_ssl(self):
        with patch.dict("os.environ", self.settings), patch("tools.smtplib.SMTP_SSL") as smtp:
            self.assertTrue(send_email("manager@example.com", "Follow-up approved", "Receipt"))
        smtp.assert_called_once_with("smtp.gmail.com", 465, timeout=30)
        server = smtp.return_value.__enter__.return_value
        server.login.assert_called_once_with("desk@example.com", "abcdefghijklmnop")
        message = server.send_message.call_args.args[0]
        self.assertEqual((message["To"], message["Subject"]), ("manager@example.com", "Follow-up approved"))

    def test_login_failure_is_logged_not_raised(self):
        error = smtplib.SMTPAuthenticationError(535, b"Username and Password not accepted")
        with patch.dict("os.environ", self.settings), patch("tools.smtplib.SMTP_SSL") as smtp, \
                self.assertLogs("team", level="ERROR") as log:
            smtp.return_value.__enter__.return_value.login.side_effect = error
            self.assertFalse(send_email("manager@example.com", "Subject", "Body"))
        self.assertIn("Email failed", "\n".join(log.output))
