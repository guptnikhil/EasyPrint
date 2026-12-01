"""Pydantic schemas for all dashboard API routes.

Conventions:
- OrmBase: from_attributes=True so SQLAlchemy rows map directly.
- No raw storage paths or service-role keys ever returned.
- Decimal fields serialise as strings in JSON (Pydantic v2 default).
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


# ─── shared ────────────────────────────────────────────────────────────────

class OrmBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ─── overview ──────────────────────────────────────────────────────────────

class OverviewStats(BaseModel):
    total_orders: int
    new_orders: int
    pending_orders: int
    printing_now: int
    completed_today: int
    todays_revenue: Decimal
    total_customers: int
    total_revenue: Decimal


class DailyStatPoint(BaseModel):
    date: str          # "YYYY-MM-DD"
    orders: int
    revenue: Decimal


class WeeklyStats(BaseModel):
    days: list[DailyStatPoint]


# ─── orders ────────────────────────────────────────────────────────────────

class OrderListItem(OrmBase):
    id: int
    order_number: str | None = None
    customer_phone: str = ""
    status: str
    payment_status: str
    color: str
    sides: str
    paper_size: str
    copies: int
    total_amount: Decimal
    document_name: str | None = None
    total_pages: int | None = None
    urgency: str
    source: str
    created_at: datetime
    updated_at: datetime


class OrderFileDetail(OrmBase):
    id: int
    filename: str
    mime_type: str | None = None
    file_size: int | None = None
    total_pages: int | None = None
    document_status: str


class OrderDetail(OrmBase):
    id: int
    order_number: str | None = None
    customer_id: int
    customer_phone: str = ""
    status: str
    payment_status: str
    color: str
    sides: str
    paper_size: str
    orientation: str
    copies: int
    page_selection: str
    page_range: str | None = None
    binding: str
    finishing: str
    urgency: str
    total_amount: Decimal
    notes: str | None = None
    source: str
    document_status: str
    files: list[OrderFileDetail] = []
    created_at: datetime
    updated_at: datetime


class OrderStatusUpdate(BaseModel):
    status: str
    notes: str | None = None


class OrderAmountUpdate(BaseModel):
    total_amount: Decimal
    notes: str | None = None


class OrdersListResponse(BaseModel):
    items: list[OrderListItem]
    total: int
    page: int
    page_size: int


# ─── customers ─────────────────────────────────────────────────────────────

class CustomerListItem(OrmBase):
    id: int
    phone: str | None = None
    name: str
    total_orders: int = 0
    total_spent: Decimal = Decimal("0")
    last_order_at: datetime | None = None
    created_at: datetime


class CustomerDetail(OrmBase):
    id: int
    phone: str | None = None
    name: str
    email: str | None = None
    total_orders: int = 0
    total_spent: Decimal = Decimal("0")
    last_order_at: datetime | None = None
    created_at: datetime


class CustomerOrderSummary(OrmBase):
    id: int
    order_number: str | None = None
    status: str
    total_amount: Decimal
    created_at: datetime


class CustomerDetailResponse(BaseModel):
    customer: CustomerDetail
    recent_orders: list[CustomerOrderSummary]


class CustomersListResponse(BaseModel):
    items: list[CustomerListItem]
    total: int


# ─── pricing ───────────────────────────────────────────────────────────────

class PriceRuleItem(OrmBase):
    id: int
    name: str
    paper_size: str | None = None
    print_type: str | None = None
    color: str | None = None
    price: Decimal
    created_at: datetime
    updated_at: datetime


class PriceRuleCreate(BaseModel):
    name: str
    paper_size: str | None = None
    print_type: str | None = None
    color: str | None = None
    price: Decimal


class PriceRuleUpdate(BaseModel):
    name: str | None = None
    paper_size: str | None = None
    print_type: str | None = None
    color: str | None = None
    price: Decimal | None = None


class QuoteRequest(BaseModel):
    pages: int
    copies: int = 1
    color: str = "bw"
    sides: str = "single"
    paper_size: str = "A4"
    binding: str = "none"
    finishing: str = "none"
    urgency: str = "normal"


class QuoteResponse(BaseModel):
    printing_charge: Decimal
    binding_charge: Decimal
    finishing_charge: Decimal
    urgency_charge: Decimal
    total: Decimal
    breakdown: dict


# ─── printers ──────────────────────────────────────────────────────────────

class PrinterItem(OrmBase):
    id: int
    name: str
    printer_key: str | None = None
    status: str
    current_jobs: int = 0
    created_at: datetime
    updated_at: datetime


class PrinterCreate(BaseModel):
    name: str
    printer_key: str | None = None
    status: str = "offline"


class PrinterUpdate(BaseModel):
    name: str | None = None
    printer_key: str | None = None
    status: str | None = None


# ─── print jobs ────────────────────────────────────────────────────────────

class PrintJobItem(OrmBase):
    id: int
    order_id: int
    order_number: str | None = None
    printer_id: int
    printer_name: str = ""
    status: str
    document_name: str | None = None
    copies: int = 1
    created_at: datetime
    updated_at: datetime


class PrintJobStatusUpdate(BaseModel):
    status: str


class PrintJobsListResponse(BaseModel):
    items: list[PrintJobItem]
    total: int


# ─── analytics ─────────────────────────────────────────────────────────────

class AnalyticsStats(BaseModel):
    total_orders: int
    total_revenue: Decimal
    avg_order_value: Decimal
    completed_orders: int
    cancelled_orders: int
    total_customers: int


class AnalyticsDailyPoint(BaseModel):
    date: str
    orders: int
    revenue: Decimal


class PrintTypeCount(BaseModel):
    label: str
    value: int


class AnalyticsResponse(BaseModel):
    stats: AnalyticsStats
    daily: list[AnalyticsDailyPoint]
    print_type_distribution: list[PrintTypeCount]
    paper_size_distribution: list[PrintTypeCount]
    status_distribution: list[PrintTypeCount]


# ─── settings ──────────────────────────────────────────────────────────────

class ShopProfileUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None


class ShopProfileResponse(OrmBase):
    id: int
    name: str
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    whatsapp_phone_number_id: str | None = None
    created_at: datetime
    updated_at: datetime
