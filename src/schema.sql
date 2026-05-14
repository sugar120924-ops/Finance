CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    name TEXT NOT NULL,
    ticker TEXT,
    quantity REAL,
    purchase_price REAL,
    current_price REAL NOT NULL,
    currency TEXT NOT NULL DEFAULT 'JPY',
    account TEXT,
    memo TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_date TEXT NOT NULL UNIQUE,
    total_jpy REAL NOT NULL,
    stocks_jpy REAL NOT NULL DEFAULT 0,
    funds_jpy REAL NOT NULL DEFAULT 0,
    bank_jpy REAL NOT NULL DEFAULT 0,
    cash_jpy REAL NOT NULL DEFAULT 0,
    other_jpy REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT,
    amount REAL NOT NULL,
    currency TEXT NOT NULL DEFAULT 'JPY',
    billing_cycle TEXT NOT NULL DEFAULT 'monthly',
    payment_method TEXT,
    next_billing_date TEXT,
    active INTEGER NOT NULL DEFAULT 1
);
