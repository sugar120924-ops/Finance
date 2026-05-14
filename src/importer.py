import sqlite3
import pandas as pd
from pathlib import Path
from datetime import date

DATA_DIR = Path(__file__).parent.parent / "data"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"
DB_PATH = DATA_DIR / "finance.db"

# USD/JPY レートは手動で設定（外部API不使用）
USD_JPY_RATE = 155.0


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_PATH.read_text())
    conn.commit()


def to_jpy(amount: float, currency: str) -> float:
    if currency.upper() == "USD":
        return amount * USD_JPY_RATE
    return amount


def import_assets(conn: sqlite3.Connection) -> None:
    csv_path = DATA_DIR / "assets.csv"
    df = pd.read_csv(csv_path, dtype=str).fillna("")

    conn.execute("DELETE FROM assets")
    now = date.today().isoformat()

    for _, row in df.iterrows():
        conn.execute(
            """
            INSERT INTO assets
              (category, name, ticker, quantity, purchase_price,
               current_price, currency, account, memo, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row["category"],
                row["name"],
                row["ticker"] or None,
                float(row["quantity"]) if row["quantity"] not in ("", "—", "-") else None,
                float(row["purchase_price"]) if row["purchase_price"] not in ("", "—", "-") else None,
                float(row["current_price"]),
                row["currency"] or "JPY",
                row["account"] or None,
                row["memo"] or None,
                now,
            ),
        )
    conn.commit()


def import_subscriptions(conn: sqlite3.Connection) -> None:
    csv_path = DATA_DIR / "subscriptions.csv"
    df = pd.read_csv(csv_path, dtype=str).fillna("")

    conn.execute("DELETE FROM subscriptions")

    for _, row in df.iterrows():
        conn.execute(
            """
            INSERT INTO subscriptions
              (name, category, amount, currency, billing_cycle,
               payment_method, next_billing_date, active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row["name"],
                row["category"] or None,
                float(row["amount"]),
                row["currency"] or "JPY",
                row["billing_cycle"] or "monthly",
                row["payment_method"] or None,
                row["next_billing_date"] or None,
                1 if row.get("active", "true").lower() in ("true", "1", "yes") else 0,
            ),
        )
    conn.commit()


def save_snapshot(conn: sqlite3.Connection) -> None:
    rows = conn.execute("SELECT category, quantity, current_price, currency FROM assets").fetchall()

    totals = {"株式": 0.0, "投資信託": 0.0, "銀行": 0.0, "現金": 0.0, "その他": 0.0}
    for r in rows:
        total_price = r["current_price"] * r["quantity"] if r["quantity"] else r["current_price"]
        jpy = to_jpy(total_price, r["currency"])
        cat = r["category"]
        if cat in totals:
            totals[cat] += jpy
        else:
            totals["その他"] += jpy

    total = sum(totals.values())
    today = date.today().isoformat()

    conn.execute(
        """
        INSERT OR REPLACE INTO snapshots
          (snapshot_date, total_jpy, stocks_jpy, funds_jpy, bank_jpy, cash_jpy, other_jpy)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (today, total, totals["株式"], totals["投資信託"], totals["銀行"], totals["現金"], totals["その他"]),
    )
    conn.commit()


def run_import() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection()
    init_db(conn)
    import_assets(conn)
    import_subscriptions(conn)
    save_snapshot(conn)
    conn.close()
