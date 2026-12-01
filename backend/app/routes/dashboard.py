"""Dashboard API routes — all protected by JWT (get_current_shop dependency).

Every query is scoped to shop.id from the verified token.
shop_id is NEVER trusted from query params or request body.

Routes:
  GET  /api/dashboard/overview
  GET  /api/dashboard/overview/weekly
  GET  /api/dashboard/orders
  GET  /api/dashboard/orders/{order_id}
  PATCH /api/dashboard/orders/{order_id}/status
  PATCH /api/dashboard/orders/{order_id}/amount
  GET  /api/dashboard/customers
  GET  /api/dashboard/customers/{customer_id}
  GET  /api/dashboard/pricing
  POST /api/dashboard/pricing
  PATCH /api/dashboard/pricing/{rule_id}
  DELETE /api/dashboard/pricing/{rule_id}
  POST /api/dashboard/pricing/quote
  GET  /api/dashboard/printers
  POST /api/dashboard/printers
  PATCH /api/dashboard/printers/{printer_id}
  DELETE /api/dashboard/printers/{printer_id}
  GET  /api/dashboard/print-jobs
  PATCH /api/dashboard/print-jobs/{job_id}/status
  GET  /api/dashboard/analytics
  GET  /api/dashboard/settings
  PATCH /api/dashboard/settings
"""

from __future__ import annotations

import logging
import math
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.auth import get_current_shop
from app.core.database import get_db
from app.models import Customer, Order, OrderFile, PriceRule, PrintJob, Printer, Shop
from app.schemas.dashboard import (
    AnalyticsDailyPoint,
    AnalyticsResponse,
    AnalyticsStats,
    CustomerDetailResponse,
    CustomerOrderSummary,
    CustomersListResponse,
    DailyStatPoint,
    OrderAmountUpdate,
    OrderDetail,
    OrderFileDetail,
    OrderListItem,
    OrderStatusUpdate,
    OrdersListResponse,
    OverviewStats,
    PrinterCreate,
    PrinterItem,
    PrinterUpdate,
    PrintJobItem,
    PrintJobsListResponse,
    PrintJobStatusUpdate,
    PrintTypeCount,
    PriceRuleCreate,
    PriceRuleItem,
    PriceRuleUpdate,
    QuoteRequest,
    QuoteResponse,
    ShopProfileResponse,
    ShopProfileUpdate,
    WeeklyStats,
)
from app.services.pricing_service import calculate_quote, get_shop_rules, seed_default_rules

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

# ── valid status transitions ────────────────────────────────────────────────
VALID_TRANSITIONS: dict[str, set[str]] = {
    "pending":    {"quoted", "confirmed", "approved", "rejected", "cancelled"},
    "quoted":     {"confirmed", "approved", "rejected", "cancelled"},
    "confirmed":  {"approved", "rejected", "cancelled"},
    "approved":   {"printing", "cancelled"},
    "printing":   {"completed", "cancelled"},
    "completed":  set(),
    "rejected":   set(),
    "cancelled":  set(),
}

VALID_JOB_TRANSITIONS: dict[str, set[str]] = {
    "queued":     {"processing", "cancelled"},
    "processing": {"printing", "failed", "cancelled"},
    "printing":   {"completed", "failed"},
    "completed":  set(),
    "failed":     {"queued"},   # retry
    "cancelled":  set(),
}


def _utcnow() -> datetime:
    return datetime.now(UTC)


