from dataclasses import dataclass, field
from typing import Optional
from importer import get_connection, to_jpy


@dataclass
class AssetRow:
    category: str
    name: str
    ticker: Optional[str]
    quantity: Optional[float]
    purchase_price: Optional[float]
    current_price: float
    currency: str
    account: Optional[str]
    memo: Optional[str]
    current_jpy: float
    cost_jpy: Optional[float]
    gain_jpy: Optional[float]
    gain_pct: Optional[float]


@dataclass
class SubscriptionRow:
    name: str
    category: Optional[str]
    amount: float
    currency: str
    billing_cycle: str
    payment_method: Optional[str]
    next_billing_date: Optional[str]
    monthly_jpy: float


@dataclass
class SnapshotRow:
    snapshot_date: str
    total_jpy: float


@dataclass
class Summary:
    total_jpy: float
    prev_total_jpy: Optional[float]
    diff_jpy: Optional[float]
    diff_pct: Optional[float]
    snapshot_count: int
    stocks_jpy: float
    funds_jpy: float
    bank_jpy: float
    cash_jpy: float
    other_jpy: float
    monthly_fixed_jpy: float
    yearly_fixed_jpy: float
    total_gain_jpy: float
    assets: list[AssetRow] = field(default_factory=list)
    subscriptions: list[SubscriptionRow] = field(default_factory=list)
    snapshots: list[SnapshotRow] = field(default_factory=list)


def _billing_to_monthly(amount: float, cycle: str) -> float:
    mapping = {
        "monthly": 1,
        "yearly": 1 / 12,
        "quarterly": 1 / 3,
        "weekly": 52 / 12,
    }
    return amount * mapping.get(cycle.lower(), 1)


def calc() -> Summary:
    conn = get_connection()

    asset_rows_raw = conn.execute(
        "SELECT * FROM assets ORDER BY category, name"
    ).fetchall()

    assets: list[AssetRow] = []
    for r in asset_rows_raw:
        qty = r["quantity"]
        unit_price = r["current_price"]
        total_price = unit_price * qty if qty else unit_price
        current_jpy = to_jpy(total_price, r["currency"])

        cost_jpy: Optional[float] = None
        gain_jpy: Optional[float] = None
        gain_pct: Optional[float] = None

        if r["purchase_price"] and qty:
            cost_jpy = to_jpy(r["purchase_price"] * qty, r["currency"])
            gain_jpy = current_jpy - cost_jpy
            gain_pct = gain_jpy / cost_jpy * 100 if cost_jpy else None

        assets.append(AssetRow(
            category=r["category"],
            name=r["name"],
            ticker=r["ticker"],
            quantity=r["quantity"],
            purchase_price=r["purchase_price"],
            current_price=r["current_price"],
            currency=r["currency"],
            account=r["account"],
            memo=r["memo"],
            current_jpy=current_jpy,
            cost_jpy=cost_jpy,
            gain_jpy=gain_jpy,
            gain_pct=gain_pct,
        ))

    sub_rows_raw = conn.execute(
        "SELECT * FROM subscriptions WHERE active = 1 ORDER BY amount DESC"
    ).fetchall()

    subscriptions: list[SubscriptionRow] = []
    for r in sub_rows_raw:
        monthly = _billing_to_monthly(
            to_jpy(r["amount"], r["currency"]), r["billing_cycle"]
        )
        subscriptions.append(SubscriptionRow(
            name=r["name"],
            category=r["category"],
            amount=r["amount"],
            currency=r["currency"],
            billing_cycle=r["billing_cycle"],
            payment_method=r["payment_method"],
            next_billing_date=r["next_billing_date"],
            monthly_jpy=monthly,
        ))

    snap_rows_raw = conn.execute(
        "SELECT snapshot_date, total_jpy FROM snapshots ORDER BY snapshot_date"
    ).fetchall()
    snapshots = [SnapshotRow(r["snapshot_date"], r["total_jpy"]) for r in snap_rows_raw]

    totals_raw = conn.execute(
        "SELECT SUM(stocks_jpy), SUM(funds_jpy), SUM(bank_jpy), SUM(cash_jpy), SUM(other_jpy)"
        " FROM snapshots WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM snapshots)"
    ).fetchone()

    conn.close()

    total_jpy = sum(a.current_jpy for a in assets)
    total_gain_jpy = sum(a.gain_jpy for a in assets if a.gain_jpy is not None)
    monthly_fixed = sum(s.monthly_jpy for s in subscriptions)

    prev_total: Optional[float] = None
    if len(snapshots) >= 2:
        prev_total = snapshots[-2].total_jpy

    diff_jpy = (total_jpy - prev_total) if prev_total is not None else None
    diff_pct = (diff_jpy / prev_total * 100) if prev_total else None

    return Summary(
        total_jpy=total_jpy,
        prev_total_jpy=prev_total,
        diff_jpy=diff_jpy,
        diff_pct=diff_pct,
        snapshot_count=len(snapshots),
        stocks_jpy=totals_raw[0] or 0,
        funds_jpy=totals_raw[1] or 0,
        bank_jpy=totals_raw[2] or 0,
        cash_jpy=totals_raw[3] or 0,
        other_jpy=totals_raw[4] or 0,
        monthly_fixed_jpy=monthly_fixed,
        yearly_fixed_jpy=monthly_fixed * 12,
        total_gain_jpy=total_gain_jpy,
        assets=sorted(assets, key=lambda a: a.gain_pct or 0, reverse=True),
        subscriptions=subscriptions,
        snapshots=snapshots,
    )
