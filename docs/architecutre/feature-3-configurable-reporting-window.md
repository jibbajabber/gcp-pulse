# Feature 3: Configurable Reporting Window

## Summary

Extend the CLI so API usage totals can be reported for a configurable number of days instead of only a single day. The default behaviour should remain the current one-day summary, while allowing callers to request an N-day reporting window with minimal extra configuration.

## Goals

- Allow the CLI to report usage totals for more than one day.
- Keep the default one-day behaviour unchanged for backwards compatibility.
- Define clear rules for how `--date` and the new day-window setting interact.
- Preserve the current total and per-API breakdown output, but make the reporting period explicit.
- Keep the implementation simple and easy to test.

## Non-Goals

- No hourly reporting.
- No arbitrary start-date and end-date range selection yet.
- No trend charts, comparisons, or day-by-day breakdown output yet.
- No scheduling or persistent configuration storage yet.

## Problem Statement

The current utility reports usage for a single reporting day only. That is sufficient for a daily check, but it makes it awkward to answer simple questions such as:

- how many API requests were made over the last 7 days
- which APIs were used most heavily over the last 30 days
- what total usage looked like over a recent period ending on a specific date

Users should be able to request a multi-day total without having to run the tool repeatedly and combine the numbers themselves.

## Proposed CLI Behaviour

Add a new optional CLI argument:

- `--days`

Rules:

- `--days` must be an integer greater than or equal to `1`
- the default value should be `1`
- when `--days 1` is used, behaviour should match the current implementation
- when `--date` is omitted, the reporting window should end on the previous UTC day, consistent with current behaviour
- when `--date YYYY-MM-DD` is provided, that date should be treated as the inclusive end of the reporting window

Examples:

```bash
python3 -m gcp_pulse.cli --api-summary --project my-project
python3 -m gcp_pulse.cli --api-summary --project my-project --days 7
python3 -m gcp_pulse.cli --api-summary --project my-project --date 2026-04-11 --days 30
```

## Reporting Window Semantics

The reporting window should be defined as a count of completed UTC calendar days.

Examples:

- if `--date 2026-04-11 --days 1` is used, the reporting window is `2026-04-11`
- if `--date 2026-04-11 --days 7` is used, the reporting window is `2026-04-05` through `2026-04-11`, inclusive
- if `--date` is omitted and today is `2026-04-13` UTC, then:
  - `--days 1` reports `2026-04-12`
  - `--days 7` reports `2026-04-06` through `2026-04-12`

This keeps the tool focused on completed daily windows and avoids partial-day ambiguity.

## Proposed Implementation Direction

Implement the feature by extending the existing configuration, Monitoring query helpers, and reporting formatter.

- configuration layer:
  - add `days` to the validated summary configuration
  - validate that `days >= 1`
  - compute the reporting window from `report_date` and `days`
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

For a one-day report, the output can remain close to the current format:

```text
Project: my-project
Date: 2026-04-11 17:33:38
Total API requests: 12345
Breakdown by API:
- compute.googleapis.com: 12000
- storage.googleapis.com: 345
```

For a multi-day report, the output should use a period label instead of implying a single day:

```text
Project: my-project
Period: 2026-04-05 to 2026-04-11 17:33:38
Total API requests: 84567
Breakdown by API:
- compute.googleapis.com: 80123
- storage.googleapis.com: 4444
```

The exact label text can be finalised during implementation, but the distinction between a single day and a multi-day window should be clear.

## Design Notes

- Backwards compatibility matters: existing one-day usage should keep working without new flags.
- The implementation should avoid introducing separate code paths for one day versus many days when a shared interval-based approach is sufficient.
- The formatter should remain simple text output.
- The breakdown should remain sorted by request count descending.

## Validation And Error Handling

The CLI should reject invalid `--days` values clearly.

Examples of invalid input:

- `--days 0`
- `--days -3`
- `--days abc`

Error messages should be explicit that `--days` must be a positive integer.

## Acceptance Criteria

- The CLI accepts an optional `--days` argument.
- The default behaviour remains a one-day report ending on the previous UTC day.
- `--date` and `--days` together define an inclusive reporting window ending on the given date.
- The Monitoring retrieval logic can aggregate totals across the full requested window.
- The output makes the reporting period clear for both one-day and multi-day reports.
- Unit tests cover argument validation, reporting-window calculation, and summary formatting for both one-day and multi-day cases.

## Risks And Open Questions

- The Monitoring aggregation settings may need to be adjusted so multi-day totals are computed correctly without double-counting.
- A large reporting window could increase the number of returned aligned points or time series, which may affect query cost and latency.
- The final output label may need a small formatting decision:
  - keep `Date:` for one day and use `Period:` for multi-day output
  - or always use `Period:` for consistency

## Follow-On Work

- Add support for explicit start and end dates if users need calendar-range queries beyond an N-day window.
- Consider optional day-by-day output if aggregated N-day totals are not sufficient.
