import json
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from calculator import Summary

TEMPLATE_DIR = Path(__file__).parent.parent / "templates"
OUTPUT_DIR = Path(__file__).parent.parent / "output"
OUTPUT_PATH = OUTPUT_DIR / "report.html"


def _fmt_jpy(value: float) -> str:
    return f"¥{value:,.0f}"


def _fmt_pct(value: float) -> str:
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.1f}%"


def _fmt_diff(value: float) -> str:
    sign = "+" if value >= 0 else ""
    return f"{sign}¥{value:,.0f}"


def generate(summary: Summary) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
    env.filters["jpy"] = _fmt_jpy
    env.filters["pct"] = _fmt_pct
    env.filters["diff"] = _fmt_diff

    template = env.get_template("dashboard.html.j2")

    total = summary.total_jpy or 1
    allocation = {
        "株式": round(summary.stocks_jpy / total * 100, 1),
        "投資信託": round(summary.funds_jpy / total * 100, 1),
        "銀行": round(summary.bank_jpy / total * 100, 1),
        "現金": round(summary.cash_jpy / total * 100, 1),
        "その他": round(summary.other_jpy / total * 100, 1),
    }

    snap_labels = json.dumps([s.snapshot_date for s in summary.snapshots])
    snap_values = json.dumps([round(s.total_jpy) for s in summary.snapshots])

    html = template.render(
        summary=summary,
        allocation=allocation,
        snap_labels=snap_labels,
        snap_values=snap_values,
        fmt_jpy=_fmt_jpy,
        fmt_pct=_fmt_pct,
        fmt_diff=_fmt_diff,
    )

    OUTPUT_PATH.write_text(html, encoding="utf-8")
    return OUTPUT_PATH