# ─────────────────────────────────────────────────────────────────────────────
# OVERVIEW
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/overview", response_model=OverviewStats)
def get_overview(
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> OverviewStats:
    today_start = _utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    total_orders = db.scalar(
        select(func.count(Order.id)).where(Order.shop_id == shop.id)
    ) or 0

    new_orders = db.scalar(
        select(func.count(Order.id)).where(
            Order.shop_id == shop.id, Order.created_at >= today_start
        )
    ) or 0

    pending_orders = db.scalar(
        select(func.count(Order.id)).where(
            Order.shop_id == shop.id, Order.status == "pending"
        )
    ) or 0

    printing_now = db.scalar(
        select(func.count(Order.id)).where(
            Order.shop_id == shop.id, Order.status == "printing"
        )
    ) or 0

    completed_today = db.scalar(
        select(func.count(Order.id)).where(
            Order.shop_id == shop.id,
            Order.status == "completed",
            Order.updated_at >= today_start,
        )
    ) or 0

    todays_revenue = db.scalar(
        select(func.coalesce(func.sum(Order.total_amount), 0)).where(
            Order.shop_id == shop.id,
            Order.status == "completed",
            Order.updated_at >= today_start,
        )
    ) or Decimal("0")

    total_revenue = db.scalar(
        select(func.coalesce(func.sum(Order.total_amount), 0)).where(
            Order.shop_id == shop.id, Order.status == "completed"
        )
    ) or Decimal("0")

    total_customers = db.scalar(
        select(func.count(Customer.id)).where(Customer.shop_id == shop.id)
    ) or 0

    return OverviewStats(
        total_orders=total_orders,
        new_orders=new_orders,
        pending_orders=pending_orders,
        printing_now=printing_now,
        completed_today=completed_today,
        todays_revenue=Decimal(str(todays_revenue)),
        total_customers=total_customers,
        total_revenue=Decimal(str(total_revenue)),
    )


@router.get("/overview/weekly", response_model=WeeklyStats)
def get_weekly_stats(
    days: int = Query(default=7, ge=1, le=90),
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> WeeklyStats:
    result = []
    now = _utcnow()
    for i in range(days - 1, -1, -1):
        day_start = (now - timedelta(days=i)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(days=1)

        order_count = db.scalar(
            select(func.count(Order.id)).where(
                Order.shop_id == shop.id,
                Order.created_at >= day_start,
                Order.created_at < day_end,
            )
        ) or 0

        revenue = db.scalar(
            select(func.coalesce(func.sum(Order.total_amount), 0)).where(
                Order.shop_id == shop.id,
                Order.status == "completed",
                Order.updated_at >= day_start,
                Order.updated_at < day_end,
            )
        ) or 0

        result.append(
            DailyStatPoint(
                date=day_start.strftime("%Y-%m-%d"),
                orders=order_count,
                revenue=Decimal(str(revenue)),
            )
        )
    return WeeklyStats(days=result)


# ─────────────────────────────────────────────────────────────────────────────
# ORDERS
# ─────────────────────────────────────────────────────────────────────────────

def _order_to_list_item(order: Order) -> OrderListItem:
    customer_phone = order.customer.phone if order.customer else ""
    first_file = order.files[0] if order.files else None
    document_name = None
    total_pages = None
    if first_file:
        document_name = first_file.original_filename or first_file.filename
        total_pages = first_file.total_pages
    return OrderListItem(
        id=order.id,
        order_number=order.order_number,
        customer_phone=customer_phone or "",
        status=order.status,
        payment_status=order.payment_status,
        color=order.color,
        sides=order.sides,
        paper_size=order.paper_size,
        copies=order.copies,
        total_amount=order.total_amount,
        document_name=document_name,
        total_pages=total_pages,
        urgency=order.urgency,
        source=order.source,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


def _order_to_detail(order: Order) -> OrderDetail:
    customer_phone = order.customer.phone if order.customer else ""
    files = [
        OrderFileDetail(
            id=f.id,
            filename=f.original_filename or f.filename,
            mime_type=f.mime_type or f.file_type,
            file_size=f.file_size,
            total_pages=f.total_pages,
            document_status=f.document_status,
        )
        for f in order.files
    ]
    return OrderDetail(
        id=order.id,
        order_number=order.order_number,
        customer_id=order.customer_id,
        customer_phone=customer_phone or "",
        status=order.status,
        payment_status=order.payment_status,
        color=order.color,
        sides=order.sides,
        paper_size=order.paper_size,
        orientation=order.orientation,
        copies=order.copies,
        page_selection=order.page_selection,
        page_range=order.page_range,
        binding=order.binding,
        finishing=order.finishing,
        urgency=order.urgency,
        total_amount=order.total_amount,
        notes=order.notes,
        source=order.source,
        document_status=order.document_status,
        files=files,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


@router.get("/orders", response_model=OrdersListResponse)
def list_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    payment_status: str | None = Query(default=None),
    urgency: str | None = Query(default=None),
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> OrdersListResponse:
    q = (
        select(Order)
        .where(Order.shop_id == shop.id)
        .options(
            selectinload(Order.customer),
            selectinload(Order.files),
        )
        .order_by(Order.created_at.desc())
    )
    if status_filter:
        q = q.where(Order.status == status_filter)
    if payment_status:
        q = q.where(Order.payment_status == payment_status)
    if urgency:
        q = q.where(Order.urgency == urgency)
    if search:
        # search by order_number or customer phone (via join)
        from sqlalchemy import or_
        q = q.join(Customer, Order.customer_id == Customer.id).where(
            or_(
                Order.order_number.ilike(f"%{search}%"),
                Customer.phone.ilike(f"%{search}%"),
            )
        )

    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    orders = db.scalars(q.offset((page - 1) * page_size).limit(page_size)).all()

    return OrdersListResponse(
        items=[_order_to_list_item(o) for o in orders],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/orders/{order_id}", response_model=OrderDetail)
def get_order(
    order_id: int,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> OrderDetail:
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id, Order.shop_id == shop.id)
        .options(selectinload(Order.customer), selectinload(Order.files))
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    return _order_to_detail(order)


@router.patch("/orders/{order_id}/status", response_model=OrderDetail)
def update_order_status(
    order_id: int,
    body: OrderStatusUpdate,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> OrderDetail:
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id, Order.shop_id == shop.id)
        .options(selectinload(Order.customer), selectinload(Order.files))
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    allowed = VALID_TRANSITIONS.get(order.status, set())
    if body.status not in allowed:
        raise HTTPException(
            status_code=422,
            detail=f"Cannot transition from '{order.status}' to '{body.status}'.",
        )
    order.status = body.status
    if body.notes:
        order.notes = body.notes
    db.commit()
    db.refresh(order)
    return _order_to_detail(order)


@router.patch("/orders/{order_id}/amount", response_model=OrderDetail)
def update_order_amount(
    order_id: int,
    body: OrderAmountUpdate,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> OrderDetail:
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id, Order.shop_id == shop.id)
        .options(selectinload(Order.customer), selectinload(Order.files))
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    order.total_amount = body.total_amount
    if body.notes:
        order.notes = body.notes
    db.commit()
    db.refresh(order)
    return _order_to_detail(order)


# ─────────────────────────────────────────────────────────────────────────────
# CUSTOMERS
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/customers", response_model=CustomersListResponse)
def list_customers(
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> CustomersListResponse:
    q = select(Customer).where(Customer.shop_id == shop.id)
    if search:
        q = q.where(Customer.phone.ilike(f"%{search}%"))
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    customers = db.scalars(q.order_by(Customer.created_at.desc())
                            .offset((page - 1) * page_size).limit(page_size)).all()

    items = []
    for c in customers:
        agg = db.execute(
            select(
                func.count(Order.id).label("cnt"),
                func.coalesce(func.sum(Order.total_amount), 0).label("spent"),
                func.max(Order.created_at).label("last"),
            ).where(Order.customer_id == c.id, Order.shop_id == shop.id)
        ).first()
        items.append(
            {
                "id": c.id,
                "phone": c.phone,
                "name": c.name,
                "total_orders": agg.cnt if agg else 0,
                "total_spent": Decimal(str(agg.spent)) if agg else Decimal("0"),
                "last_order_at": agg.last if agg else None,
                "created_at": c.created_at,
            }
        )
    return CustomersListResponse(items=items, total=total)


@router.get("/customers/{customer_id}", response_model=CustomerDetailResponse)
def get_customer(
    customer_id: int,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> CustomerDetailResponse:
    customer = db.scalar(
        select(Customer).where(
            Customer.id == customer_id, Customer.shop_id == shop.id
        )
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found.")

    agg = db.execute(
        select(
            func.count(Order.id).label("cnt"),
            func.coalesce(func.sum(Order.total_amount), 0).label("spent"),
            func.max(Order.created_at).label("last"),
        ).where(Order.customer_id == customer.id, Order.shop_id == shop.id)
    ).first()

    recent = db.scalars(
        select(Order)
        .where(Order.customer_id == customer.id, Order.shop_id == shop.id)
        .order_by(Order.created_at.desc())
        .limit(10)
    ).all()

    detail = {
        "id": customer.id,
        "phone": customer.phone,
        "name": customer.name,
        "email": customer.email,
        "total_orders": agg.cnt if agg else 0,
        "total_spent": Decimal(str(agg.spent)) if agg else Decimal("0"),
        "last_order_at": agg.last if agg else None,
        "created_at": customer.created_at,
    }
    orders = [
        CustomerOrderSummary(
            id=o.id,
            order_number=o.order_number,
            status=o.status,
            total_amount=o.total_amount,
            created_at=o.created_at,
        )
        for o in recent
    ]
    return CustomerDetailResponse(customer=detail, recent_orders=orders)


# ─────────────────────────────────────────────────────────────────────────────
# PRICING
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/pricing", response_model=list[PriceRuleItem])
def list_pricing(
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> list[PriceRuleItem]:
    rules = get_shop_rules(db, shop.id)
    if not rules:
        rules = seed_default_rules(db, shop.id)
        db.commit()
    return rules


@router.post("/pricing", response_model=PriceRuleItem, status_code=201)
def create_price_rule(
    body: PriceRuleCreate,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> PriceRuleItem:
    rule = PriceRule(shop_id=shop.id, **body.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.patch("/pricing/{rule_id}", response_model=PriceRuleItem)
def update_price_rule(
    rule_id: int,
    body: PriceRuleUpdate,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> PriceRuleItem:
    rule = db.scalar(
        select(PriceRule).where(PriceRule.id == rule_id, PriceRule.shop_id == shop.id)
    )
    if not rule:
        raise HTTPException(status_code=404, detail="Price rule not found.")
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(rule, field, val)
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/pricing/{rule_id}", status_code=204)
def delete_price_rule(
    rule_id: int,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> None:
    rule = db.scalar(
        select(PriceRule).where(PriceRule.id == rule_id, PriceRule.shop_id == shop.id)
    )
    if not rule:
        raise HTTPException(status_code=404, detail="Price rule not found.")
    db.delete(rule)
    db.commit()


@router.post("/pricing/quote", response_model=QuoteResponse)
def calculate_quotation(
    body: QuoteRequest,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> QuoteResponse:
    rules = get_shop_rules(db, shop.id)
    result = calculate_quote(
        pages=body.pages,
        copies=body.copies,
        color=body.color,
        sides=body.sides,
        paper_size=body.paper_size,
        binding=body.binding,
        finishing=body.finishing,
        urgency=body.urgency,
        rules=rules,
    )
    return QuoteResponse(**result)


# ─────────────────────────────────────────────────────────────────────────────
# PRINTERS
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/printers", response_model=list[PrinterItem])
def list_printers(
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> list[PrinterItem]:
    printers = db.scalars(
        select(Printer).where(Printer.shop_id == shop.id).order_by(Printer.id)
    ).all()
    result = []
    for p in printers:
        job_count = db.scalar(
            select(func.count(PrintJob.id)).where(
                PrintJob.printer_id == p.id,
                PrintJob.status.in_(["queued", "processing", "printing"]),
            )
        ) or 0
        result.append(
            PrinterItem(
                id=p.id,
                name=p.name,
                printer_key=p.printer_key,
                status=p.status,
                current_jobs=job_count,
                created_at=p.created_at,
                updated_at=p.updated_at,
            )
        )
    return result


@router.post("/printers", response_model=PrinterItem, status_code=201)
def create_printer(
    body: PrinterCreate,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> PrinterItem:
    printer = Printer(shop_id=shop.id, **body.model_dump())
    db.add(printer)
    db.commit()
    db.refresh(printer)
    return PrinterItem(
        id=printer.id,
        name=printer.name,
        printer_key=printer.printer_key,
        status=printer.status,
        current_jobs=0,
        created_at=printer.created_at,
        updated_at=printer.updated_at,
    )


@router.patch("/printers/{printer_id}", response_model=PrinterItem)
def update_printer(
    printer_id: int,
    body: PrinterUpdate,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> PrinterItem:
    printer = db.scalar(
        select(Printer).where(
            Printer.id == printer_id, Printer.shop_id == shop.id
        )
    )
    if not printer:
        raise HTTPException(status_code=404, detail="Printer not found.")
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(printer, field, val)
    db.commit()
    db.refresh(printer)
    job_count = db.scalar(
        select(func.count(PrintJob.id)).where(
            PrintJob.printer_id == printer.id,
            PrintJob.status.in_(["queued", "processing", "printing"]),
        )
    ) or 0
    return PrinterItem(
        id=printer.id,
        name=printer.name,
        printer_key=printer.printer_key,
        status=printer.status,
        current_jobs=job_count,
        created_at=printer.created_at,
        updated_at=printer.updated_at,
    )


@router.delete("/printers/{printer_id}", status_code=204)
def delete_printer(
    printer_id: int,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> None:
    printer = db.scalar(
        select(Printer).where(
            Printer.id == printer_id, Printer.shop_id == shop.id
        )
    )
    if not printer:
        raise HTTPException(status_code=404, detail="Printer not found.")
    db.delete(printer)
    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# PRINT JOBS
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/print-jobs", response_model=PrintJobsListResponse)
def list_print_jobs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> PrintJobsListResponse:
    q = (
        select(PrintJob)
        .join(Order, PrintJob.order_id == Order.id)
        .where(Order.shop_id == shop.id)
        .options(
            selectinload(PrintJob.order).selectinload(Order.files),
            selectinload(PrintJob.printer),
        )
        .order_by(PrintJob.created_at.desc())
    )
    if status_filter:
        q = q.where(PrintJob.status == status_filter)

    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    jobs = db.scalars(q.offset((page - 1) * page_size).limit(page_size)).all()

    items = []
    for j in jobs:
        first_file = j.order.files[0] if j.order and j.order.files else None
        items.append(
            PrintJobItem(
                id=j.id,
                order_id=j.order_id,
                order_number=j.order.order_number if j.order else None,
                printer_id=j.printer_id,
                printer_name=j.printer.name if j.printer else "",
                status=j.status,
                document_name=(first_file.original_filename or first_file.filename)
                    if first_file else None,
                copies=j.order.copies if j.order else 1,
                created_at=j.created_at,
                updated_at=j.updated_at,
            )
        )
    return PrintJobsListResponse(items=items, total=total)


@router.patch("/print-jobs/{job_id}/status", response_model=PrintJobItem)
def update_print_job_status(
    job_id: int,
    body: PrintJobStatusUpdate,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> PrintJobItem:
    job = db.scalar(
        select(PrintJob)
        .join(Order, PrintJob.order_id == Order.id)
        .where(PrintJob.id == job_id, Order.shop_id == shop.id)
        .options(
            selectinload(PrintJob.order).selectinload(Order.files),
            selectinload(PrintJob.printer),
        )
    )
    if not job:
        raise HTTPException(status_code=404, detail="Print job not found.")

    allowed = VALID_JOB_TRANSITIONS.get(job.status, set())
    if body.status not in allowed:
        raise HTTPException(
            status_code=422,
            detail=f"Cannot transition job from '{job.status}' to '{body.status}'.",
        )
    job.status = body.status
    db.commit()
    db.refresh(job)

    first_file = job.order.files[0] if job.order and job.order.files else None
    return PrintJobItem(
        id=job.id,
        order_id=job.order_id,
        order_number=job.order.order_number if job.order else None,
        printer_id=job.printer_id,
        printer_name=job.printer.name if job.printer else "",
        status=job.status,
        document_name=(first_file.original_filename or first_file.filename)
            if first_file else None,
        copies=job.order.copies if job.order else 1,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


# ─────────────────────────────────────────────────────────────────────────────
# ANALYTICS
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/analytics", response_model=AnalyticsResponse)
def get_analytics(
    days: int = Query(default=30, ge=1, le=365),
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> AnalyticsResponse:
    since = _utcnow() - timedelta(days=days)

    base = select(Order).where(Order.shop_id == shop.id, Order.created_at >= since)

    total_orders = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    total_revenue = db.scalar(
        select(func.coalesce(func.sum(Order.total_amount), 0)).where(
            Order.shop_id == shop.id,
            Order.status == "completed",
            Order.created_at >= since,
        )
    ) or 0
    completed_orders = db.scalar(
        select(func.count(Order.id)).where(
            Order.shop_id == shop.id,
            Order.status == "completed",
            Order.created_at >= since,
        )
    ) or 0
    cancelled_orders = db.scalar(
        select(func.count(Order.id)).where(
            Order.shop_id == shop.id,
            Order.status == "cancelled",
            Order.created_at >= since,
        )
    ) or 0
    total_customers = db.scalar(
        select(func.count(Customer.id)).where(Customer.shop_id == shop.id)
    ) or 0
    avg_order_value = (
        Decimal(str(total_revenue)) / total_orders
        if total_orders else Decimal("0")
    )

    # Daily breakdown
    daily = []
    now = _utcnow()
    for i in range(days - 1, -1, -1):
        day_start = (now - timedelta(days=i)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(days=1)
        cnt = db.scalar(
            select(func.count(Order.id)).where(
                Order.shop_id == shop.id,
                Order.created_at >= day_start,
                Order.created_at < day_end,
            )
        ) or 0
        rev = db.scalar(
            select(func.coalesce(func.sum(Order.total_amount), 0)).where(
                Order.shop_id == shop.id,
                Order.status == "completed",
                Order.updated_at >= day_start,
                Order.updated_at < day_end,
            )
        ) or 0
        daily.append(
            AnalyticsDailyPoint(
                date=day_start.strftime("%Y-%m-%d"),
                orders=cnt,
                revenue=Decimal(str(rev)),
            )
        )

    # Print type distribution (bw vs color)
    bw_count = db.scalar(
        select(func.count(Order.id)).where(
            Order.shop_id == shop.id, Order.color == "bw", Order.created_at >= since
        )
    ) or 0
    color_count = db.scalar(
        select(func.count(Order.id)).where(
            Order.shop_id == shop.id, Order.color == "color", Order.created_at >= since
        )
    ) or 0
    print_type_dist = [
        PrintTypeCount(label="B&W", value=bw_count),
        PrintTypeCount(label="Colour", value=color_count),
    ]

    # Paper size distribution
    paper_sizes = ["A4", "A3", "A5"]
    paper_dist = []
    for ps in paper_sizes:
        cnt = db.scalar(
            select(func.count(Order.id)).where(
                Order.shop_id == shop.id,
                Order.paper_size == ps,
                Order.created_at >= since,
            )
        ) or 0
        paper_dist.append(PrintTypeCount(label=ps, value=cnt))

    # Status distribution
    statuses = ["pending", "confirmed", "approved", "printing", "completed", "rejected", "cancelled"]
    status_dist = []
    for s in statuses:
        cnt = db.scalar(
            select(func.count(Order.id)).where(
                Order.shop_id == shop.id,
                Order.status == s,
                Order.created_at >= since,
            )
        ) or 0
        status_dist.append(PrintTypeCount(label=s.capitalize(), value=cnt))

    return AnalyticsResponse(
        stats=AnalyticsStats(
            total_orders=total_orders,
            total_revenue=Decimal(str(total_revenue)),
            avg_order_value=avg_order_value.quantize(Decimal("0.01")),
            completed_orders=completed_orders,
            cancelled_orders=cancelled_orders,
            total_customers=total_customers,
        ),
        daily=daily,
        print_type_distribution=print_type_dist,
        paper_size_distribution=paper_dist,
        status_distribution=status_dist,
    )


# ─────────────────────────────────────────────────────────────────────────────
# SETTINGS
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/settings", response_model=ShopProfileResponse)
def get_settings_route(
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> ShopProfileResponse:
    return shop  # type: ignore[return-value]


@router.patch("/settings", response_model=ShopProfileResponse)
def update_settings(
    body: ShopProfileUpdate,
    shop: Shop = Depends(get_current_shop),
    db: Session = Depends(get_db),
) -> ShopProfileResponse:
    for field, val in body.model_dump(exclude_none=True).items():
        setattr(shop, field, val)
    db.commit()
    db.refresh(shop)
    return shop  # type: ignore[return-value]
