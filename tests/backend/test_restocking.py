"""
Tests for restocking API endpoints (recommendations and submitted orders).
"""
import pytest

import mock_data
from main import recommend_restock

# A huge budget covers every forecast gap, so it reveals the full recommendation set
UNLIMITED_BUDGET = 1_000_000_000


@pytest.fixture(autouse=True)
def restore_submitted_orders():
    """Snapshot and restore the shared in-memory list so POSTs don't leak between tests."""
    snapshot = list(mock_data.submitted_orders)
    yield
    mock_data.submitted_orders[:] = snapshot


def make_forecast(sku, current, forecasted, trend, unit_cost, lead_time_days=7):
    return {
        "id": sku,
        "item_sku": sku,
        "item_name": f"Item {sku}",
        "current_demand": current,
        "forecasted_demand": forecasted,
        "trend": trend,
        "period": "Next 30 days",
        "unit_cost": unit_cost,
        "lead_time_days": lead_time_days,
    }


class TestRecommendRestockLogic:
    """Unit tests for the recommendation algorithm, independent of the JSON data."""

    def test_excludes_items_without_positive_gap(self):
        forecasts = [
            make_forecast("UP", 10, 20, "increasing", 1.0),
            make_forecast("FLAT", 10, 10, "stable", 1.0),
            make_forecast("DOWN", 10, 5, "decreasing", 1.0),
        ]
        result = recommend_restock(UNLIMITED_BUDGET, forecasts)
        assert [item["sku"] for item in result["items"]] == ["UP"]

    def test_ranks_by_trend_then_gap(self):
        forecasts = [
            make_forecast("STABLE-BIG", 0, 100, "stable", 1.0),
            make_forecast("INC-SMALL", 0, 5, "increasing", 1.0),
            make_forecast("INC-BIG", 0, 50, "increasing", 1.0),
        ]
        result = recommend_restock(UNLIMITED_BUDGET, forecasts)
        assert [item["sku"] for item in result["items"]] == ["INC-BIG", "INC-SMALL", "STABLE-BIG"]

    def test_ties_broken_by_sku_for_stable_order(self):
        forecasts = [
            make_forecast("B-SKU", 0, 10, "increasing", 1.0),
            make_forecast("A-SKU", 0, 10, "increasing", 1.0),
        ]
        result = recommend_restock(UNLIMITED_BUDGET, forecasts)
        assert [item["sku"] for item in result["items"]] == ["A-SKU", "B-SKU"]

    def test_partially_fills_when_budget_runs_out(self):
        forecasts = [
            make_forecast("A", 0, 10, "increasing", 10.0),  # full cost 100
            make_forecast("B", 0, 10, "stable", 10.0),
        ]
        result = recommend_restock(135, forecasts)

        a, b = result["items"]
        assert (a["sku"], a["quantity"], a["partial"]) == ("A", 10, False)
        assert (b["sku"], b["quantity"], b["partial"]) == ("B", 3, True)
        assert result["total_cost"] == 130
        assert result["remaining_budget"] == 5

    def test_leftover_flows_to_cheaper_lower_priority_item(self):
        forecasts = [
            make_forecast("PRICEY", 0, 10, "increasing", 50.0),
            make_forecast("CHEAP", 0, 10, "stable", 1.0),
        ]
        result = recommend_restock(30, forecasts)
        # PRICEY can't fit a single unit, so the budget goes to the next item
        assert [(i["sku"], i["quantity"]) for i in result["items"]] == [("CHEAP", 10)]

    def test_cent_precision_has_no_float_drift(self):
        forecasts = [make_forecast("X", 0, 3, "increasing", 0.1)]
        # 3 * 0.1 is 0.30000000000000004 in floats; a budget of exactly 0.30 must cover it
        result = recommend_restock(0.30, forecasts)
        assert result["items"][0]["quantity"] == 3
        assert result["remaining_budget"] == 0


class TestRestockRecommendationEndpoint:
    """Test suite for GET /api/restocking/recommendations."""

    def test_recommendations_structure(self, client):
        response = client.get("/api/restocking/recommendations?budget=1000")
        assert response.status_code == 200

        data = response.json()
        assert data["budget"] == 1000
        assert set(data) == {"budget", "total_cost", "remaining_budget", "items"}
        assert len(data["items"]) > 0
        for item in data["items"]:
            for field in ["sku", "name", "quantity", "unit_cost", "lead_time_days", "line_total", "partial"]:
                assert field in item
            assert item["quantity"] > 0

    @pytest.mark.parametrize("budget", [50, 500, 1000, 2500, 3000])
    def test_total_never_exceeds_budget(self, client, budget):
        data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
        assert data["total_cost"] <= budget
        assert data["total_cost"] == pytest.approx(sum(i["line_total"] for i in data["items"]))
        assert data["remaining_budget"] == pytest.approx(budget - data["total_cost"])

    def test_increasing_trend_items_come_first(self, client):
        trends = {f["item_sku"]: f["trend"] for f in client.get("/api/demand").json()}
        items = client.get(f"/api/restocking/recommendations?budget={UNLIMITED_BUDGET}").json()["items"]

        ranks = [{"increasing": 0, "stable": 1, "decreasing": 2}[trends[i["sku"]]] for i in items]
        assert ranks == sorted(ranks)
        assert ranks[0] == 0

    def test_unlimited_budget_covers_every_positive_gap(self, client):
        forecasts = client.get("/api/demand").json()
        expected = {
            f["item_sku"]: f["forecasted_demand"] - f["current_demand"]
            for f in forecasts
            if f["forecasted_demand"] > f["current_demand"]
        }
        items = client.get(f"/api/restocking/recommendations?budget={UNLIMITED_BUDGET}").json()["items"]

        assert {i["sku"]: i["quantity"] for i in items} == expected
        assert not any(i["partial"] for i in items)

    @pytest.mark.parametrize("query", [
        "", "?budget=0", "?budget=-100", "?budget=abc", "?budget=inf", "?budget=nan", "?budget=1e308",
    ])
    def test_invalid_budget_rejected(self, client, query):
        response = client.get(f"/api/restocking/recommendations{query}")
        assert response.status_code == 422


