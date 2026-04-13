# Feature 2: GCP API Summary Retrieval

## Summary

Extend the CLI so the API summary handler can retrieve daily API usage information from Google Cloud for a given project and print a summary to stdout. This feature should favour the simplest, most maintainable, and most hands-off authentication and retrieval approach.

## Discovery Outcome

The preferred implementation path is to use Cloud Monitoring and query the Google API usage metric:

- `serviceruntime.googleapis.com/api/request_count`

This metric is documented by Google Cloud as the completed request count for API usage and is available at the project level. For API-usage reporting, the relevant monitored resource is `consumed_api`.

## Goals

- Identify the simplest practical approach to retrieve daily API usage data from GCP.
- Prefer a hands-off authentication model suitable for automation.
- Update the handler library so the CLI can retrieve usage data for a specified project.
- Print the API summary locally for now.

## Non-Goals

- No scheduling or deployment automation yet.
- No advanced reporting, alerting, or trend analysis yet.

## Problem Statement

We need a reliable way to retrieve API request counts per day for a GCP project. The design should minimise operational friction and avoid interactive authentication wherever possible.

## Preferred Authentication Approach

The default approach should use Application Default Credentials (ADC), with a service account in automated environments.

Reasons:

- It is the standard authentication path used by Google Cloud client libraries.
- It is suitable for unattended CLI execution.
- It avoids user-interactive login flows in production.
- It supports a clean local-development path as well as hosted execution.
- It can be scoped with least-privilege IAM roles.

Authentication rules for this project:

- In production, prefer an attached service account discovered through ADC.
- For local development, allow ADC via `GOOGLE_APPLICATION_CREDENTIALS`.
- Avoid baking credential-loading complexity into the application if the Google client library can obtain credentials through ADC directly.
- Treat raw service account key files as a development fallback, not the preferred production approach.

## Selected Retrieval Approach

Use the Cloud Monitoring API through the Python `google-cloud-monitoring` client library.

Selected metric:

- `serviceruntime.googleapis.com/api/request_count`

Reason this is the current best choice:

- it is explicitly documented as request count
- it is available at the project level
- it supports API-usage reporting through the `consumed_api` monitored resource
- it is queryable through the standard Monitoring time-series API
- it avoids inventing usage calculations from billing or audit logs

Important metric characteristics:

- metric kind: `DELTA`
- value type: `INT64`
- sampling cadence: every 60 seconds
- visibility delay: data may take up to 1800 seconds to become visible

This visibility delay means the tool should report completed daily windows, not attempt near-real-time totals for the current half hour.

## Proposed Implementation Direction

Implement the handler using a small Cloud Monitoring client wrapper:

- configuration layer:
  - read project identifier
  - optionally read a reporting date
  - rely on Application Default Credentials
- GCP client layer:
  - construct a Monitoring `MetricServiceClient`
  - query `serviceruntime.googleapis.com/api/request_count`
  - filter to API-usage time series using the `consumed_api` monitored resource
  - request a full-day interval
  - align time series before aggregation
  - aggregate matching time series into a total and per-API breakdown by consumed API service name
- reporting layer:
  - aggregate and format the response into a simple printed summary
- handler layer:
  - call the GCP client/reporting code and print the summary

Planned query shape:

- project scope: `projects/<project-id>`
- metric filter: `metric.type = "serviceruntime.googleapis.com/api/request_count"`
- reporting mode: total daily request count for the whole project plus a per-API breakdown by consumed API service name

Because this is a delta metric, aggregation should explicitly align time series and then reduce them. Cloud Monitoring documentation states that time series must be aligned before they can be reduced.

## CLI Behaviour

The CLI should evolve from the scaffold so the API summary handler:

- accepts the target GCP project
- authenticates using ADC
- retrieves API usage data
- prints a daily API summary to stdout

## Output Expectations

The initial printed output can be simple text, for example:

```text
Project: my-project
Date: 2026-04-11
Total API requests: 12345
Breakdown by API:
- compute.googleapis.com: 12000
- storage.googleapis.com: 345
```

## IAM Requirements

The service account should have the minimum permissions required to read Monitoring time series.

Initial role target:

- `roles/monitoring.viewer`

This role includes read access needed for Monitoring data, including `monitoring.timeSeries.list`.

## Operational Prerequisites

Before a local JSON service account key can be used as a fallback credential source, the Google Cloud organisation policy setup may need additional work.

Current status:

- service account key creation is currently blocked
- this appears to be due to the `iam.disableServiceAccountKeyCreation` organisation policy
- a project-only exemption may not be sufficient
- the exemption may need to be applied directly to the target service account using tags

Remaining tasks:

1. Confirm the effective policy blocking key creation is `constraints/iam.disableServiceAccountKeyCreation`.
2. Ensure the required organisation-level IAM roles are available:
   - `roles/orgpolicy.policyAdmin`
   - `roles/resourcemanager.tagAdmin`
   - `roles/resourcemanager.tagUser`
3. Create or confirm the organisation tag key and values:
   - `disableServiceAccountKeyCreation=enforced`
   - `disableServiceAccountKeyCreation=not_enforced`
4. Attach the `not_enforced` tag value directly to the target service account, not just the project.
5. Verify the organisation policy rule condition matches the same tag key and value used on the service account.
6. Re-test service account key creation after policy propagation.
7. If key creation remains blocked, capture the exact error and verify whether another organisation policy or deny policy is involved.

Notes:

- the preferred production authentication path remains ADC with an attached service account
- a downloadable JSON service account key should remain a local-development fallback only
- if key creation proves too costly or too restricted operationally, the project should continue with ADC-only documentation and setup

## Acceptance Criteria

- The feature documents the preferred GCP authentication approach.
- The implementation plan identifies the simplest viable GCP data source for daily API request counts.
- The CLI handler can retrieve data for a given project and print a summary.
- Unit tests cover the logic that transforms retrieved data into the printed summary.
- External GCP calls are isolated behind testable interfaces.

## Risks And Open Questions

- The exact filter and aggregation settings must be validated against real project data during implementation.
- Some APIs may have usage characteristics that make a per-service breakdown more useful than a single total.
- Reporting-day boundaries should be chosen explicitly, likely UTC first, then made configurable later if needed.
- Local development credentials should be documented carefully so the code stays ADC-first and does not grow custom auth branches.
- Organisation policy enforcement for service account key creation may require service-account-level tag bindings and additional admin permissions before local key-based auth can be used.
