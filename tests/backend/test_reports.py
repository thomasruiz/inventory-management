"""
Tests for reports API endpoints.
"""
import pytest


QUARTERLY = "/api/reports/quarterly"
MONTHLY = "/api/reports/monthly-trends"


class TestReportsEndpoints:
    """Test suite for reports-related endpoints."""

    def test_get_quarterly_reports(self, client):
        """Test getting quarterly reports without filters."""
        response = client.get(QUARTERLY)
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for quarter in data:
            for field in ["quarter", "total_orders", "total_revenue",
                          "avg_order_value", "fulfillment_rate"]:
                assert field in quarter, f"Missing field: {field}"

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends without filters."""
        response = client.get(MONTHLY)
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        months = [m["month"] for m in data]
        assert months == sorted(months)
        for month in data:
            assert "order_count" in month
            assert "revenue" in month

    def test_monthly_trends_match_orders(self, client):
        """Test that monthly trend totals match the raw orders endpoint."""
        orders = client.get("/api/orders").json()
        trends = client.get(MONTHLY).json()

        assert sum(m["order_count"] for m in trends) == len(orders)
        assert abs(sum(m["revenue"] for m in trends)
                   - sum(o["total_value"] for o in orders)) < 0.05

    def test_report_revenue_is_rounded(self, client):
        """Test that revenue values carry at most 2 decimals (no float noise)."""
        for m in client.get(MONTHLY).json():
            assert round(m["revenue"], 2) == m["revenue"]
        for q in client.get(QUARTERLY).json():
            assert round(q["total_revenue"], 2) == q["total_revenue"]

    @pytest.mark.parametrize("params,order_params", [
        ("warehouse=Tokyo", "warehouse=Tokyo"),
        ("category=sensors", "category=sensors"),
        ("status=delivered", "status=delivered"),
        ("month=2025-03", "month=2025-03"),
        ("month=Q2-2025", "month=Q2-2025"),
        ("warehouse=London&category=actuators&status=shipped",
         "warehouse=London&category=actuators&status=shipped"),
    ])
    def test_reports_respect_filters(self, client, params, order_params):
        """Test that both report endpoints apply the same filters as /api/orders."""
        orders = client.get(f"/api/orders?{order_params}").json()
        expected_count = len(orders)
        expected_revenue = sum(o["total_value"] for o in orders)

        trends = client.get(f"{MONTHLY}?{params}").json()
        assert sum(m["order_count"] for m in trends) == expected_count
        assert abs(sum(m["revenue"] for m in trends) - expected_revenue) < 0.05

        quarters = client.get(f"{QUARTERLY}?{params}").json()
        assert sum(q["total_orders"] for q in quarters) == expected_count

    def test_month_filter_limits_monthly_trends(self, client):
        """Test that a single-month filter returns only that month."""
        data = client.get(f"{MONTHLY}?month=2025-03").json()
        assert [m["month"] for m in data] == ["2025-03"]

    def test_quarter_filter_limits_quarterly_reports(self, client):
        """Test that a quarter filter returns only that quarter."""
        data = client.get(f"{QUARTERLY}?month=Q2-2025").json()
        assert [q["quarter"] for q in data] == ["Q2-2025"]

    def test_delivered_filter_gives_full_fulfillment(self, client):
        """Test that filtering to Delivered orders yields a 100% fulfillment rate."""
        for q in client.get(f"{QUARTERLY}?status=delivered").json():
            assert q["fulfillment_rate"] == 100.0

    def test_reports_empty_filter_result(self, client):
        """Test that a filter matching nothing returns empty lists, not an error."""
        assert client.get(f"{MONTHLY}?warehouse=Nowhere").json() == []
        assert client.get(f"{QUARTERLY}?warehouse=Nowhere").json() == []