class TestSubmittedOrderEndpoints:
    """Test suite for POST/GET /api/restocking/orders."""

    def recommended_order(self, client, budget=1000):
        rec = client.get(f"/api/restocking/recommendations?budget={budget}").json()
        return {
            "budget": budget,
            "items": [{"sku": i["sku"], "quantity": i["quantity"]} for i in rec["items"]],
        }

    def test_place_order_returns_created_order(self, client):
        payload = self.recommended_order(client)
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["budget"] == 1000
        assert order["total_cost"] <= 1000
        assert len(order["items"]) == len(payload["items"])
        assert order["expected_delivery"] > order["submitted_date"]

    def test_lead_time_is_slowest_line(self, client):
        payload = self.recommended_order(client, budget=UNLIMITED_BUDGET)
        order = client.post("/api/restocking/orders", json=payload).json()
        assert order["lead_time_days"] == max(i["lead_time_days"] for i in order["items"])

    def test_prices_come_from_server_data(self, client):
        forecast = client.get("/api/demand").json()[0]
        payload = {
            "budget": UNLIMITED_BUDGET,
            "items": [{"sku": forecast["item_sku"], "quantity": 2, "unit_cost": 0.01}],
        }
        order = client.post("/api/restocking/orders", json=payload).json()
        assert order["items"][0]["unit_cost"] == forecast["unit_cost"]
        assert order["total_cost"] == pytest.approx(2 * forecast["unit_cost"])

    def test_submitted_order_is_listed_newest_first(self, client):
        first = client.post("/api/restocking/orders", json=self.recommended_order(client, 500)).json()
        second = client.post("/api/restocking/orders", json=self.recommended_order(client, 800)).json()

        listed = client.get("/api/restocking/orders").json()
        ids = [o["id"] for o in listed]
        assert ids.index(second["id"]) < ids.index(first["id"])

    def test_unknown_sku_rejected(self, client):
        payload = {"budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert "NOPE-999" in response.json()["detail"]

    def test_duplicate_sku_rejected(self, client):
        sku = client.get("/api/demand").json()[0]["item_sku"]
        payload = {"budget": UNLIMITED_BUDGET, "items": [{"sku": sku, "quantity": 1}, {"sku": sku, "quantity": 1}]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 400

    def test_budget_boundary_is_exact_to_the_cent(self, client):
        forecast = next(f for f in client.get("/api/demand").json()
                        if f["forecasted_demand"] - f["current_demand"] >= 2)
        exact = round(2 * forecast["unit_cost"], 2)
        line = [{"sku": forecast["item_sku"], "quantity": 2}]

        at_budget = client.post("/api/restocking/orders", json={"budget": exact, "items": line})
        assert at_budget.status_code == 201

        one_cent_short = client.post("/api/restocking/orders", json={"budget": round(exact - 0.01, 2), "items": line})
        assert one_cent_short.status_code == 400
        assert "exceeds budget" in one_cent_short.json()["detail"]

    def test_quantity_above_forecast_gap_rejected(self, client):
        forecast = next(f for f in client.get("/api/demand").json()
                        if f["forecasted_demand"] > f["current_demand"])
        gap = forecast["forecasted_demand"] - forecast["current_demand"]
        payload = {"budget": UNLIMITED_BUDGET, "items": [{"sku": forecast["item_sku"], "quantity": gap + 1}]}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert "forecast gap" in response.json()["detail"]

    def test_sku_without_forecast_gap_rejected(self, client):
        forecast = next(f for f in client.get("/api/demand").json()
                        if f["forecasted_demand"] <= f["current_demand"])
        payload = {"budget": UNLIMITED_BUDGET, "items": [{"sku": forecast["item_sku"], "quantity": 1}]}
        assert client.post("/api/restocking/orders", json=payload).status_code == 400

    def test_rejected_order_is_not_stored(self, client):
        before = len(client.get("/api/restocking/orders").json())
        client.post("/api/restocking/orders", json={"budget": 1000, "items": [{"sku": "NOPE-999", "quantity": 1}]})
        assert len(client.get("/api/restocking/orders").json()) == before

    @pytest.mark.parametrize("payload", [
        {"budget": 1000, "items": []},
        {"budget": 0, "items": [{"sku": "WDG-001", "quantity": 1}]},
        {"budget": 1000, "items": [{"sku": "WDG-001", "quantity": 0}]},
        {"items": [{"sku": "WDG-001", "quantity": 1}]},
        {"budget": 1e308, "items": [{"sku": "WDG-001", "quantity": 1}]},
    ])
    def test_invalid_payload_rejected(self, client, payload):
        assert client.post("/api/restocking/orders", json=payload).status_code == 422

    def test_submitted_orders_do_not_affect_customer_orders_or_dashboard(self, client):
        orders_before = len(client.get("/api/orders").json())
        summary_before = client.get("/api/dashboard/summary").json()

        client.post("/api/restocking/orders", json=self.recommended_order(client))

        assert len(client.get("/api/orders").json()) == orders_before
        assert client.get("/api/dashboard/summary").json() == summary_before
