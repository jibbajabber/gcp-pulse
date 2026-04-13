"""CLI handlers for gcp_pulse."""

from __future__ import annotations

import argparse

from gcp_pulse.config import get_api_summary_config
from gcp_pulse.gcp.monitoring import fetch_daily_api_usage_summary
from gcp_pulse.reporting import format_daily_api_usage_summary

def api_summary(args: argparse.Namespace) -> int:
    """Handle the API summary command."""
    config = get_api_summary_config(args)
    summary = fetch_daily_api_usage_summary(
        config.project_id,
        config.report_date,
        credentials_file=config.credentials_file,
    )
    print(format_daily_api_usage_summary(summary))
    return 0
