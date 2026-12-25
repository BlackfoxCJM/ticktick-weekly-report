"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from .core import load_backup, render_report, week_range


def _parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ticktick-weekly-report",
        description="把滴答清单/TickTick 备份 CSV 变成 Markdown 周报。",
    )
    parser.add_argument("backup", help="滴答清单导出的备份 CSV 文件路径")
    parser.add_argument(
        "--week",
        metavar="YYYY-MM-DD",
        help="生成该日期所在周（周一至周日）的周报，默认本周",
    )
    parser.add_argument("--from", dest="start", metavar="YYYY-MM-DD", help="起始日期")
    parser.add_argument("--to", dest="end", metavar="YYYY-MM-DD", help="结束日期")
    parser.add_argument(
        "--last-week", action="store_true", help="生成上周的周报（写周报最常用）"
    )
    parser.add_argument(
        "--no-pending", action="store_true", help="不附带下周计划/待跟进部分"
    )
    parser.add_argument("-o", "--output", help="输出到文件，默认打印到终端")
    args = parser.parse_args(argv)

    if args.start or args.end:
        if not (args.start and args.end):
            parser.error("--from 和 --to 需要同时提供")
        start, end = _parse_date(args.start), _parse_date(args.end)
    elif args.last_week:
        start, end = week_range(date.today() - timedelta(days=7))
    elif args.week:
        start, end = week_range(_parse_date(args.week))
    else:
        start, end = week_range(date.today())

    try:
        tasks = load_backup(args.backup)
    except (OSError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1

    report = render_report(tasks, start, end, include_pending=not args.no_pending)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"已写入 {args.output}")
    else:
        print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
