# gcp-pulse

A Python CLI for retrieving daily Google Cloud API usage summaries for a project. It retrieves a daily total and per-API breakdown from Google Cloud Monitoring and prints the summary locally.

## Status

Feature progress:

- Feature 1: CLI scaffold with handler dispatch and unit tests - complete
- Feature 2: GCP API summary retrieval - complete
- Feature 3: configurable reporting window - complete

## Setup

Create and use a virtual environment before installing any packages:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

Do not install Python packages outside the project virtual environment.

## Usage

The project uses Application Default Credentials for Google Cloud authentication. In local development, you can either set `GOOGLE_APPLICATION_CREDENTIALS` or pass a service account key file directly:

```bash
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
```

Or:

```bash
python3 -m gcp_pulse.cli --api-summary --project my-project --credentials-file /path/to/service-account.json
```

Run the CLI:

```bash
python3 -m gcp_pulse.cli --api-summary --project my-project
```

Expected output:

```text
Project: my-project
Period: 2026-04-12 17:33:38 UTC to 2026-04-13 17:33:38 UTC
Total API requests: 12345
Breakdown by API:
- compute.googleapis.com: 12000
- storage.googleapis.com: 345
```

Request a longer rolling window:

```bash
python3 -m gcp_pulse.cli --api-summary --project my-project --days 7
```

`--days` must be a positive integer. The default is `1`, which reports the last 24 hours from the current time. `--days 7` reports the last 7 x 24 hours from the current time.

## GCP Access

The current implementation queries Cloud Monitoring for:

- `serviceruntime.googleapis.com/api/request_count`

It targets the `consumed_api` monitored resource, groups by API service name, and aggregates the previous UTC day by default.
It targets the `consumed_api` monitored resource and aggregates a rolling trailing window ending at the current time.

For least-privilege access, start with:

- `roles/monitoring.viewer`

## Cost Notes

This design is intended to stay within Cloud Monitoring free-tier usage:

- polling every 2 hours or less frequently is a low read volume
- the first 1 million Monitoring API read calls per billing account per month are included
- after October 2, 2025, read costs are based on returned time series, so keeping the query to a single daily total helps minimise billable usage

If a project produces a very large number of matching time series, costs should be reviewed, but the default total-only query shape is deliberately conservative.

## Tests

Run the unit tests from an activated virtual environment:

```bash
python -m unittest discover -s tests
```
