from __future__ import annotations

import pathlib
import sys
import unittest
from datetime import UTC, datetime
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from gcp_pulse.gcp.monitoring import (
    CONSUMED_API_RESOURCE_TYPE,
    REQUEST_COUNT_METRIC_TYPE,
    build_daily_aggregation,
    build_metric_service_client,
    build_project_name,
    build_request_count_filter,
    build_time_interval,
    extract_service_name,
    extract_point_value,
    fetch_api_usage_summary,
)


class _FakeValue:
    def __init__(self, int64_value: int = 0, double_value: float = 0.0) -> None:
        self.int64_value = int64_value
        self.double_value = double_value


class _FakePoint:
    def __init__(self, value: _FakeValue) -> None:
        self.value = value


class _FakeResource:
    def __init__(self, labels: dict[str, str] | None = None) -> None:
        self.labels = labels or {}


class _FakeSeries:
    def __init__(self, points: list[_FakePoint], service: str | None = None) -> None:
        self.points = points
        self.resource = _FakeResource(
            {} if service is None else {"service": service}
        )


class _FakeMetricServiceClient:
    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs
        self.series = []

    def list_time_series(self, request):
        self.request = request
        return self.series


class _FakeMonitoringModule:
    class TimeInterval:
        def __init__(self, value) -> None:
            self.value = value

    class Aggregation:
        class Aligner:
            ALIGN_SUM = "ALIGN_SUM"

        def __init__(self, value) -> None:
            self.value = value
            self.alignment_period = type("_Period", (), {"seconds": value["alignment_period"]["seconds"]})()

    class ListTimeSeriesRequest:
        class TimeSeriesView:
            FULL = "FULL"

    MetricServiceClient = _FakeMetricServiceClient


class _FakeServiceAccountModule:
    class Credentials:
        @staticmethod
        def from_service_account_file(path: str) -> str:
            return f"creds:{path}"


class MonitoringTests(unittest.TestCase):
    def test_build_project_name(self) -> None:
        self.assertEqual(build_project_name("demo-project"), "projects/demo-project")

    def test_build_request_count_filter(self) -> None:
        self.assertEqual(
            build_request_count_filter(),
            (
                f'metric.type = "{REQUEST_COUNT_METRIC_TYPE}" '
                f'AND resource.type = "{CONSUMED_API_RESOURCE_TYPE}"'
            ),
        )

    def test_build_time_interval_uses_given_timestamps(self) -> None:
        with patch(
            "gcp_pulse.gcp.monitoring._import_monitoring_v3",
            return_value=_FakeMonitoringModule,
        ):
            interval = build_time_interval(
                datetime(2026, 4, 6, 15, 0, 0, tzinfo=UTC),
                datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC),
            )

        self.assertEqual(
            interval.value,
            {
                "start_time": {"seconds": int(datetime(2026, 4, 6, 15, 0, 0, tzinfo=UTC).timestamp())},
                "end_time": {"seconds": int(datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC).timestamp())},
            },
        )

    def test_extract_point_value_prefers_int64(self) -> None:
        point = _FakePoint(_FakeValue(int64_value=42, double_value=42.8))

        self.assertEqual(extract_point_value(point), 42)

    def test_extract_point_value_falls_back_to_double(self) -> None:
        point = _FakePoint(_FakeValue(double_value=42.8))

        self.assertEqual(extract_point_value(point), 42)

    def test_extract_service_name_returns_service_label(self) -> None:
        series = _FakeSeries([], service="compute.googleapis.com")

        self.assertEqual(extract_service_name(series), "compute.googleapis.com")

    def test_extract_service_name_falls_back_to_unknown(self) -> None:
        series = _FakeSeries([], service=None)

        self.assertEqual(extract_service_name(series), "unknown")

    def test_build_metric_service_client_uses_adc_by_default(self) -> None:
        with patch(
            "gcp_pulse.gcp.monitoring._import_monitoring_v3",
            return_value=_FakeMonitoringModule,
        ):
            client = build_metric_service_client()

        self.assertEqual(client.kwargs, {})

    def test_build_metric_service_client_accepts_credentials_file(self) -> None:
        credentials_file = pathlib.Path("/tmp/service-account.json")

        with patch(
            "gcp_pulse.gcp.monitoring._import_monitoring_v3",
            return_value=_FakeMonitoringModule,
        ), patch(
            "gcp_pulse.gcp.monitoring._import_service_account",
            return_value=_FakeServiceAccountModule,
        ):
            client = build_metric_service_client(credentials_file)

        self.assertEqual(
            client.kwargs,
            {"credentials": "creds:/tmp/service-account.json"},
        )

    def test_fetch_api_usage_summary_groups_by_service(self) -> None:
        client = _FakeMetricServiceClient()
        client.series = [
            _FakeSeries(
                [_FakePoint(_FakeValue(int64_value=20)), _FakePoint(_FakeValue(int64_value=2))],
                service="compute.googleapis.com",
            ),
            _FakeSeries([_FakePoint(_FakeValue(int64_value=5))], service="storage.googleapis.com"),
            _FakeSeries([_FakePoint(_FakeValue(int64_value=3))], service="compute.googleapis.com"),
            _FakeSeries([], service="ignored.googleapis.com"),
        ]

        with patch(
            "gcp_pulse.gcp.monitoring._import_monitoring_v3",
            return_value=_FakeMonitoringModule,
        ), patch(
            "gcp_pulse.gcp.monitoring.build_metric_service_client",
            return_value=client,
        ):
            summary = fetch_api_usage_summary(
                "demo-project",
                datetime(2026, 4, 6, 15, 0, 0, tzinfo=UTC),
                datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC),
            )

        self.assertEqual(summary.project_id, "demo-project")
        self.assertEqual(summary.start_time, datetime(2026, 4, 6, 15, 0, 0, tzinfo=UTC))
        self.assertEqual(summary.end_time, datetime(2026, 4, 13, 15, 0, 0, tzinfo=UTC))
        self.assertEqual(summary.total_requests, 30)
        self.assertEqual(summary.breakdown[0].service, "compute.googleapis.com")
        self.assertEqual(summary.breakdown[0].request_count, 25)
        self.assertEqual(summary.breakdown[1].service, "storage.googleapis.com")
        self.assertEqual(summary.breakdown[1].request_count, 5)

    def test_build_daily_aggregation_requires_monitoring_library(self) -> None:
        try:
            aggregation = build_daily_aggregation()
        except RuntimeError as exc:
            self.assertIn("google-cloud-monitoring is required", str(exc))
        else:
            self.assertEqual(aggregation.alignment_period.seconds, 86400)
