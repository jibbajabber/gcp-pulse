"""Configuration helpers for gcp_pulse."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path


@dataclass(frozen=True)
class ApiSummaryConfig:
    """Validated configuration for an API summary request."""

    project_id: str
    report_date: date
    credentials_file: Path | None


def parse_report_date(value: str | None) -> date:
    """Parse an ISO date or default to the previous UTC day."""
    if value is None:
        return (datetime.now(UTC) - timedelta(days=1)).date()

    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"invalid date {value!r}; expected YYYY-MM-DD"
        ) from exc


def parse_credentials_file(value: str | None) -> Path | None:
    """Parse and validate an optional service account credentials file path."""
    if value is None:
        return None

    path = Path(value).expanduser()
    if not path.is_file():
        raise argparse.ArgumentTypeError(
            f"invalid credentials file {value!r}; expected a readable file path"
        )
    return path


def get_api_summary_config(args: argparse.Namespace) -> ApiSummaryConfig:
    """Build validated API summary config from parsed CLI arguments."""
    if not args.project:
        raise ValueError("--project is required for API summary retrieval")

    return ApiSummaryConfig(
        project_id=args.project,
        report_date=parse_report_date(args.date),
        credentials_file=parse_credentials_file(args.credentials_file),
    )
