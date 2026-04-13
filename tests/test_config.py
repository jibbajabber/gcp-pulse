from __future__ import annotations

import argparse
import pathlib
import sys
import tempfile
import unittest
from datetime import UTC, datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from gcp_pulse.config import (
    get_api_summary_config,
    get_rolling_window,
    parse_credentials_file,
    parse_days,
)


class ConfigTests(unittest.TestCase):
    def test_parse_days_rejects_non_numeric_value(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_days("abc")

    def test_parse_days_rejects_zero(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_days("0")

    def test_parse_days_accepts_positive_integer(self) -> None:
        self.assertEqual(parse_days("7"), 7)

    def test_parse_credentials_file_accepts_existing_file(self) -> None:
        with tempfile.NamedTemporaryFile() as tmp:
            self.assertEqual(parse_credentials_file(tmp.name), pathlib.Path(tmp.name))

    def test_parse_credentials_file_rejects_missing_file(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_credentials_file("/tmp/does-not-exist.json")

    def test_get_api_summary_config_requires_project(self) -> None:
        args = argparse.Namespace(project=None, days=1, credentials_file=None)

        with self.assertRaises(ValueError):
            get_api_summary_config(args)

    def test_get_rolling_window_uses_trailing_days(self) -> None:
        end_time = datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC)

        self.assertEqual(
            get_rolling_window(end_time, 7),
            (
                datetime(2026, 4, 6, 15, 0, 0, tzinfo=UTC),
                datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC),
            ),
        )

    def test_get_api_summary_config_builds_config(self) -> None:
        with tempfile.NamedTemporaryFile() as tmp:
            args = argparse.Namespace(
                project="demo-project",
                days="7",
                credentials_file=tmp.name,
            )

            with unittest.mock.patch(
                "gcp_pulse.config.get_current_utc_time",
                return_value=datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC),
            ):
                config = get_api_summary_config(args)

        self.assertEqual(config.project_id, "demo-project")
        self.assertEqual(config.start_time, datetime(2026, 4, 6, 15, 0, 0, tzinfo=UTC))
        self.assertEqual(config.end_time, datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC))
        self.assertEqual(config.days, 7)
        self.assertEqual(config.credentials_file, pathlib.Path(tmp.name))
