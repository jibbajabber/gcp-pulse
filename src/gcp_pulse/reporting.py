"""Reporting helpers for gcp_pulse."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterable


@dataclass(frozen=True)
class ApiUsageBreakdownEntry:
    """A single API usage breakdown entry."""

    service: str
    request_count: int


@dataclass(frozen=True)
class DailyApiUsageSummary:
    """A single-day API usage summary for a GCP project."""

    project_id: str
    report_date: date
    total_requests: int
    breakdown: tuple[ApiUsageBreakdownEntry, ...] = ()


def sort_api_usage_breakdown(
    breakdown: Iterable[ApiUsageBreakdownEntry],
) -> tuple[ApiUsageBreakdownEntry, ...]:
    """Return breakdown entries sorted by request volume, then service name."""
    return tuple(
        sorted(
            breakdown,
            key=lambda entry: (-entry.request_count, entry.service),
        )
    )


def get_current_local_time() -> datetime:
    """Return the current local time for report rendering."""
    return datetime.now().astimezone()


def format_daily_api_usage_summary(summary: DailyApiUsageSummary) -> str:
    """Render a daily API usage summary as simple text."""
    local_time = get_current_local_time()
    lines = [
        f"Project: {summary.project_id}",
        f"Date: {summary.report_date.isoformat()} {local_time.strftime('%H:%M:%S')}",
        f"Total API requests: {summary.total_requests}",
    ]

    if summary.breakdown:
        lines.append("Breakdown by API:")
        lines.extend(
            f"- {entry.service}: {entry.request_count}"
            for entry in sort_api_usage_breakdown(summary.breakdown)
        )

    return "\n".join(lines)
