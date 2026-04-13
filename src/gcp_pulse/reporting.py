"""Reporting helpers for gcp_pulse."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Iterable


@dataclass(frozen=True)
class ApiUsageBreakdownEntry:
    """A single API usage breakdown entry."""

    service: str
    request_count: int


@dataclass(frozen=True)
class ApiUsageSummary:
    """An API usage summary for a GCP project over a rolling time window."""

    project_id: str
    start_time: datetime
    end_time: datetime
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


def format_period_timestamp(value: datetime) -> str:
    """Render a report boundary timestamp in UTC."""
    utc_value = value.astimezone(UTC)
    return utc_value.strftime("%Y-%m-%d %H:%M:%S UTC")


def format_api_usage_summary(summary: ApiUsageSummary) -> str:
    """Render an API usage summary as simple text."""
    lines = [
        f"Project: {summary.project_id}",
        f"Period: {format_period_timestamp(summary.start_time)} to {format_period_timestamp(summary.end_time)}",
        f"Total API requests: {summary.total_requests}",
    ]

    if summary.breakdown:
        lines.append("Breakdown by API:")
        lines.extend(
            f"- {entry.service}: {entry.request_count}"
            for entry in sort_api_usage_breakdown(summary.breakdown)
        )

    return "\n".join(lines)
