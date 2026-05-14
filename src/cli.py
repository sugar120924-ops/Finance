#!/usr/bin/env python3
"""
使い方:
  python src/cli.py            # レポートHTML生成
  python src/cli.py --import   # CSV取り込み + スナップショット記録 + レポート生成
  python src/cli.py --open     # レポート生成 + ブラウザで開く
  python src/cli.py --summary  # ターミナルにサマリー表示のみ
  python src/cli.py --history  # スナップショット履歴を表示
"""
import sys
import os
import subprocess

sys.path.insert(0, os.path.dirname(__file__))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from pathlib import Path

console = Console()


def do_import():
    from importer import run_import
    console.print("[dim]CSVを取り込み中...[/dim]")
    run_import()
    console.print("[green]✓[/green] 取り込み完了・スナップショット記録済み")


def do_report() -> Path:
    from calculator import calc
    from reporter import generate
    console.print("[dim]レポート生成中...[/dim]")
    summary = calc()
    path = generate(summary)
    return path, summary


def print_summary(summary):
    from calculator import Summary

    diff_str = "—"
    if summary.diff_jpy is not None:
        sign = "+" if summary.diff_jpy >= 0 else ""
        color = "green" if summary.diff_jpy >= 0 else "red"
        diff_str = f"[{color}]{sign}¥{summary.diff_jpy:,.0f} ({sign}{summary.diff_pct:.1f}%)[/{color}]"

    gain_color = "green" if summary.total_gain_jpy >= 0 else "red"
    gain_sign = "+" if summary.total_gain_jpy >= 0 else ""

    panel_text = (
        f"[bold cyan]総資産[/bold cyan]        ¥{summary.total_jpy:,.0f}\n"
        f"[bold]含み損益[/bold]      [{gain_color}]{gain_sign}¥{summary.total_gain_jpy:,.0f}[/{gain_color}]\n"
        f"[bold]月額固定費[/bold]    ¥{summary.monthly_fixed_jpy:,.0f}  (年間 ¥{summary.yearly_fixed_jpy:,.0f})\n"
        f"[bold]前回比[/bold]        {diff_str}\n"
        f"[dim]Snapshot #{summary.snapshot_count}[/dim]"
    )
    console.print(Panel(panel_text, title="▐ ASSET DASHBOARD", border_style="blue"))

    # 資産テーブル
    tbl = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="dim")
    tbl.add_column("名称", style="white")
    tbl.add_column("区分", style="dim")
    tbl.add_column("口座", style="dim")
    tbl.add_column("現在値", justify="right")
    tbl.add_column("損益", justify="right")
    tbl.add_column("損益率", justify="right")

    for a in summary.assets:
        gain_str = "—"
        pct_str = "—"
        if a.gain_jpy is not None:
            color = "green" if a.gain_jpy >= 0 else "red"
            sign = "+" if a.gain_jpy >= 0 else ""
            gain_str = f"[{color}]{sign}¥{a.gain_jpy:,.0f}[/{color}]"
            pct_str = f"[{color}]{sign}{a.gain_pct:.1f}%[/{color}]"

        tbl.add_row(
            a.name,
            a.category,
            a.account or "—",
            f"¥{a.current_jpy:,.0f}",
            gain_str,
            pct_str,
        )
    console.print(tbl)

    # サブスクテーブル
    console.print(f"\n[dim]固定費  月計: ¥{summary.monthly_fixed_jpy:,.0f}[/dim]")
    stbl = Table(box=box.SIMPLE, show_header=True, header_style="dim")
    stbl.add_column("サービス")
    stbl.add_column("カテゴリ", style="dim")
    stbl.add_column("月額", justify="right")
    stbl.add_column("次回請求", style="dim")

    for s in summary.subscriptions:
        stbl.add_row(
            s.name,
            s.category or "—",
            f"¥{s.monthly_jpy:,.0f}",
            s.next_billing_date or "—",
        )
    console.print(stbl)


def print_history():
    from importer import get_connection, init_db
    conn = get_connection()
    init_db(conn)
    rows = conn.execute(
        "SELECT snapshot_date, total_jpy FROM snapshots ORDER BY snapshot_date"
    ).fetchall()
    conn.close()

    if not rows:
        console.print("[dim]スナップショットはまだありません[/dim]")
        return

    tbl = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="dim", title="スナップショット履歴")
    tbl.add_column("#", style="dim", justify="right")
    tbl.add_column("日付")
    tbl.add_column("総資産", justify="right")
    tbl.add_column("前回比", justify="right")

    prev = None
    for i, r in enumerate(rows, 1):
        diff_str = "—"
        if prev is not None:
            diff = r["total_jpy"] - prev
            color = "green" if diff >= 0 else "red"
            sign = "+" if diff >= 0 else ""
            diff_str = f"[{color}]{sign}¥{diff:,.0f}[/{color}]"
        tbl.add_row(str(i), r["snapshot_date"], f"¥{r['total_jpy']:,.0f}", diff_str)
        prev = r["total_jpy"]

    console.print(tbl)


def main():
    args = set(sys.argv[1:])

    if "--history" in args:
        print_history()
        return

    if "--import" in args:
        do_import()

    if "--summary" in args:
        from calculator import calc
        summary = calc()
        print_summary(summary)
        return

    path, summary = do_report()
    console.print(f"[green]✓[/green] レポート生成: [link=file://{path.resolve()}]{path.resolve()}[/link]")
    print_summary(summary)

    if "--open" in args:
        if sys.platform == "darwin":
            subprocess.Popen(["open", str(path.resolve())])
        elif sys.platform == "linux":
            subprocess.Popen(["xdg-open", str(path.resolve())])
        elif sys.platform == "win32":
            os.startfile(str(path.resolve()))


if __name__ == "__main__":
    main()
