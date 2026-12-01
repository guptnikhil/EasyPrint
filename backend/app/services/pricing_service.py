"""Pricing calculator service.

All quotation logic lives here — deterministic, testable, backend-only.
The dashboard calls calculate_quote() with a shop's price rules and job params.

Calculation logic:
  physical_sheets = ceil(pages / (2 if sides == "double" else 1))
  printing_charge = physical_sheets * copies * per_sheet_rate
  binding_charge  = per_binding_rate  (flat per job)
  finishing_charge= per_finishing_rate (flat per job)
  urgency_charge  = printing_charge * 0.50  (if urgent)
  total           = sum of all charges
"""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.models.price_rule import PriceRule

# ── Default fallback rates (used when no DB rule matches) ──────────────────
DEFAULTS: dict[str, Decimal] = {
    # paper printing  (per physical sheet)
    "A4_bw_single":    Decimal("1.00"),
    "A4_bw_double":    Decimal("1.50"),
    "A4_color_single": Decimal("5.00"),
    "A4_color_double": Decimal("8.00"),
    "A3_bw_single":    Decimal("2.00"),
    "A3_bw_double":    Decimal("3.00"),
    "A3_color_single": Decimal("10.00"),
    "A3_color_double": Decimal("15.00"),
    "A5_bw_single":    Decimal("0.75"),
    "A5_bw_double":    Decimal("1.00"),
    "A5_color_single": Decimal("3.00"),
    "A5_color_double": Decimal("4.50"),
    # binding (flat per job)
    "binding_spiral":  Decimal("40.00"),
    "binding_soft":    Decimal("60.00"),
    "binding_none":    Decimal("0.00"),
    # finishing (flat per job)
    "finishing_stapling":    Decimal("5.00"),
    "finishing_lamination":  Decimal("20.00"),
    "finishing_none":        Decimal("0.00"),
    # urgency surcharge fraction
    "urgency_rate": Decimal("0.50"),
}


def _build_rule_map(rules: list[PriceRule]) -> dict[str, Decimal]:
    """Convert a shop's DB rules into a lookup dict, falling back to DEFAULTS."""
    rule_map = dict(DEFAULTS)
    for r in rules:
        # Use whatever key the shop owner stored, e.g. "A4_bw_single"
        if r.name in rule_map:
            rule_map[r.name] = r.price
        # Also try a compound key: paper_size + color + print_type
        if r.paper_size and r.color and r.print_type:
            key = f"{r.paper_size}_{r.color}_{r.print_type}"
            rule_map[key] = r.price
    return rule_map


def calculate_quote(
    *,
    pages: int,
    copies: int,
    color: str,
    sides: str,
    paper_size: str,
    binding: str,
    finishing: str,
    urgency: str,
    rules: list[PriceRule] | None = None,
) -> dict[str, Any]:
    """Return a full pricing breakdown dict.

    Args:
        pages:      Number of pages in the document (or selected range).
        copies:     Number of physical copies to print.
        color:      "bw" or "color".
        sides:      "single" or "double".
        paper_size: "A4", "A3", or "A5".
        binding:    "none", "spiral", "soft".
        finishing:  "none", "stapling", "lamination".
        urgency:    "normal" or "urgent".
        rules:      Shop's PriceRule rows from DB (optional; falls back to defaults).

    Returns:
        Dict with printing_charge, binding_charge, finishing_charge,
        urgency_charge, total, and a detailed breakdown.
    """
    pages   = max(1, int(pages))
    copies  = max(1, int(copies))
    color   = color.lower() if color else "bw"
    sides   = sides.lower() if sides else "single"
    paper_size = paper_size.upper() if paper_size else "A4"
    binding    = binding.lower() if binding else "none"
    finishing  = finishing.lower() if finishing else "none"
    urgency    = urgency.lower() if urgency else "normal"

    rule_map = _build_rule_map(rules or [])

    # Physical sheets per copy
    if sides == "double":
        sheets_per_copy = math.ceil(pages / 2)
    else:
        sheets_per_copy = pages

    per_sheet_key = f"{paper_size}_{color}_{sides}"
    per_sheet_rate = rule_map.get(per_sheet_key, Decimal("1.00"))

    printing_charge = Decimal(str(per_sheet_rate)) * sheets_per_copy * copies

    # Binding
    binding_key = f"binding_{binding}"
    binding_charge = rule_map.get(binding_key, Decimal("0.00"))

    # Finishing
    finishing_key = f"finishing_{finishing}"
    finishing_charge = rule_map.get(finishing_key, Decimal("0.00"))

    # Urgency surcharge on printing charge only
    urgency_rate   = rule_map.get("urgency_rate", Decimal("0.50"))
    urgency_charge = (printing_charge * urgency_rate) if urgency == "urgent" else Decimal("0.00")

    total = printing_charge + binding_charge + finishing_charge + urgency_charge

    return {
        "printing_charge": printing_charge.quantize(Decimal("0.01")),
        "binding_charge":  binding_charge.quantize(Decimal("0.01")),
        "finishing_charge": finishing_charge.quantize(Decimal("0.01")),
        "urgency_charge":  urgency_charge.quantize(Decimal("0.01")),
        "total":           total.quantize(Decimal("0.01")),
        "breakdown": {
            "pages":           pages,
            "copies":          copies,
            "sheets_per_copy": sheets_per_copy,
            "per_sheet_rate":  str(per_sheet_rate),
            "color":           color,
            "sides":           sides,
            "paper_size":      paper_size,
            "binding":         binding,
            "finishing":       finishing,
            "urgency":         urgency,
        },
    }


def get_shop_rules(db: Session, shop_id: int) -> list[PriceRule]:
    from sqlalchemy import select
    return list(db.scalars(select(PriceRule).where(PriceRule.shop_id == shop_id)))


def seed_default_rules(db: Session, shop_id: int) -> list[PriceRule]:
    """Insert default price rules for a new shop if none exist."""
    from sqlalchemy import select
    existing = db.scalars(select(PriceRule).where(PriceRule.shop_id == shop_id)).all()
    if existing:
        return list(existing)

    rules = []
    for name, price in DEFAULTS.items():
        if name == "urgency_rate":
            continue
        # Decompose key
        parts = name.split("_", 2)
        rule = PriceRule(
            shop_id=shop_id,
            name=name,
            paper_size=parts[0] if len(parts) >= 1 and parts[0] in ("A4", "A3", "A5") else None,
            color=parts[1] if len(parts) >= 2 and parts[1] in ("bw", "color") else None,
            print_type=parts[2] if len(parts) == 3 else None,
            price=price,
        )
        db.add(rule)
        rules.append(rule)
    db.flush()
    return rules
