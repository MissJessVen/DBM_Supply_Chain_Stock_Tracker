"""Planning settings and the SKU catalogue.

Every number a planner would want to change lives here, so the rest of the
package is pure logic.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Settings:
    # Snapshot date: stock, open POs and supplier history are all "as at" this day.
    as_of: date = date(2025, 9, 30)
    # First quarter with usable line-item data (2021 files hold notices only; 2022-Q1 file missing).
    history_start: str = "2022-Q2"

    # Inventory policy
    service_level: float = 0.95          # cycle service level -> z-score
    target_cover_weeks: float = 8        # order-up-to cover beyond lead time
    overstock_weeks: float = 26          # weeks of cover above which stock is flagged
    safety_stock_cap_weeks: float = 8    # cap on safety stock, in weeks of demand
    weeks_per_quarter: int = 13

    # Forecast
    seasonal_index_floor: float = 0.5
    seasonal_index_cap: float = 2.0
    moving_average_quarters: int = 4
    volatility_quarters: int = 8

    # Purchase orders: awards on or after this date, or older ones not yet due at as_of
    po_window_start: date = date(2025, 8, 1)

    # Landed cost (placeholders, not sourced: replace with a current rate and quotes)
    fx_php_per_usd: float = 58.0
    negotiation_margin: float = 0.10

    # Supplier risk thresholds
    high_risk_top_share: float = 0.50
    high_risk_min_suppliers: int = 3
    medium_risk_top3_share: float = 0.75


@dataclass(frozen=True)
class Sku:
    code: str
    item: str
    category: str
    uom: str
    include: str                 # regex on "ITEM NAME | ITEM DESCRIPTION" (upper case)
    uoms: tuple[str, ...]        # PhilGEPS units of measure accepted
    exclude: str | None = None   # regex that rules a line out
    require: str | None = None   # extra regex a line must also match
    imported: bool = False       # included in the landed-cost check


ANY_UNIT = ("Unit", "Piece", "Set", "Each")

SKUS: tuple[Sku, ...] = (
    Sku("BOND-A4", "Bond paper, A4", "Office supplies", "Ream",
        r"BOND PAPER|COPY PAPER|PAPER.*A4|A4.*PAPER", ("Ream",),
        exclude=r"LONG|LEGAL|8\.5 ?X ?13|SHORT|LETTER"),
    Sku("BOND-LGL", "Bond paper, long (8.5x13)", "Office supplies", "Ream",
        r"BOND PAPER|COPY PAPER", ("Ream",), require=r"LONG|LEGAL|8\.5 ?X ?13"),
    Sku("INK-BTL", "Printer ink, refill bottle", "Printing supplies", "Bottle",
        r"\bINK\b", ("Bottle",), exclude=r"TONER|STAMP|PAD|MARKER|PEN", imported=True),
    Sku("TONER", "Toner cartridge", "Printing supplies", "Cartridge",
        r"TONER", ("Cartridge", "Piece", "Unit", "Each", "Box"), exclude=r"REFILL|POWDER", imported=True),
    Sku("BALLPEN", "Ballpoint pen", "Office supplies", "Piece",
        r"BALL ?PEN|BALLPOINT", ("Piece", "Each")),
    Sku("CORRTAPE", "Correction tape", "Office supplies", "Piece",
        r"CORRECTION TAPE", ("Piece", "Each")),
    Sku("FOLDER", "Folder, long", "Office supplies", "Piece",
        r"\bFOLDER", ("Piece",), exclude=r"EXPANDING|ENVELOPE"),
    Sku("LAPTOP", "Laptop computer", "ICT equipment", "Unit",
        r"LAPTOP|NOTEBOOK COMPUTER", ANY_UNIT,
        exclude=r"BAG|CHARGER|ADAPTER|BATTERY|STAND|CASE|SLEEVE", imported=True),
    Sku("PRINTER", "Printer, inkjet / multifunction", "ICT equipment", "Unit",
        r"\bPRINTER\b", ANY_UNIT,
        exclude=r"INK|TONER|CARTRIDGE|RIBBON|PAPER|CABLE|REPAIR|DRUM", imported=True),
    Sku("PROJ", "Projector", "ICT equipment", "Unit",
        r"PROJECTOR", ANY_UNIT, exclude=r"SCREEN|BULB|LAMP|MOUNT|BRACKET|CEILING", imported=True),
    Sku("TV", "Smart / LED TV", "ICT equipment", "Unit",
        r"SMART TV|LED TV|TELEVISION|\bTV\b", ANY_UNIT,
        exclude=r"BRACKET|MOUNT|STAND|CABLE|BOX", imported=True),
    Sku("MILK", "Milk, ready-to-drink pack (feeding)", "Food (feeding program)", "Pack",
        r"MILK", ("Pack", "Piece", "Box", "Each"),
        exclude=r"POWDER|POWDERED|BUN|CANDY|TEA|COFFEE|BREAD|SOAP"),
    Sku("RICE-IFR", "Iron-fortified rice pack (feeding)", "Food (feeding program)", "Pack",
        r"IRON FORTIFIED RICE|IRON-FORTIFIED RICE|FORTIFIED RICE", ("Pack",)),
    Sku("POLO", "Polo / T-shirt (event garment)", "Garments & print", "Piece",
        r"POLO|T-SHIRT|T SHIRT|TSHIRT|SHIRT", ("Piece", "Each"), exclude=r"JACKET|CAP\b|BAG|UNIFORM SET"),
    Sku("TARP", "Tarpaulin print", "Garments & print", "Piece",
        r"TARPAULIN|TARP\b", ("Piece", "Each")),
)

SKU_BY_CODE = {s.code: s for s in SKUS}
SKU_ORDER = [s.code for s in SKUS]
