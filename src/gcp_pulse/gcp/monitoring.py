"""Cloud Monitoring client helpers for API usage retrieval."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from gcp_pulse.reporting import (
    ApiUsageBreakdownEntry,
    ApiUsageSummary,
    sort_api_usage_breakdown,
)

REQUEST_COUNT_METRIC_TYPE = "serviceruntime.googleapis.com/api/request_count"
CONSUMED_API_RESOURCE_TYPE = "consumed_api"


def _import_monitoring_v3():
    try:
        from google.cloud import monitoring_v3
    except ImportError as exc:
        raise RuntimeError(
            "google-cloud-monitoring is required; install dependencies in the project virtual environment"
        ) from exc
    return monitoring_v3


def _import_service_account():
    try:
        from google.oauth2 import service_account
    except ImportError as exc:
        raise RuntimeError(
            "google-cloud-monitoring is required; install dependencies in the project virtual environment"
        ) from exc
    return service_account


def build_project_name(project_id: str) -> str:
    """Build a Monitoring project resource name."""
    return f"projects/{project_id}"


def build_request_count_filter() -> str:
    """Build the Monitoring filter for API request counts."""
    return (
        f'metric.type = "{REQUEST_COUNT_METRIC_TYPE}" '
        f'AND resource.type = "{CONSUMED_API_RESOURCE_TYPE}"'
    )


def build_time_interval(start_time: datetime, end_time: datetime):
    """Build a Monitoring TimeInterval for the report window."""
    monitoring_v3 = _import_monitoring_v3()

    return monitoring_v3.TimeInterval(
        {
            "start_time": {"seconds": int(start_time.timestamp())},
            "end_time": {"seconds": int(end_time.timestamp())},
        }
    )


def build_daily_aggregation():
    """Build Monitoring aggregation for daily per-series request counts."""
    monitoring_v3 = _import_monitoring_v3()

    return monitoring_v3.Aggregation(
        {
            "alignment_period": {"seconds": 86400},
            "per_series_aligner": monitoring_v3.Aggregation.Aligner.ALIGN_SUM,
        }
    )


def extract_point_value(point) -> int:
    """Extract an integer value from a Monitoring point."""
    value = point.value
    if getattr(value, "int64_value", 0):
        return int(value.int64_value)
    if getattr(value, "double_value", 0):
        return int(value.double_value)
    return 0


def build_metric_service_client(credentials_file: Path | None = None):
    """Build a Monitoring client using ADC or an explicit service account key file."""
    monitoring_v3 = _import_monitoring_v3()
    if credentials_file is None:
        return monitoring_v3.MetricServiceClient()

    service_account = _import_service_account()
    credentials = service_account.Credentials.from_service_account_file(
        str(credentials_file)
    )
    return monitoring_v3.MetricServiceClient(credentials=credentials)


def extract_service_name(series) -> str:
    """Extract the API service name from a Monitoring time series."""
    resource = getattr(series, "resource", None)
    labels = getattr(resource, "labels", None)
    if labels is None:
        return "unknown"
    return labels.get("service", "unknown")


def fetch_api_usage_summary(
    project_id: str,
    start_time: datetime,
    end_time: datetime,
    credentials_file: Path | None = None,
) -> ApiUsageSummary:
    """Fetch an API usage summary from Cloud Monitoring."""
    monitoring_v3 = _import_monitoring_v3()

    client = build_metric_service_client(credentials_file)
    series_iter = client.list_time_series(
        request={
            "name": build_project_name(project_id),
            "filter": build_request_count_filter(),
            "interval": build_time_interval(start_time, end_time),
            "view": monitoring_v3.ListTimeSeriesRequest.TimeSeriesView.FULL,
            "aggregation": build_daily_aggregation(),
        }
    )

    service_totals: dict[str, int] = {}
    for series in series_iter:
        if not series.points:
            continue
        service_name = extract_service_name(series)
        point_value = sum(extract_point_value(point) for point in series.points)
        service_totals[service_name] = service_totals.get(service_name, 0) + point_value

    breakdown = sort_api_usage_breakdown(
        ApiUsageBreakdownEntry(service=service, request_count=request_count)
        for service, request_count in service_totals.items()
    )

    return ApiUsageSummary(
        project_id=project_id,
        start_time=start_time,
        end_time=end_time,
        total_requests=sum(service_totals.values()),
        breakdown=breakdown,
    )
