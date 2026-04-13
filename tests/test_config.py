from __future__ import annotations

import argparse
import pathlib
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from gcp_pulse.config import (
    get_api_summary_config,
    parse_credentials_file,
    parse_report_date,
)


class ConfigTests(unittest.TestCase):
    def test_parse_report_date_accepts_iso_date(self) -> None:
        self.assertEqual(parse_report_date("2026-04-11"), date(2026, 4, 11))

    def test_parse_report_date_rejects_invalid_date(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_report_date("11-04-2026")

    def test_parse_credentials_file_accepts_existing_file(self) -> None:
        with tempfile.NamedTemporaryFile() as tmp:
            self.assertEqual(parse_credentials_file(tmp.name), pathlib.Path(tmp.name))

    def test_parse_credentials_file_rejects_missing_file(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_credentials_file("/tmp/does-not-exist.json")

    def test_get_api_summary_config_requires_project(self) -> None:
        args = argparse.Namespace(project=None, date="2026-04-11", credentials_file=None)

        with self.assertRaises(ValueError):
            get_api_summary_config(args)

    def test_get_api_summary_config_builds_config(self) -> None:
        with tempfile.NamedTemporaryFile() as tmp:
            args = argparse.Namespace(
                project="demo-project",
                date="2026-04-11",
                credentials_file=tmp.name,
            )

            config = get_api_summary_config(args)

            self.assertEqual(config.project_id, "demo-project")
            self.assertEqual(config.report_date, date(2026, 4, 11))
            self.assertEqual(config.credentials_file, pathlib.Path(tmp.name))
