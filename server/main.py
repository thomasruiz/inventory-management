import threading
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from pydantic import BaseModel, Field
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders, submitted_orders

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    unit_cost: float
    lead_time_days: int

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    warehouse: str
    category: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

# Upper bound on budgets: keeps dollars-to-cents conversion finite (inf/1e308 would overflow)
# while still being far above the cost of every recommendable item.
MAX_RESTOCK_BUDGET = 1_000_000_000

submitted_orders_lock = threading.Lock()

class RestockLine(BaseModel):
    sku: str
    name: str
    quantity: int = Field(gt=0)
    unit_cost: float
    lead_time_days: int
    line_total: float
    # True when the budget only covered part of the forecast gap for this item
    partial: bool = False

class RestockRecommendation(BaseModel):
    budget: float
    total_cost: float
    remaining_budget: float
    items: List[RestockLine]

class RestockOrderLineRequest(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

class CreateRestockOrderRequest(BaseModel):
    budget: float = Field(gt=0, le=MAX_RESTOCK_BUDGET, allow_inf_nan=False)
    items: List[RestockOrderLineRequest] = Field(min_length=1)

class SubmittedOrder(BaseModel):
    id: str
    order_number: str
    items: List[RestockLine]
    total_cost: float
    budget: float
    status: str
    submitted_date: str
    lead_time_days: int
    expected_delivery: str

# Restocking priority: rising demand is the most urgent to cover, falling demand the least.
TREND_PRIORITY = {"increasing": 0, "stable": 1, "decreasing": 2}

def to_cents(amount: float) -> int:
    """Convert dollars to integer cents so budget comparisons don't suffer float drift."""
    return int(round(amount * 100))

def recommend_restock(budget: float, forecasts: list) -> dict:
    """Pick forecast items to restock within the budget.

    Restock quantity is the forecast gap (forecasted - current demand); items with no
    gap are skipped. Items are ranked by trend urgency, then by larger gap, then SKU
    (for a deterministic order). We walk the ranking greedily: buy the full gap when it
    fits, otherwise as many units as the remaining money allows. We keep going after a
    partial line because a cheaper lower-priority item may still fit in the leftover.
    """
    candidates = [f for f in forecasts if f["forecasted_demand"] - f["current_demand"] > 0]
    candidates.sort(key=lambda f: (
        TREND_PRIORITY.get(f["trend"].lower(), len(TREND_PRIORITY)),
        -(f["forecasted_demand"] - f["current_demand"]),
        f["item_sku"],
    ))

    remaining = to_cents(budget)
    items = []
    for f in candidates:
        gap = f["forecasted_demand"] - f["current_demand"]
        unit_cents = to_cents(f["unit_cost"])
        quantity = min(gap, remaining // unit_cents)
        if quantity <= 0:
            continue
        remaining -= quantity * unit_cents
        items.append({
            "sku": f["item_sku"],
            "name": f["item_name"],
            "quantity": quantity,
            "unit_cost": f["unit_cost"],
            "lead_time_days": f["lead_time_days"],
            "line_total": quantity * unit_cents / 100,
            "partial": quantity < gap,
        })

    budget_cents = to_cents(budget)
    return {
        "budget": budget,
        "total_cost": (budget_cents - remaining) / 100,
        "remaining_budget": remaining / 100,
        "items": items,
    }

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/restocking/recommendations", response_model=RestockRecommendation)
def get_restock_recommendations(budget: float = Query(gt=0, le=MAX_RESTOCK_BUDGET, allow_inf_nan=False)):
    """Recommend forecast items to restock within the given budget"""
    return recommend_restock(budget, demand_forecasts)

@app.get("/api/restocking/orders", response_model=List[SubmittedOrder])
def get_submitted_orders():
    """Get submitted restocking orders, newest first"""
    return list(reversed(submitted_orders))

@app.post("/api/restocking/orders", response_model=SubmittedOrder, status_code=201)
def create_restock_order(request: CreateRestockOrderRequest):
    """Submit a restocking order"""
    forecasts_by_sku = {f["item_sku"]: f for f in demand_forecasts}

    seen_skus = set()
    lines = []
    total_cents = 0
    for line in request.items:
        if line.sku in seen_skus:
            raise HTTPException(status_code=400, detail=f"Duplicate SKU in order: {line.sku}")
        seen_skus.add(line.sku)
        forecast = forecasts_by_sku.get(line.sku)
        if not forecast:
            raise HTTPException(status_code=400, detail=f"Unknown SKU: {line.sku}")
        # Restocking only covers forecast demand growth, mirroring the recommendation rules
        gap = forecast["forecasted_demand"] - forecast["current_demand"]
        if line.quantity > gap:
            raise HTTPException(
                status_code=400,
                detail=f"Quantity {line.quantity} for {line.sku} exceeds forecast gap of {max(gap, 0)}",
            )
        # Price from server data, never from the client, so the budget check can't be bypassed
        line_cents = line.quantity * to_cents(forecast["unit_cost"])
        total_cents += line_cents
        lines.append({
            "sku": line.sku,
            "name": forecast["item_name"],
            "quantity": line.quantity,
            "unit_cost": forecast["unit_cost"],
            "lead_time_days": forecast["lead_time_days"],
            "line_total": line_cents / 100,
        })

    if total_cents > to_cents(request.budget):
        raise HTTPException(
            status_code=400,
            detail=f"Order total {total_cents / 100:.2f} exceeds budget {request.budget:.2f}",
        )

    # The order is only complete once its slowest line arrives
    lead_time_days = max(line["lead_time_days"] for line in lines)
    submitted_at = datetime.now().replace(microsecond=0)
    # Sync endpoints run in a threadpool; lock so concurrent POSTs can't share a sequence number
    with submitted_orders_lock:
        sequence = len(submitted_orders) + 1
        order = {
            "id": f"RST-{sequence}",
            "order_number": f"RST-{submitted_at.year}-{sequence:04d}",
            "items": lines,
            "total_cost": total_cents / 100,
            "budget": request.budget,
            "status": "Submitted",
            "submitted_date": submitted_at.isoformat(),
            "lead_time_days": lead_time_days,
            "expected_delivery": (submitted_at + timedelta(days=lead_time_days)).isoformat(),
        }
        submitted_orders.append(order)
    return order

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get backlog items with purchase order status, optionally filtered by warehouse/category.

    Like inventory, backlog has no time or order-status dimension, so month/status don't apply.
    """
    result = []
    for item in apply_filters(backlog_items, warehouse, category):
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po["backlog_item_id"] == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    # Backlog has no month/status dimension; scope it by warehouse/category like inventory
    total_backlog_items = len(apply_filters(backlog_items, warehouse, category))

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

# Reverse lookup so quarter assignment shares one source of truth with filter_by_month
MONTH_TO_QUARTER = {m: q for q, months in QUARTER_MAP.items() for m in months}

def _filtered_orders(warehouse, category, status, month) -> list:
    """Same filter semantics as /api/orders so Reports stays consistent with the filter bar."""
    filtered = apply_filters(orders, warehouse, category, status)
    return filter_by_month(filtered, month)

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports with optional filtering"""
    quarters = {}

    for order in _filtered_orders(warehouse, category, status, month):
        quarter = MONTH_TO_QUARTER.get(order.get('order_date', '')[:7])
        if quarter is None:
            continue

        data = quarters.setdefault(quarter, {
            'quarter': quarter,
            'total_orders': 0,
            'total_revenue': 0,
            'delivered_orders': 0,
        })
        data['total_orders'] += 1
        data['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            data['delivered_orders'] += 1

    result = []
    for data in quarters.values():
        # total_orders is always >= 1 here: a quarter only exists once an order lands in it
        data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
        data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        # Round after averaging so float summation noise never reaches the client
        data['total_revenue'] = round(data['total_revenue'], 2)
        result.append(data)

    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends with optional filtering"""
    months = {}

    for order in _filtered_orders(warehouse, category, status, month):
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        key = order_date[:7]  # YYYY-MM
        data = months.setdefault(key, {
            'month': key,
            'order_count': 0,
            'revenue': 0,
            'delivered_count': 0
        })
        data['order_count'] += 1
        data['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            data['delivered_count'] += 1

    result = sorted(months.values(), key=lambda x: x['month'])
    for data in result:
        data['revenue'] = round(data['revenue'], 2)
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
