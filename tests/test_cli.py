from __future__ import annotations

import io
import pathlib
import sys
import unittest
from datetime import UTC, datetime
from contextlib import redirect_stdout
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from gcp_pulse.cli import get_arg_parser, main
from gcp_pulse.reporting import ApiUsageBreakdownEntry, ApiUsageSummary


class CliTests(unittest.TestCase):
    def test_parser_selects_api_summary_handler(self) -> None:
        args = get_arg_parser().parse_args(["--api-summary", "--project", "demo-project"])

        self.assertTrue(args.api_summary)
        self.assertEqual(args.handler_function.__name__, "api_summary")
        self.assertEqual(args.project, "demo-project")
        self.assertEqual(args.days, 1)
        self.assertIsNone(args.credentials_file)

    def test_main_dispatches_to_handler_and_prints_message(self) -> None:
        stdout = io.StringIO()

        summary = ApiUsageSummary(
            project_id="demo-project",
            start_time=datetime(2026, 4, 12, 15, 0, 0, tzinfo=UTC),
            end_time=datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC),
            total_requests=12345,
            breakdown=(
                ApiUsageBreakdownEntry("compute.googleapis.com", 12000),
                ApiUsageBreakdownEntry("storage.googleapis.com", 345),
            ),
        )

        with patch("gcp_pulse.handlers.fetch_api_usage_summary", return_value=summary):
            with redirect_stdout(stdout):
                exit_code = main(["--api-summary", "--project", "demo-project"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            stdout.getvalue().strip(),
            "Project: demo-project\nPeriod: 2026-04-12 15:00:00 UTC to 2026-04-13 15:00:00 UTC\nTotal API requests: 12345\nBreakdown by API:\n- compute.googleapis.com: 12000\n- storage.googleapis.com: 345",
        )

    def test_main_accepts_project_argument(self) -> None:
        args = get_arg_parser().parse_args(["--api-summary", "--project", "demo-project"])

        self.assertEqual(args.project, "demo-project")

    def test_main_accepts_days_argument(self) -> None:
        args = get_arg_parser().parse_args(["--api-summary", "--project", "demo-project", "--days", "7"])

        self.assertEqual(args.days, "7")

    def test_main_accepts_credentials_file_argument(self) -> None:
        args = get_arg_parser().parse_args(
            ["--api-summary", "--project", "demo-project", "--credentials-file", "/tmp/key.json"]
        )

        self.assertEqual(args.credentials_file, "/tmp/key.json")

    def test_main_requires_project_argument(self) -> None:
        with self.assertRaises(SystemExit):
            get_arg_parser().parse_args(["--api-summary"])


if __name__ == "__main__":
    unittest.main()
