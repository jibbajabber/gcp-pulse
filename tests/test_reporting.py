from __future__ import annotations

import pathlib
import sys
import unittest
from datetime import date, datetime, timezone
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from gcp_pulse.reporting import (
    ApiUsageBreakdownEntry,
    DailyApiUsageSummary,
    format_daily_api_usage_summary,
    sort_api_usage_breakdown,
)


class ReportingTests(unittest.TestCase):
    def test_format_daily_api_usage_summary(self) -> None:
        summary = DailyApiUsageSummary(
            project_id="demo-project",
            report_date=date(2026, 4, 11),
            total_requests=12345,
            breakdown=(
                ApiUsageBreakdownEntry("storage.googleapis.com", 345),
                ApiUsageBreakdownEntry("compute.googleapis.com", 12000),
            ),
        )

        with patch(
            "gcp_pulse.reporting.get_current_local_time",
            return_value=datetime(2026, 4, 13, 18, 30, 0, tzinfo=timezone.utc),
        ):
            self.assertEqual(
                format_daily_api_usage_summary(summary),
                "Project: demo-project\nDate: 2026-04-11 18:30:00\nTotal API requests: 12345\nBreakdown by API:\n- compute.googleapis.com: 12000\n- storage.googleapis.com: 345",
            )

    def test_sort_api_usage_breakdown_orders_by_count_then_service(self) -> None:
        breakdown = sort_api_usage_breakdown(
            [
                ApiUsageBreakdownEntry("b.googleapis.com", 5),
                ApiUsageBreakdownEntry("a.googleapis.com", 5),
                ApiUsageBreakdownEntry("c.googleapis.com", 10),
            ]
        )

        self.assertEqual(
            breakdown,
            (
                ApiUsageBreakdownEntry("c.googleapis.com", 10),
                ApiUsageBreakdownEntry("a.googleapis.com", 5),
                ApiUsageBreakdownEntry("b.googleapis.com", 5),
            ),
        )
