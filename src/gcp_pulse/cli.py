"""CLI entrypoint for gcp_pulse."""

from __future__ import annotations

import argparse

from gcp_pulse.handlers import api_summary


def get_arg_parser() -> argparse.ArgumentParser:
    """Build the top-level argument parser."""
    parser = argparse.ArgumentParser(prog="gcp-pulse")
    parser.add_argument(
        "--api-summary",
        action="store_true",
        required=True,
        help="Run the API summary handler.",
    )
    parser.add_argument(
        "--project",
        required=True,
        help="GCP project identifier.",
    )
    parser.add_argument(
        "--date",
        default=None,
        help="Reporting date in YYYY-MM-DD format. Defaults to the previous UTC day.",
    )
    parser.add_argument(
        "--credentials-file",
        default=None,
        help="Path to a service account JSON key file. Defaults to Application Default Credentials.",
    )
    parser.set_defaults(handler_function=api_summary)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and dispatch to the configured handler."""
    args = get_arg_parser().parse_args(argv)
    return args.handler_function(args)


if __name__ == "__main__":
    raise SystemExit(main())
