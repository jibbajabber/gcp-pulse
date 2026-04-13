# Feature 3: Configurable Reporting Window

## Summary

Extend the CLI so API usage totals can be reported for a configurable rolling window instead of only a single daily summary. The default behaviour should report the last 24 hours from the current time, while allowing callers to request the last N days of data with minimal extra configuration.

## Goals

- Allow the CLI to report usage totals for more than one day.
- Make the default report cover the last 24 hours from the current time.
- Define clear rolling-window semantics for the new day-window setting.
- Preserve the current total and per-API breakdown output, but make the reporting period explicit.
- Keep the implementation simple and easy to test.

## Non-Goals

- No hourly reporting.
- No arbitrary start-time and end-time range selection yet.
- No completed UTC calendar day reporting in this feature.
- No trend charts, comparisons, or day-by-day breakdown output yet.
- No scheduling or persistent configuration storage yet.

## Problem Statement

The current utility reports usage for a single reporting day only. That is sufficient for a daily check, but it makes it awkward to answer simple questions such as:

- how many API requests were made over the last 7 days
- which APIs were used most heavily over the last 30 days
- what total usage looked like over a recent period ending on a specific date

Users should be able to request a multi-day rolling total without having to run the tool repeatedly and combine the numbers themselves.

## Proposed CLI Behaviour

Add a new optional CLI argument:

- `--days`

Rules:

- `--days` must be an integer greater than or equal to `1`
- the default value should be `1`
- when `--days 1` is used, the reporting window is the last 24 hours from the current time
- when `--days 7` is used, the reporting window is the last 7 x 24 hours from the current time
- this feature does not add `--date`, `--start-date`, or `--end-date`

Examples:

```bash
python3 -m gcp_pulse.cli --api-summary --project my-project
python3 -m gcp_pulse.cli --api-summary --project my-project --days 7
python3 -m gcp_pulse.cli --api-summary --project my-project --days 30
```

## Reporting Window Semantics

The reporting window should be defined as a rolling duration ending at the current time.

Examples:

- if the current time is `2026-04-13 15:00:00 UTC` and `--days 1` is used, the reporting window is `2026-04-12 15:00:00 UTC` through `2026-04-13 15:00:00 UTC`
- if the current time is `2026-04-13 15:00:00 UTC` and `--days 7` is used, the reporting window is `2026-04-06 15:00:00 UTC` through `2026-04-13 15:00:00 UTC`

This keeps the tool aligned with the operational question users actually want answered: what happened over the last N days from right now.

## Proposed Implementation Direction

Implement the feature by extending the existing configuration, Monitoring query helpers, and reporting formatter.

- configuration layer:
  - add `days` to the validated summary configuration
  - validate that `days >= 1`
  - compute the rolling reporting window from the current time and `days`
- GCP client layer:
  - request a Monitoring interval spanning the whole window
  - continue using `serviceruntime.googleapis.com/api/request_count`
  - continue grouping by consumed API service name
  - sum all aligned values within the requested interval
- reporting layer:
  - render the reporting period clearly
  - keep the current total and per-API breakdown shape
- handler layer:
  - pass the configured day window through to the GCP client

## Output Expectations

The output should make the reporting window explicit.

For a one-day rolling report, the output should show the time range clearly:

```text
Project: my-project
Period: 2026-04-12 15:00:00 UTC to 2026-04-13 15:00:00 UTC
Total API requests: 12345
Breakdown by API:
- compute.googleapis.com: 12000
- storage.googleapis.com: 345
```

For a multi-day report, the output should use a period label instead of implying a single day:

```text
Project: my-project
Period: 2026-04-06 15:00:00 UTC to 2026-04-13 15:00:00 UTC
Total API requests: 84567
Breakdown by API:
- compute.googleapis.com: 80123
- storage.googleapis.com: 4444
```

The exact timestamp formatting can be finalised during implementation, but the rolling time window should be explicit.

## Design Notes

- The implementation should avoid introducing separate code paths for one day versus many days when a shared interval-based approach is sufficient.
- The formatter should remain simple text output.
- The breakdown should remain sorted by request count descending.
- This feature intentionally prefers rolling windows over completed-day reporting because that better matches the immediate operational use case.

## Validation And Error Handling

The CLI should reject invalid `--days` values clearly.

Examples of invalid input:

- `--days 0`
- `--days -3`
- `--days abc`

Error messages should be explicit that `--days` must be a positive integer.

## Acceptance Criteria

- The CLI accepts an optional `--days` argument.
- The default behaviour becomes a rolling 24-hour report ending at the current time.
- `--days` defines a rolling window of `N x 24` hours ending at the current time.
- The Monitoring retrieval logic can aggregate totals across the full requested window.
- The output makes the reporting period clear for both one-day and multi-day reports.
- Unit tests cover argument validation, reporting-window calculation, and summary formatting for both one-day and multi-day cases.

## Risks And Open Questions

- The Monitoring aggregation settings may need to be adjusted so multi-day totals are computed correctly without double-counting.
- A large reporting window could increase the number of returned aligned points or time series, which may affect query cost and latency.
- The final output label and timestamp formatting may need a small formatting decision:
  - always use `Period:` for consistency
  - choose whether timestamps should be rendered in UTC only or in a configurable local format

## Follow-On Work

- Add support for explicit start and end times if users need arbitrary ranges beyond an N-day rolling window.
- Consider a separate completed-day reporting mode if users later need UTC calendar day summaries.
- Consider optional day-by-day output if aggregated N-day totals are not sufficient.
