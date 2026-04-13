from __future__ import annotations

import pathlib
import sys
import unittest
from datetime import UTC, datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from gcp_pulse.reporting import (
    ApiUsageBreakdownEntry,
    ApiUsageSummary,
    format_api_usage_summary,
    format_period_timestamp,
    sort_api_usage_breakdown,
)


class ReportingTests(unittest.TestCase):
    def test_format_period_timestamp_renders_utc(self) -> None:
        self.assertEqual(
            format_period_timestamp(datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC)),
            "2026-04-13 15:00:00 UTC",
        )

    def test_format_api_usage_summary(self) -> None:
        summary = ApiUsageSummary(
            project_id="demo-project",
            start_time=datetime(2026, 4, 6, 15, 0, 0, tzinfo=UTC),
            end_time=datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC),
            total_requests=12345,
            breakdown=(
                ApiUsageBreakdownEntry("storage.googleapis.com", 345),
                ApiUsageBreakdownEntry("compute.googleapis.com", 12000),
            ),
        )

        self.assertEqual(
            format_api_usage_summary(summary),
            "Project: demo-project\nPeriod: 2026-04-06 15:00:00 UTC to 2026-04-13 15:00:00 UTC\nTotal API requests: 12345\nBreakdown by API:\n- compute.googleapis.com: 12000\n- storage.googleapis.com: 345",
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
