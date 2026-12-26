from datetime import date
from pathlib import Path

from ticktick_weekly_report.core import load_backup, parse_backup, render_report, week_range

SAMPLE = Path(__file__).parent.parent / "examples" / "sample-backup.csv"


def test_parse_skips_metadata_rows():
    tasks = load_backup(SAMPLE)
    assert len(tasks) == 7
    assert tasks[0].title == "完成某客户方案初稿"
    assert tasks[0].priority == 5
    assert tasks[0].is_completed


def test_parse_rejects_non_ticktick_csv():
    try:
        parse_backup("a,b,c\n1,2,3\n")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")


def test_week_range_is_monday_to_sunday():
    # 2026-12-25 is a Friday.
    start, end = week_range(date(2026, 12, 25))
    assert start == date(2026, 12, 21)
    assert end == date(2026, 12, 27)


def test_report_groups_completed_and_flags_overdue():
    tasks = load_backup(SAMPLE)
    report = render_report(tasks, date(2026, 12, 21), date(2026, 12, 27))
    assert "本周完成 **4** 项" in report
    assert "### 工作" in report
    assert "### 店里" in report
    assert "[高] 完成某客户方案初稿" in report
    assert "准备下周汇报材料" in report
    assert "已逾期" in report  # NAS backup check was due 12-21, still pending


def test_subtasks_nest_under_parent_and_show_tags():
    tasks = load_backup(SAMPLE)
    report = render_report(tasks, date(2026, 12, 21), date(2026, 12, 27))
    assert "  - [中] 核对方案报价明细" in report
    assert "#报价" in report


def test_undated_high_priority_pending_is_surfaced():
    tasks = load_backup(SAMPLE)
    report = render_report(tasks, date(2026, 12, 21), date(2026, 12, 27))
    assert "整理软装灯光模板（无截止日期）" in report
    assert "#三维家" in report
