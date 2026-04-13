"""Configuration helpers for gcp_pulse."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path


@dataclass(frozen=True)
class ApiSummaryConfig:
    """Validated configuration for an API summary request."""

    project_id: str
    start_time: datetime
    end_time: datetime
    days: int
    credentials_file: Path | None


def parse_days(value: str | int | None) -> int:
    """Parse and validate a rolling reporting window length in days."""
    if value is None:
        return 1

    try:
        days = int(value)
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError("--days must be a positive integer") from exc

    if days < 1:
        raise argparse.ArgumentTypeError("--days must be a positive integer")

    return days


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


def get_current_utc_time() -> datetime:
    """Return the current UTC time for rolling-window calculation."""
    return datetime.now(UTC)


def get_rolling_window(end_time: datetime, days: int) -> tuple[datetime, datetime]:
    """Return the trailing rolling window for the requested number of days."""
    return end_time - timedelta(days=days), end_time


def get_api_summary_config(args: argparse.Namespace) -> ApiSummaryConfig:
    """Build validated API summary config from parsed CLI arguments."""
    if not args.project:
        raise ValueError("--project is required for API summary retrieval")

    days = parse_days(getattr(args, "days", None))
    end_time = get_current_utc_time()
    start_time, end_time = get_rolling_window(end_time, days)

    return ApiSummaryConfig(
        project_id=args.project,
        start_time=start_time,
        end_time=end_time,
        days=days,
        credentials_file=parse_credentials_file(args.credentials_file),
    )
